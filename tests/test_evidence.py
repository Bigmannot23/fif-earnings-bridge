"""Boundary, revision and cell-level provenance tests for the ledger reader."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from bridge.evidence import LIMIT, parse_cutoff, parse_date, select

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "press.csv"
HEADER, BASE, FIRST, REVISION = EXAMPLE.read_text(encoding="ascii").splitlines()
INITIAL = "2026-02-12T14:00:00Z"
UPDATED = "2026-03-02T09:30:00Z"


def edit(line, **values):
    fields = dict(zip(HEADER.split(","), line.split(","), strict=True))
    fields.update(values)
    return ",".join(fields.values())


class Ledger(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "ledger.csv"
        self.write(BASE, FIRST, REVISION)

    def write(self, *rows):
        self.path.write_bytes("\n".join((HEADER, *rows)).encode("ascii"))

    def pair(self, as_of=INITIAL, base="2024-12-31", current="2025-12-31"):
        return select(self.path, parse_date(base), parse_date(current), parse_cutoff(as_of))

    def test_inclusive_cutoff_to_the_second(self):
        with self.assertRaisesRegex(ValueError, "no eligible row"):
            self.pair("2026-02-12T13:59:59Z")
        self.assertEqual(self.pair()[1].source_id, "FY25-A")
        self.assertEqual(self.pair("2026-03-02T09:29:59Z")[1].source_id, "FY25-A")
        self.assertEqual(self.pair(UPDATED)[1].source_id, "FY25-B")

    def test_unsorted_rows_use_availability_and_exact_physical_lines(self):
        self.path.write_bytes(("\r\n".join((HEADER, REVISION, FIRST, BASE)) + "\r\n").encode())
        base, current = self.pair(UPDATED)
        self.assertEqual((base.line, current.line), (4, 2))
        self.assertEqual(current.row_sha256, sha256(REVISION.encode("ascii")).hexdigest())
        self.assertEqual(current.locator, "Correction p.1 row 2")
        self.assertEqual(current.variable_cost_cents, 9_840_000)
        self.assertEqual(current.operating_profit_cents, 2_160_000)
        self.assertEqual(self.pair()[1].line, 3)

    def test_valid_future_row_cannot_change_prior_selection(self):
        before = self.pair()
        self.write(BASE, FIRST)
        self.assertEqual(before, self.pair())

    def test_revisions_apply_to_both_periods(self):
        new_base = edit(BASE, available_at=UPDATED, source_id="FY24-B",
                        fixed_cost="31000.00", operating_profit="19000.00")
        self.write(new_base, REVISION, BASE, FIRST)
        self.assertEqual(self.pair()[0].source_id, "FY24-A")
        self.assertEqual([r.source_id for r in self.pair(UPDATED)], ["FY24-B", "FY25-B"])

    def test_refuses_ambiguous_revisions(self):
        for invalid in (edit(REVISION, source_id="FY25-A"),
                        edit(REVISION, available_at=INITIAL),
                        edit(REVISION, period_start="2025-01-02")):
            with self.subTest(row=invalid), self.assertRaisesRegex(ValueError, "line 4"):
                self.write(BASE, FIRST, invalid)
                self.pair()

    def test_mixed_series(self):
        for field in ("entity", "product", "unit", "basis", "currency"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "same series"):
                self.write(BASE, edit(FIRST, **{field: "EUR"}))
                self.pair()

    def test_invalid_fields_including_future_revisions(self):
        for field, values in {
            "operating_profit": ["21600.01", "-0.00", ""],
            "variable_cost": ["-98400.00", "98400", "98400.0", "098400.00", "9.84e4"],
            "revenue": ["0.001", "NaN", "156,000.00", "+156000.00", "1000000000000.00"],
            "units": ["0", "-1", "01", "1.5", " 10", "1000000000000"],
            "period_start": ["2025-02-29", "2026-01-01", "20250101"],
            "available_at": ["2025-12-30T23:59:59Z", "2026-01-01", "2026-01-01T24:00:00Z"],
            "locator": ["", '"p.1"', "=1+1", "p1\t", "p1\np2"],
            "source_id": ["", "x" * 81],
            "currency": ["usd", "US"],
        }.items():
            for value in values:
                with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, "line 4"):
                    self.write(BASE, FIRST, edit(REVISION, **{field: value}))
                    self.pair()

    def test_file_format_and_size(self):
        data = self.path.read_bytes()
        for invalid in (b"", data.replace(b"units", b"shares"), data + b"\n\n",
                        b"\xef\xbb\xbf" + data, data + b",", b"0" * (LIMIT + 1)):
            with self.subTest(size=len(invalid)), self.assertRaises(ValueError):
                self.path.write_bytes(invalid)
                self.pair()

    def test_period_order_and_overlap(self):
        for date in ("2025-12-31", "2026-12-31"):
            with self.assertRaisesRegex(ValueError, "precede"):
                self.pair(base=date)
        self.write(BASE, edit(FIRST, period_start="2024-12-31"))
        with self.assertRaisesRegex(ValueError, "overlap"):
            self.pair()
