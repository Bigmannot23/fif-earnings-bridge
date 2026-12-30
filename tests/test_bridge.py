"""Check the allocation separately from reading and selecting rows."""

from dataclasses import replace
from fractions import Fraction
from itertools import product
from pathlib import Path
import unittest

from bridge.evidence import parse_cutoff, parse_date, select
from bridge.model import decompose

LEDGER = Path(__file__).resolve().parents[1] / "examples" / "press.csv"


class Arithmetic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before, cls.after = select(
            LEDGER, parse_date("2024-12-31"), parse_date("2025-12-31"),
            parse_cutoff("2026-02-12T14:00:00Z"),
        )

    def row(self, units, revenue, variable, fixed):
        return replace(self.before, units=units, revenue_cents=revenue,
                       variable_cost_cents=variable, fixed_cost_cents=fixed,
                       operating_profit_cents=revenue - variable - fixed)

    def test_first_report(self):
        result = decompose(self.before, self.after)
        self.assertEqual(result.change_cents, -200_000)
        self.assertEqual(result.effects_cents, {
            "volume": 950_000, "price": 1_100_000, "unit_variable_cost": -1_650_000,
            "fixed_cost": -600_000,
        })

    def test_single_factor_changes_and_signs(self):
        base = self.row(5, 50, 30, 2)
        for driver, row, expected in [
            ("volume", self.row(3, 30, 18, 2), -8),
            ("price", self.row(5, 55, 30, 2), 5),
            ("unit_variable_cost", self.row(5, 50, 25, 2), 5),
            ("fixed_cost", self.row(5, 50, 30, 7), -5),
        ]:
            with self.subTest(driver=driver):
                effects = decompose(base, row).effects_cents
                self.assertEqual({k: n for k, n in effects.items() if n}, {driver: expected})

    def test_more_loss_making_units_can_lower_profit(self):
        result = decompose(self.row(3, 12, 15, 9), self.row(7, 28, 35, 9))
        self.assertEqual(result.effects_cents["volume"], -4)
        self.assertEqual(result.change_cents, -4)

    def test_repeating_unit_rates_stay_exact(self):
        result = decompose(self.row(3, 10, 1, 0), self.row(7, 20, 6, 0))
        self.assertEqual(result.effects_cents, {
            "volume": 10, "price": Fraction(-50, 21), "unit_variable_cost": Fraction(-55, 21),
            "fixed_cost": 0,
        })
        self.assertEqual(result.change_cents, 5)

    def test_cent_ties_have_a_visible_remainder(self):
        result = decompose(self.row(1, 1, 0, 0), self.row(2, 4, 0, 0))
        self.assertEqual(result.effects_cents["price"], Fraction(3, 2))
        self.assertEqual(result.display_cents["price"], 2)
        self.assertEqual(result.display_cents["volume"], 2)
        self.assertEqual(result.rounding_cents, -1)
        self.assertEqual(result.change_cents, 3)

    def test_reconciliation_and_reversal_over_a_grid(self):
        rows = [self.row(q, r, v, f) for q, r, v, f in
                product((1, 3, 10), (0, 23, 101), (0, 34), (0, 12))]
        for a, b in product(rows, repeat=2):
            forward, back = decompose(a, b), decompose(b, a)
            target = b.operating_profit_cents - a.operating_profit_cents
            self.assertEqual(sum(forward.effects_cents.values()), target)
            self.assertEqual(sum(forward.display_cents.values()) + forward.rounding_cents, target)
            self.assertEqual(forward.effects_cents, {k: -v for k, v in back.effects_cents.items()})

    def test_reconciliation_is_checked_even_for_constructed_rows(self):
        broken = replace(self.after, operating_profit_cents=0)
        with self.assertRaisesRegex(ValueError, "exact bridge"):
            decompose(self.before, broken)
