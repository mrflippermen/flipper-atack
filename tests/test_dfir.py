"""Pruebas con datos ficticios. No requieren Windows ni acceso a la red."""

import hashlib
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from dfir.__main__ import main
from dfir.events import MAX_FILES, InputError, timeline, utc_time

EXAMPLES = Path(__file__).resolve().parents[1] / "dfir" / "examples"
AULA = EXAMPLES / "aula.xml"
CONTROL = EXAMPLES / "control.xml"
EVENT = """<Event>
    <System>
        <Provider Name="Microsoft-Windows-Security-Auditing"/>
        <EventID>4688</EventID>
        <TimeCreated SystemTime="2026-01-01T00:00:00Z"/>
        <EventRecordID>9</EventRecordID>
        <Channel>Security</Channel>
        <Computer>equipo.local</Computer>
    </System>
    <EventData><Data Name="User">contenido privado</Data></EventData>
</Event>"""


def run_cli(*args: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(list(args))
    return code, out.getvalue(), err.getvalue()


class TimeTest(unittest.TestCase):
    def test_fraction_and_day_rollover(self):
        for stamp, expected in [
            ("2026-01-01T00:15:00.1+00:30", "2025-12-31T23:45:00.100000000Z"),
            ("2024-02-29T23:50:01-05:00", "2024-03-01T04:50:01.000000000Z"),
            ("2026-01-01T00:00:00.123456789Z", "2026-01-01T00:00:00.123456789Z"),
        ]:
            with self.subTest(stamp=stamp):
                self.assertEqual(utc_time(stamp), expected)

    def test_invalid_or_ambiguous_time(self):
        for stamp in (
            "2026-01-01T00:00:00",
            "2026-02-29T10:00:00Z",
            "2026-11-01T09:01:00.1234567890Z",
            "2026-01-01T12:00:00+05:60",
            "0001-01-01T00:00:00+01:00",
        ):
            with self.subTest(stamp=stamp), self.assertRaises(InputError):
                utc_time(stamp)


class TimelineTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "privado.xml"

    def document(self, xml: str, encoding: str = "utf-8") -> Path:
        self.path.write_bytes(xml.encode(encoding))
        return self.path

    def test_exercise_order_and_origins(self):
        sources, events = timeline([AULA, CONTROL])
        self.assertEqual([source.count for source in sources], [5, 1])
        self.assertEqual(sources[0].sha256, hashlib.sha256(AULA.read_bytes()).hexdigest())
        self.assertEqual([e.record_id for e in events], [201, 90, 202, 203, 204, 205])
        self.assertEqual(
            [(e.source, e.position) for e in events],
            [(1, 2), (2, 1), (1, 3), (1, 4), (1, 1), (1, 5)],
        )
        self.assertEqual(events[0].computer, events[2].computer)
        self.assertNotEqual(events[0].computer, events[1].computer)
        self.assertEqual(events[1].description, "Sin clasificar")
        self.assertEqual(events[2].description, "Creación de proceso")
        self.assertEqual(events[5].description, "Registro de seguridad borrado")

    def test_keeps_equal_times_and_repeated_records(self):
        path = self.document(f"<Events>{EVENT}{EVENT}</Events>")
        _, events = timeline([path, path])
        self.assertEqual([(e.source, e.position) for e in events], [(1, 1), (1, 2), (2, 1), (2, 2)])

    def test_single_event_utf16(self):
        _, events = timeline([self.document(EVENT, "utf-16")])
        self.assertEqual(events[0].event_id, 4688)

    def test_unqualified_wrapper(self):
        record = CONTROL.read_text(encoding="utf-8")
        xml = "<Events>" + record[record.index("<Event ") :] + "</Events>"
        _, events = timeline([self.document(xml)])
        self.assertEqual(events[0].record_id, 90)

    def test_event_id_alone_is_not_enough(self):
        for field in ("Microsoft-Windows-Security-Auditing", "Security</Channel>"):
            with self.subTest(field=field):
                _, rows = timeline([self.document(EVENT.replace(field, "Other" + field))])
                self.assertEqual(rows[0].description, "Sin clasificar")

    def test_cli_omits_raw_text_and_filenames(self):
        path = self.document(EVENT)
        for args in ([], ["--json"]):
            with self.subTest(args=args):
                code, output, error = run_cli(*args, str(path))
                self.assertEqual((code, error), (0, ""))
                self.assertIn("PC-01", output)
                for value in ("equipo.local", "contenido privado", path.name):
                    self.assertNotIn(value, output)

    def test_json_is_repeatable_and_complete(self):
        args = ("--json", str(AULA), str(CONTROL))
        code, output, err = run_cli(*args)
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(run_cli(*args)[1], output)
        data = json.loads(output)
        self.assertEqual(len(data["events"]), 6)
        self.assertEqual(len(data["sources"]), 2)
        self.assertNotIn("ALUMNO_FICTICIO", output)

    def test_rejects_invalid_structure(self):
        for xml in (
            "<Events/>",
            "<Other/>",
            "<Events><other/></Events>",
            EVENT[:-5],
            EVENT.replace("<System>", '<System xmlns="urn:other">'),
            EVENT.replace("<Computer>", "<Computer>extra</Computer><Computer>"),
            EVENT.replace("<Provider ", "<Provider></Provider><Provider "),
            EVENT.replace("equipo.local", "  "),
            EVENT.replace("equipo.local", "<Nested/>"),
            EVENT.replace("4688", "65536"),
            EVENT.replace("4688", "-1"),
            EVENT.replace(">9<", f">{2**64}<"),
            '<?xml version="1.0" encoding="unknown-encoding"?>' + EVENT,
        ):
            with self.subTest(xml=xml), self.assertRaises(InputError):
                timeline([self.document(xml)])

    def test_bad_second_source_does_not_emit_partial_report(self):
        path = self.document(EVENT.replace("4688", "valor-privado"))
        code, output, error = run_cli("--json", str(AULA), str(path))
        self.assertEqual((code, output), (2, ""))
        self.assertIn("fuente 2, evento 1", error)
        self.assertIn("EventID", error)
        self.assertNotIn("valor-privado", error)
        self.assertNotIn(path.name, error)

    def test_missing_file_or_directory(self):
        for path in (self.path, self.path.parent):
            with self.subTest(path=path), self.assertRaises(InputError):
                timeline([path])

    def test_file_count_limit(self):
        for paths in ([], [AULA] * (MAX_FILES + 1)):
            with self.assertRaises(InputError):
                timeline(paths)

    def test_rejects_doctype(self):
        for encoding in ("utf-8", "utf-16"):
            path = self.document("<!DOCTYPE Event>" + EVENT, encoding)
            with self.subTest(encoding=encoding), self.assertRaisesRegex(InputError, "DTD"):
                timeline([path])

    def test_size_and_complexity_limits(self):
        with patch("dfir.events.MAX_BYTES", 128), self.assertRaisesRegex(InputError, "MiB"):
            timeline([AULA])
        with patch("dfir.events.MAX_NODES", 3), self.assertRaisesRegex(InputError, "complejo"):
            timeline([AULA])
        with self.assertRaisesRegex(InputError, "complejo"):
            timeline([self.document("<e>" * 33 + "</e>" * 33)])
