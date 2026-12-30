# Method and file specification

[Quick start](../README.md) · [Worked example](walkthrough.md) · [Input file](../examples/press.csv)

## When the bridge is defensible

Use a single product with comparable units sold, matched costs and revenue for both periods. Supply positive unit counts and total costs as positive amounts or zero. Operating profit can be negative. This model assumes the supplied cost categories exhaust the difference between revenue and operating profit. It rejects a one-cent discrepancy.

Check that the period lengths, product definition, currency scale, cost classifications and recognition policies really are comparable. Matching labels alone cannot establish this. A change in realized revenue per unit can reflect discounts, timing or customer mix. An allocated contribution measures the effect in this identity. Establishing a cause takes additional evidence.

## Create the ledger

One physical row records one complete version of one period. Copy the header exactly.

```csv
entity,product,unit,basis,currency,period_start,period_end,available_at,source_id,locator,units,revenue,variable_cost,fixed_cost,operating_profit
```

| Fields | Contract |
|:--|:--|
| `entity`, `product`, `unit`, `basis` | Labels shared across the file. Use `basis` for the accounting convention or ledger definition. |
| `currency` | Same three uppercase letters on every row. Use only currencies expressed in hundredths. The program checks spelling format, without a currency registry or FX conversion. |
| `period_start`, `period_end` | Inclusive calendar dates in `YYYY-MM-DD` order. The start cannot follow the end. Revisions must preserve both dates. |
| `available_at` | First time these figures were available, in UTC with whole seconds, such as `2026-02-12T14:00:00Z`. Its UTC date must be on or after the period end. |
| `source_id` | Unique label for this particular extract. Give each revision its own ID, even if the document name is unchanged. |
| `locator` | A precise label for the source location, such as `Table 2 p.7 row 8`. Keep the underlying document separately. |
| `units` | Integer quantity sold from 1 through 999999999999. |
| `revenue`, `variable_cost`, `fixed_cost` | Nonnegative totals in major currency units. Enter `1250.00` for 1250 dollars in a USD ledger. |
| `operating_profit` | Separately supplied total. Must equal `revenue - variable_cost - fixed_cost`. A loss uses a leading minus. |

- Use an ASCII file of at most 2 MiB, LF or CRLF line endings, no blank lines, quotes or byte order mark. The final line ending is optional.
- Labels are case-sensitive, 1–80 characters. Start with a letter or digit. Interior characters can also include spaces, periods, hyphens and underscores. End with a letter, digit or period.
- Amounts require 1–12 digits before the decimal point and exactly two after. Avoid padding, leading zeros on multi-digit integers, negative zero, separators, plus signs and exponents.
- Treat each release as a new row. Preserve earlier rows. If the time of availability is unknown, establish it before claiming a historical result.

## Time and evidence rules

Both requested dates are **period ends**. The base period must finish before the current period begins. Intervals may have gaps. Different day counts produce a warning. Totals are left unadjusted.

For each end date independently, keep the eligible row with the largest `available_at <= as_of`. Input order has no priority. A revision to the base period can therefore change the comparison too. Duplicate timestamps for a given end date are ambiguous and rejected. A missing eligible row stops the run.

Validation covers the entire file, including later rows. A malformed future row can block an earlier run. No valid future amounts enter its calculation. To reproduce what an analyst physically possessed at a given time, preserve that exact input file alongside the report.

The program checks supplied values and dates internally. It cannot authenticate documents, detect a backdated row, repair an incomplete version history or verify that a transcription matches an external filing.

## Why use midpoints?

Let `q` be units sold, `p` realized revenue per unit, `v` variable cost per unit and `F` total fixed cost. Compute `p` and `v` from totals at full precision. Define `Δx = x₁ − x₀` and `mean(x) = (x₀ + x₁) / 2` for the two selected periods.

```text
profit = q × (p − v) − F

volume              =  Δq × mean(p − v)
price               =  mean(q) × Δp
unit_variable_cost  = −mean(q) × Δv
fixed_cost          = −ΔF
```

For any two factors, expanding `Δx × mean(y) + mean(x) × Δy` gives `x₁y₁ − x₀y₀`. Apply that identity to revenue and variable cost, then subtract the fixed-cost change. The four effects must add to the reported profit change exactly.

This convention divides each quantity–rate interaction equally between its two factors. It gives the same magnitudes with reversed signs if the two observations are swapped in the arithmetic. An allocation that changes price first and then quantity could assign different amounts to those lines.

## Read the output

A successful command writes one text or JSON report to standard output. Invalid options, unreadable inputs and validation failures return exit code 2 with a diagnostic on standard error and no report. Run `python -m bridge --help` for the command syntax.

| JSON key | Interpretation |
|:--|:--|
| `method`, `as_of`, `series` | Allocation version, requested UTC cutoff and shared labels. |
| `base`, `current` | Selected dates, availability, source ID, locator, physical line, row digest, unit count and monetary totals in integer cents. |
| `change_cents` | Current less base operating profit in cents. |
| `effects_cents` | Exact contributions as strings. `"3/2"` means one and a half cents. Parse with Python's `fractions.Fraction`. |
| `display_cents` | Each effect rounded independently to the nearest integer cent, ties to even. |
| `rounding_cents` | Change less the sum of rounded effects. Add this signed amount to reconcile the display. It has no economic meaning. |
| `warning` | Unequal period duration notice or an empty string. |

Use a JSON reader with arbitrary-precision integers, such as Python's `json.loads`. Extreme quantity changes can make individual rounded effects exceed the exact integer range of binary64 even when the net change is small.

Each `line` counts from 1 including the header. Remove the `_cents` suffix to find a monetary input's exact column name. The `row_sha256` digest covers the selected ASCII row, excluding its line ending. It can help detect a changed row when compared with a retained digest. It covers neither the complete file nor the authority of a source.
