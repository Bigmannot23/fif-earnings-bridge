"""Validate a single-series ledger, then select whole rows at a UTC cutoff."""

from dataclasses import dataclass
from datetime import date, datetime
from hashlib import sha256
from pathlib import Path
import re

HEADER = (
    "entity,product,unit,basis,currency,period_start,period_end,available_at,"
    "source_id,locator,units,revenue,variable_cost,fixed_cost,operating_profit"
)
FIELDS = HEADER.split(",")
LIMIT = 2 * 1024 * 1024
LABEL = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9._ -]{0,78}[A-Za-z0-9.])?")
AMOUNT = re.compile(r"-?(?:0|[1-9][0-9]{0,11})\.[0-9]{2}")


@dataclass(frozen=True)
class Series:
    entity: str
    product: str
    unit: str
    basis: str
    currency: str


@dataclass(frozen=True)
class Snapshot:
    series: Series
    period_start: date
    period_end: date
    available_at: datetime
    source_id: str
    locator: str
    line: int
    row_sha256: str
    units: int
    revenue_cents: int
    variable_cost_cents: int
    fixed_cost_cents: int
    operating_profit_cents: int

    @property
    def days(self) -> int:
        return (self.period_end - self.period_start).days + 1


def parse_date(text: str) -> date:
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        raise ValueError("expected date YYYY-MM-DD")
    return date.fromisoformat(text)


def parse_cutoff(text: str) -> datetime:
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", text):
        raise ValueError("expected UTC timestamp YYYY-MM-DDTHH:MM:SSZ")
    return datetime.fromisoformat(text)


def _cents(field: str, text: str) -> int:
    if not AMOUNT.fullmatch(text) or text == "-0.00":
        raise ValueError(f"{field} requires a plain amount with two decimal places")
    if text.startswith("-") and field != "operating_profit":
        raise ValueError(f"{field} cannot be negative")
    return int(text.replace(".", ""))


def _parse_row(raw: str, line: int) -> Snapshot:
    # Deliberately flat CSV. A physical line and a header name identify one cell.
    values = raw.split(",")
    if len(values) != len(FIELDS):
        raise ValueError(f"expected {len(FIELDS)} unquoted fields")
    row = dict(zip(FIELDS, values))
    for field in ("entity", "product", "unit", "basis", "source_id", "locator"):
        if not LABEL.fullmatch(row[field]):
            raise ValueError(f"invalid {field} label")
    if not re.fullmatch("[A-Z]{3}", row["currency"]):
        raise ValueError("currency must be three uppercase letters")
    if not re.fullmatch("[1-9][0-9]{0,11}", row["units"]):
        raise ValueError("units must be a positive integer of at most 12 digits")

    start, end = parse_date(row["period_start"]), parse_date(row["period_end"])
    available = parse_cutoff(row["available_at"])
    if start > end or available.date() < end:
        raise ValueError("expected period_start <= period_end <= available_at date")

    amounts = {field: _cents(field, row[field]) for field in FIELDS[-4:]}
    if (amounts["revenue"] - amounts["variable_cost"] - amounts["fixed_cost"]
            != amounts["operating_profit"]):
        raise ValueError("operating_profit does not reconcile with revenue and costs")

    return Snapshot(
        series=Series(row["entity"], row["product"], row["unit"], row["basis"], row["currency"]),
        period_start=start, period_end=end, available_at=available,
        source_id=row["source_id"], locator=row["locator"], line=line,
        row_sha256=sha256(raw.encode("ascii")).hexdigest(), units=int(row["units"]),
        revenue_cents=amounts["revenue"], variable_cost_cents=amounts["variable_cost"],
        fixed_cost_cents=amounts["fixed_cost"], operating_profit_cents=amounts["operating_profit"],
    )


def _ledger(path: Path) -> list[Snapshot]:
    if not path.is_file():
        raise ValueError("expected a readable ledger file")
    with path.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("ledger exceeds 2 MiB")
    if not data.isascii():
        raise ValueError("ledger must be ASCII without a byte order mark")
    lines = data.decode("ascii").replace("\r\n", "\n").removesuffix("\n").split("\n")
    if lines[0] != HEADER:
        raise ValueError(f"expected this header: {HEADER}")

    rows: list[Snapshot] = []
    starts: dict[date, date] = {}
    ids: set[str] = set()
    vintages: set[tuple[date, datetime]] = set()
    for number, raw in enumerate(lines[1:], 2):
        try:
            row = _parse_row(raw, number)
            if rows and row.series != rows[0].series:
                raise ValueError("all rows must describe the same series and currency")
            if row.source_id in ids:
                raise ValueError("duplicate source_id")
            if starts.setdefault(row.period_end, row.period_start) != row.period_start:
                raise ValueError("revisions must keep the same period_start")
            key = row.period_end, row.available_at
            if key in vintages:
                raise ValueError("ambiguous revision timestamp for this period")
            ids.add(row.source_id)
            vintages.add(key)
            rows.append(row)
        except ValueError as exc:
            raise ValueError(f"line {number}: {exc}") from exc
    return rows


def select(path: Path, base: date, current: date, cutoff: datetime) -> tuple[Snapshot, Snapshot]:
    """Validate the entire file, including later revisions, before selecting."""
    if base >= current:
        raise ValueError("base must precede current")
    rows = _ledger(path)

    def latest(end: date) -> Snapshot:
        eligible = (r for r in rows if r.period_end == end and r.available_at <= cutoff)
        chosen = max(eligible, key=lambda r: r.available_at, default=None)
        if chosen is None:
            raise ValueError(f"no eligible row for {end} at this cutoff")
        return chosen

    first, last = latest(base), latest(current)
    if first.period_end >= last.period_start:
        raise ValueError("selected periods overlap")
    return first, last
