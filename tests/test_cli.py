"""Exercise the public command, including both saved reports."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
EARLY = "2026-02-12T14:00:00Z"
LATE = "2026-03-02T09:30:00Z"


def cli(*extra, cutoff=EARLY, path="examples/press.csv"):
    return subprocess.run(
        [sys.executable, "-B", "-m", "bridge", str(path), "--base", "2024-12-31",
         "--current", "2025-12-31", "--as-of", cutoff, *extra],
        cwd=ROOT, text=True, capture_output=True, timeout=10,
    )


class Command(unittest.TestCase):
    def test_published_text(self):
        run = cli()
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertEqual(run.stdout, (EXAMPLES / "initial.txt").read_text(encoding="ascii"))
        self.assertNotIn("FY25-B", run.stdout)

    def test_published_json_and_corrected_input(self):
        run = cli("--json", cutoff=LATE)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertEqual(run.stdout, (EXAMPLES / "revised.json").read_text(encoding="ascii"))
        record = json.loads(run.stdout)
        self.assertEqual(record["as_of"], LATE)
        self.assertEqual(record["change_cents"], 160_000)
        self.assertEqual(record["effects_cents"]["unit_variable_cost"], "-1320000")
        self.assertEqual(record["current"]["source_id"], "FY25-B")
        self.assertEqual(record["current"]["line"], 4)
        self.assertIn("366 and 365", record["warning"])

    def test_invalid_cutoffs_and_missing_file_do_not_emit_a_report(self):
        for kwargs in ({"path": "missing.csv"}, {"cutoff": "2026-02-12T13:59:59Z"},
                       {"cutoff": "2026-02-29T00:00:00Z"}, {"cutoff": "2026-03-01"},
                       {"cutoff": "2026-03-01T00:00:00+02:00"}):
            with self.subTest(**kwargs):
                run = cli("--json", **kwargs)
                self.assertEqual((run.returncode, run.stdout), (2, ""))
                self.assertIn("error:", run.stderr)
                self.assertNotIn("Traceback", run.stderr)

    def test_ambiguous_cli_options(self):
        for args in (("--as-of", LATE), ("--json", "--json"), ("--curr", "2025-12-31")):
            with self.subTest(args=args):
                run = cli(*args)
                self.assertEqual((run.returncode, run.stdout), (2, ""))

    def test_extreme_amounts_still_have_separate_columns(self):
        lines = (EXAMPLES / "press.csv").read_text(encoding="ascii").splitlines()
        maximum = "999999999999.99"
        for i in (1, 2):
            fields = lines[i].split(",")
            fields[-4:] = [maximum, maximum, maximum, "-" + maximum]
            lines[i] = ",".join(fields)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "wide.csv"
            path.write_text("\n".join(lines[:3]), encoding="ascii")
            run = cli(path=path)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertRegex(run.stdout, r"Revenue +999,999,999,999\.99  +999,999,999,999\.99")
        self.assertIn("-999,999,999,999.99  -999,999,999,999.99", run.stdout)
