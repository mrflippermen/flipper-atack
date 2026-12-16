"""Exportación mínima y acotada para la aplicación de Flipper Zero."""

from pathlib import Path

from .events import Event, InputError


def encode_case(events: list[Event]) -> bytes:
    """Cada fila FDR1 tiene 51 bytes ASCII, incluido el salto de línea."""
    if not 1 <= len(events) <= 64:
        raise InputError("un caso para Flipper debe tener entre 1 y 64 registros")
    lines = [f"FDR1|{len(events):02d}\n"]
    for e in events:
        host = e.computer.removeprefix("PC-")
        line = f"{e.utc}|{host}|{e.event_id:05d}|{e.kind}|{e.source:02d}|{e.position:05d}\n"
        if len(line) != 51:
            raise InputError("registro fuera del formato FDR1")
        lines.append(line)
    return "".join(lines).encode("ascii")


def write_case(path: Path, events: list[Event]) -> None:
    data = encode_case(events)
    try:
        with path.open("xb") as output:
            output.write(data)
    except FileExistsError:
        raise InputError("el destino ya existe, elige un nombre nuevo") from None
    except OSError:
        raise InputError("no se pudo guardar el caso") from None
