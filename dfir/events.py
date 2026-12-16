"""Lectura de exportaciones XML. Solo se proyectan campos elegidos de System."""

import hashlib
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from xml.etree import ElementTree as ET

NS = "{http://schemas.microsoft.com/win/2004/08/events/event}"
MAX_BYTES = 16 * 1024 * 1024
MAX_NODES = 200_000
MAX_FILES = 16

AUDIT = "Microsoft-Windows-Security-Auditing"
LABELS = {
    ("Security", AUDIT, 6416): ("D", "Dispositivo externo reconocido"),
    ("Security", AUDIT, 4688): ("P", "Creación de proceso"),
    ("Security", AUDIT, 4663): ("A", "Acceso a objeto"),
    ("Security", AUDIT, 5156): ("C", "Conexión permitida"),
    ("Security", "Microsoft-Windows-Eventlog", 1102): ("B", "Registro de seguridad borrado"),
}
STAMP = re.compile(
    r"([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})"
    r"(?:\.([0-9]{1,9}))?(Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])"
)


class InputError(ValueError):
    """Error de entrada que se puede mostrar sin reproducir el contenido."""


@dataclass(frozen=True, slots=True)
class Source:
    source: int
    sha256: str
    count: int


@dataclass(frozen=True, slots=True)
class Event:
    utc: str
    computer: str
    event_id: int
    record_id: int
    kind: str
    description: str
    source: int
    position: int


def utc_time(value: str) -> str:
    """Convierte a UTC sin redondear los dígitos posteriores al microsegundo."""
    match = STAMP.fullmatch(value)
    if match is None:
        raise InputError("SystemTime requiere fecha, hora y zona explícita")
    seconds, fraction, zone = match.groups("")
    try:
        instant = datetime.fromisoformat(seconds + zone).astimezone(UTC)
    except (ValueError, OverflowError):
        raise InputError("SystemTime fuera de rango") from None
    return f"{instant.replace(tzinfo=None).isoformat()}.{fraction:0<9}Z"


class BoundedTree(ET.TreeBuilder):
    """Restringe la estructura antes de construir el árbol completo."""

    def __init__(self) -> None:
        super().__init__()
        self.nodes = 0
        self.depth = 0

    def doctype(self, name: str, pubid: str | None, system: str | None) -> None:
        raise InputError("no se admiten declaraciones DTD")

    def start(self, tag: str, attrs: dict[str, str]) -> ET.Element:
        self.nodes += 1
        self.depth += 1
        if self.depth > 32 or self.nodes > MAX_NODES or len(attrs) > 64:
            raise InputError("XML demasiado complejo")
        return super().start(tag, attrs)

    def end(self, tag: str) -> ET.Element:
        self.depth -= 1
        return super().end(tag)


def read_xml(data: bytes) -> ET.Element:
    try:
        return ET.fromstring(data, parser=ET.XMLParser(target=BoundedTree()))
    except InputError:
        raise
    except ET.ParseError as exc:
        raise InputError(f"XML inválido en línea {exc.position[0]}") from None
    except (LookupError, ValueError):
        raise InputError("codificación XML incompatible") from None


def one(parent: ET.Element, prefix: str, name: str) -> ET.Element:
    nodes = parent.findall(prefix + name)
    if len(nodes) != 1:
        raise InputError(f"se requiere un único campo {name}")
    return nodes[0]


def field(system: ET.Element, prefix: str, name: str, attr: str | None = None) -> str:
    node = one(system, prefix, name)
    value = (node.get(attr) if attr else node.text) or ""
    value = value.strip()
    if len(node) or not value or len(value) > 512:
        raise InputError(f"campo {name} vacío o inválido")
    return value


def number(system: ET.Element, prefix: str, name: str, bits: int) -> int:
    value = field(system, prefix, name)
    if not value.isascii() or not value.isdecimal():
        raise InputError(f"campo {name} no numérico")
    result = int(value)
    if result >= 2**bits:
        raise InputError(f"campo {name} fuera de rango")
    return result


def project(node: ET.Element, hosts: dict[str, str], source: int, position: int) -> Event:
    if node.tag not in ("Event", NS + "Event"):
        raise InputError("se esperaba un elemento Event")
    prefix = node.tag.removesuffix("Event")
    system = one(node, prefix, "System")
    computer = field(system, prefix, "Computer").casefold()
    channel = field(system, prefix, "Channel")
    provider = field(system, prefix, "Provider", "Name")
    event_id = number(system, prefix, "EventID", 16)
    kind, description = LABELS.get((channel, provider, event_id), ("?", "Sin clasificar"))
    return Event(
        utc=utc_time(field(system, prefix, "TimeCreated", "SystemTime")),
        computer=hosts.setdefault(computer, f"PC-{len(hosts) + 1:02d}"),
        event_id=event_id,
        record_id=number(system, prefix, "EventRecordID", 64),
        kind=kind,
        description=description,
        source=source,
        position=position,
    )


def read_source(path: Path, index: int, hosts: dict[str, str]) -> tuple[Source, list[Event]]:
    try:
        if not path.is_file():
            raise InputError("se requiere un archivo normal y legible")
        with path.open("rb") as stream:
            data = stream.read(MAX_BYTES + 1)
    except OSError:
        raise InputError("no se pudo leer el archivo") from None
    if len(data) > MAX_BYTES:
        raise InputError(f"archivo mayor que {MAX_BYTES // (1024 * 1024)} MiB")
    root = read_xml(data)
    if root.tag in ("Event", NS + "Event"):
        records = [root]
    elif root.tag in ("Events", NS + "Events") and len(root):
        records = list(root)
    else:
        raise InputError("se esperaba Event o Events con registros")
    events = []
    for position, node in enumerate(records, start=1):
        try:
            events.append(project(node, hosts, index, position))
        except InputError as exc:
            raise InputError(f"evento {position}, {exc}") from None
    return Source(index, hashlib.sha256(data).hexdigest(), len(events)), events


def timeline(paths: list[Path]) -> tuple[list[Source], list[Event]]:
    """Conserva las repeticiones y el orden de entrada en caso de empate."""
    if not 1 <= len(paths) <= MAX_FILES:
        raise InputError(f"se requieren entre 1 y {MAX_FILES} archivos")
    hosts: dict[str, str] = {}
    sources, events = [], []
    for index, path in enumerate(paths, start=1):
        try:
            source, rows = read_source(path, index, hosts)
        except InputError as exc:
            raise InputError(f"fuente {index}, {exc}") from None
        sources.append(source)
        events.extend(rows)
    events.sort(key=lambda event: event.utc)
    return sources, events
