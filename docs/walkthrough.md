# One fiscal year, two answers

[Quick start](../README.md) · [Ledger](../examples/press.csv) · [Calculation rules](method.md)

Example Press sells one kind of notebook. All figures, source names and page labels in this exercise are invented. The CSV is the complete source for the exercise.

## 1. Start with the information available on February 12

```sh
python -m bridge examples/press.csv --base 2024-12-31 --current 2025-12-31 --as-of 2026-02-12T14:00:00Z
```

Compare the output with the [saved text report](../examples/initial.txt). The ledger header is line 1. The base is [line 2](../examples/press.csv#L2) and the first 2025 report is [line 3](../examples/press.csv#L3).

| Per notebook, USD | 2024 · FY24-A | 2025 · FY25-A |
|:--|--:|--:|
| Revenue | 12.00 | 13.00 |
| Variable cost | 7.00 | 8.50 |
| Contribution before fixed costs | 5.00 | 4.50 |

The press sold 12,000 copies, up from 10,000. Revenue rose from 120,000 to 156,000. But each additional dollar of realized price came with 1.50 more in average variable cost per copy.

- **Volume** contributed 2,000 more copies times the midpoint contribution of 4.75, or **+9,500**.
- **Price** contributed 1.00 more per copy times the midpoint volume of 11,000, or **+11,000**.
- **Variable cost per unit** rose by 1.50. At the same midpoint volume, that took **16,500** out of profit.
- **Fixed cost** rose from 30,000 to 36,000, reducing profit by another **6,000**.

The four effects sum to **−2,000**. That agrees with operating profit moving from 20,000 to 18,000. The comparison covers a leap year and a 365-day year. It measures annual totals without adjusting the number of selling days.

## 2. Move the cutoff by one second

At `2026-03-02T09:29:59Z` the original 2025 row is still the latest eligible evidence. Run the following pair to see precisely when that changes.

```sh
python -m bridge examples/press.csv --base 2024-12-31 --current 2025-12-31 --as-of 2026-03-02T09:29:59Z --json
python -m bridge examples/press.csv --base 2024-12-31 --current 2025-12-31 --as-of 2026-03-02T09:30:00Z --json
```

The [second JSON report](../examples/revised.json) identifies `FY25-B` at [line 4](../examples/press.csv#L4). Compare the `variable_cost` cell with line 3. The new figure is 98,400 instead of 102,000. At 12,000 copies, variable cost per copy falls from 8.50 to 8.20. The reported profit rises by **3,600** to **21,600**.

Why does the volume effect change when the unit counts stay put? The new margin per copy is 4.80. Its midpoint with 5.00 is 4.90, up by 0.15. The correction therefore reaches two lines.

| Change in attribution, USD | Calculation | Difference |
|:--|:--|--:|
| Volume | 2,000 × 0.15 | +300 |
| Variable cost per unit | 11,000 × 0.30 | +3,300 |
| **Total revision** | **21,600 − 18,000** | **+3,600** |

Price and fixed costs are unchanged. The **revised year-over-year increase is 1,600**. The 3,600 revision compares two versions of 2025, a different question.

## 3. Check the record yourself

From the repository root, run this in a Python interpreter to check the revised source cell and exact sum using only the saved files.

```python
import json
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

report = json.loads(Path("examples/revised.json").read_text(encoding="ascii"))
lines = Path("examples/press.csv").read_bytes().splitlines()
current = report["current"]
raw = lines[current["line"] - 1]
assert sha256(raw).hexdigest() == current["row_sha256"]
fields = dict(zip(lines[0].decode().split(","), raw.decode().split(","), strict=True))
assert fields["source_id"] == current["source_id"] == "FY25-B"
assert fields["variable_cost"] == "98400.00"
assert current["variable_cost_cents"] == 9_840_000
assert sum(map(Fraction, report["effects_cents"].values())) == report["change_cents"]
```

For a failure case, rerun the first command with `--as-of 2026-02-12T13:59:59Z`. No 2025 report is eligible, so the command stops with exit code 2.

## 4. Decide what still needs investigation

A useful note for a colleague might read as follows.

> As of March 2 at 09:30 UTC, the corrected ledger shows a 1,600 USD annual profit increase. Higher realized prices and volume outweigh the remaining cost increases. The February figures had shown a decline. Check the correction and cost classifications before describing the improvement as recurring.

A model can suggest explanations such as a materials discount or a reclassification. Neither appears in the evidence. Ask for the underlying cost records before accepting either explanation.
