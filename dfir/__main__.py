"""Uso: python3 -m dfir [--json] exportacion.xml ..."""

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from .events import Event, InputError, Source, timeline


def show(sources: list[Source], events: list[Event]) -> None:
    for source in sources:
        unit = "evento" if source.count == 1 else "eventos"
        print(f"F{source.source} · {source.count} {unit} · SHA-256 {source.sha256}")
    print()
    print(f"{'Fecha y hora UTC':30}  Equipo  {'ID':>5}  {'Registro':>8}  Origen    Observación")
    for event in events:
        origin = f"F{event.source}/{event.position}"
        print(
            f"{event.utc}  {event.computer:6}  {event.event_id:5}  "
            f"{event.record_id:8}  {origin:8}  {event.description}"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Ordena metadatos de eventos de Windows exportados a XML."
    )
    parser.add_argument("xml", type=Path, nargs="+", help="archivos XML en orden de lectura")
    parser.add_argument("--json", action="store_true", help="genera JSON en lugar de una tabla")
    args = parser.parse_args(argv)
    try:
        sources, events = timeline(args.xml)
    except InputError as exc:
        print(f"Entrada inválida. {exc}.", file=sys.stderr)
        return 2
    if args.json:
        json.dump(
            {"sources": [asdict(s) for s in sources], "events": [asdict(e) for e in events]},
            sys.stdout,
            indent=2,
        )
        print()
    else:
        show(sources, events)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
