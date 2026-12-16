"""Contrato entre el exportador y el lector C del dispositivo."""

import io
import shutil
import subprocess
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from dfir.__main__ import main
from dfir.events import InputError, timeline
from dfir.flipper import encode_case

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "dfir" / "examples"
INPUTS = [EXAMPLES / "aula.xml", EXAMPLES / "control.xml"]


class FlipperTest(unittest.TestCase):
    def export(self, path: Path) -> int:
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            return main(["--flipper", str(path), *map(str, INPUTS)])

    def test_case_does_not_include_free_text(self):
        _, events = timeline(INPUTS)
        data = encode_case(events)
        self.assertTrue(data.startswith(b"FDR1|06\n"))
        self.assertEqual(len(data), 8 + 6 * 51)
        self.assertNotIn(b"AULA-01", data)
        self.assertNotIn(b"ALUMNO_FICTICIO", data)

    def test_no_overwrite(self):
        with TemporaryDirectory() as directory:
            dest = Path(directory) / "caso.fdr"
            dest.write_bytes(b"original")
            self.assertEqual(self.export(dest), 2)
            self.assertEqual(dest.read_bytes(), b"original")

    def test_case_bounds(self):
        _, events = timeline(INPUTS)
        for rows in ([], [events[0]] * 65):
            with self.assertRaises(InputError):
                encode_case(rows)
        self.assertEqual(len(encode_case([events[0]] * 64)), 3272)

    @unittest.skipUnless(shutil.which("cc"), "La prueba nativa necesita un compilador C11")
    def test_native_reader_and_navigation(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "caso.fdr"
            self.assertEqual(self.export(path), 0)
            binary = Path(directory) / "test-case"
            subprocess.run(
                [
                    "cc",
                    "-std=c11",
                    "-Wall",
                    "-Wextra",
                    "-Werror",
                    "-Wconversion",
                    "-pedantic",
                    "-Iflipper",
                    "flipper/dfir_case.c",
                    "tests/flipper_case_test.c",
                    "-o",
                    str(binary),
                ],
                cwd=ROOT,
                check=True,
            )
            result = subprocess.run([binary, path], check=True, capture_output=True)
            self.assertIn(b"Flipper DFIR: OK", result.stdout)
