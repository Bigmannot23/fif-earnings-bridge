"""Render the same calculation as a reading copy or a machine-readable record."""

from dataclasses import asdict
from datetime import datetime
import json

from .evidence import Snapshot
from .model import Bridge


def _utc(value: datetime) -> str:
    return value.isoformat().replace("+00:00", "Z")


def _warning(base: Snapshot, current: Snapshot) -> str:
    if base.days != current.days:
        return f"Periods cover {base.days} and {current.days} days. Totals are not normalized."
    return ""


def _source(row: Snapshot) -> dict:
    record = asdict(row)
    del record["series"]
    record.update(period_start=str(row.period_start), period_end=str(row.period_end),
                  available_at=_utc(row.available_at))
    return record


def render_json(base: Snapshot, current: Snapshot, cutoff: datetime, result: Bridge) -> str:
    record = {
        "method": "midpoint-v1",
        "as_of": _utc(cutoff),
        "series": asdict(base.series),
        "base": _source(base),
        "current": _source(current),
        "change_cents": result.change_cents,
        "effects_cents": {k: str(v) for k, v in result.effects_cents.items()},
        "display_cents": result.display_cents,
        "rounding_cents": result.rounding_cents,
        "warning": _warning(base, current),
    }
    return json.dumps(record, indent=2)


def _money(cents: int, signed: bool = False) -> str:
    sign = "-" if cents < 0 else "+" if signed and cents else ""
    units, fraction = divmod(abs(cents), 100)
    return f"{sign}{units:,}.{fraction:02d}"


def render_text(base: Snapshot, current: Snapshot, cutoff: datetime, result: Bridge) -> str:
    series = base.series
    lines = [
        f"OPERATING PROFIT  /  {series.currency}  /  as of {_utc(cutoff)}",
        f"{series.entity}  |  {series.product}  |  unit: {series.unit}  |  {series.basis}",
        "",
        f"{'Reported':<18}  {'Base':>19}  {'Current':>19}",
        f"{'Period end':<18}  {str(base.period_end):>19}  {str(current.period_end):>19}",
        f"{'Units':<18}  {base.units:>19,}  {current.units:>19,}",
    ]
    for label, field in (("Revenue", "revenue"), ("Variable cost", "variable_cost"),
                         ("Fixed cost", "fixed_cost"), ("Operating profit", "operating_profit")):
        amounts = [_money(getattr(row, field + "_cents")) for row in (base, current)]
        lines.append(f"{label:<18}  {amounts[0]:>19}  {amounts[1]:>19}")

    lines.extend(["", "Profit change by driver  /  midpoint allocation"])
    labels = {"volume": "Volume", "price": "Realized price",
              "unit_variable_cost": "Variable cost per unit", "fixed_cost": "Fixed cost"}
    for key, amount in result.display_cents.items():
        lines.append(f"  {labels[key]:<25}{_money(amount, True):>20}")
    lines.append(f"  {'Display rounding':<25}{_money(result.rounding_cents, True):>20}")
    lines.append(f"  {'Change in profit':<25}{_money(result.change_cents, True):>20}")
    lines.extend(["", "Selected evidence  /  input CSV with header on line 1"])
    for row in (base, current):
        lines.append(f"  {row.period_start} to {row.period_end}  |  line {row.line}  |  {row.source_id}")
        lines.append(f"  {row.locator}  |  available {_utc(row.available_at)}")
    if warning := _warning(base, current):
        lines.extend(["", f"Note: {warning}"])
    return "\n".join(lines)
