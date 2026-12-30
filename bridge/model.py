"""Split the change into four symmetric contributions using exact cents."""

from dataclasses import dataclass
from fractions import Fraction

from .evidence import Snapshot


@dataclass(frozen=True)
class Bridge:
    change_cents: int
    effects_cents: dict[str, Fraction]
    display_cents: dict[str, int]
    rounding_cents: int


def decompose(base: Snapshot, current: Snapshot) -> Bridge:
    """Compare two validated snapshots. Never round a per-unit input."""
    q0, q1 = base.units, current.units
    p0, p1 = Fraction(base.revenue_cents, q0), Fraction(current.revenue_cents, q1)
    v0, v1 = Fraction(base.variable_cost_cents, q0), Fraction(current.variable_cost_cents, q1)
    mean_units = Fraction(q0 + q1, 2)

    effects = {
        "volume": (q1 - q0) * ((p0 - v0) + (p1 - v1)) / 2,
        "price": mean_units * (p1 - p0),
        "unit_variable_cost": -mean_units * (v1 - v0),
        "fixed_cost": Fraction(base.fixed_cost_cents - current.fixed_cost_cents),
    }
    change = current.operating_profit_cents - base.operating_profit_cents
    if sum(effects.values()) != change:
        raise ValueError("exact bridge does not reconcile with reported profit change")

    # round(Fraction) uses nearest integer with ties to even. Keep the remainder visible.
    display = {name: round(value) for name, value in effects.items()}
    return Bridge(change, effects, display, change - sum(display.values()))
