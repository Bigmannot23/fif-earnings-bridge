# FIF Earnings Bridge

**[Visit the FIF website](https://financial-intelligence-factory.pages.dev/)**

**Revenue grew 30%. Did operating profit fall?** On February 12, 2026, the answer was yes. On March 2, a cost correction changed the answer. Both results can be reproduced from the same three rows.

This small Python command explains a change in operating profit for one product. Choose two reporting periods and an evidence cutoff. It finds the latest figures available by that second, splits the change across four drivers and cites the source rows.

| Example Press · USD | First report · Feb 12 | Correction · Mar 2 |
|:--|--:|--:|
| 2024 operating profit | 20,000 | 20,000 |
| Volume | +9,500 | +9,800 |
| Realized price | +11,000 | +11,000 |
| Variable cost per unit | −16,500 | −13,200 |
| Fixed cost | −6,000 | −6,000 |
| **2025 operating profit** | **18,000** | **21,600** |
| **Year-over-year change** | **−2,000** | **+1,600** |

Example Press and every figure, document label and date in the example are fictional. The two columns describe different views of the **same** year.

[Read the first report](examples/initial.txt) · [Inspect the correction](examples/revised.json) · [Trace the $3,600 revision](docs/walkthrough.md)

## Run it locally

Use Python 3.11 or later. Download and extract the repository, then open a terminal in the directory containing this README. No packages, accounts, network calls or API keys are needed. Substitute `python3` or `py -3.12` for `python` if that is your interpreter command.

```sh
python --version
python -m bridge examples/press.csv --base 2024-12-31 --current 2025-12-31 --as-of 2026-02-12T14:00:00Z
```

Move the cutoff to the second the correction became available. Add `--json` to get the exact contributions in cents, both selected rows and their SHA-256 digests.

```sh
python -m bridge examples/press.csv --base 2024-12-31 --current 2025-12-31 --as-of 2026-03-02T09:30:00Z --json
python -m unittest discover -s tests -v
```

The first run should show `-2,000.00`. The second should show `"change_cents": 160000`. The tests reproduce both saved reports, check revision boundaries and exercise fractional cents, losses and invalid inputs.

## How the evidence moves

```mermaid
flowchart TD
    A["CSV ledger"] --> B["Check every row"]
    B --> C["Select one revision per period"]
    T["UTC cutoff"] --> C
    C --> D["Split profit change"]
    D --> E["Reconcile exactly"]
    E --> F["Text report"]
    E --> G["JSON with source rows"]
```

1. **Select.** [Evidence reader](bridge/evidence.py) checks the series, dates and reported profit. Each period uses the last complete row available at or before the cutoff. A later correction never supplies a field to an earlier report.
2. **Explain.** [Calculation](bridge/model.py) splits the interaction between volume and per-unit rates equally. Exact fractions keep all four contributions tied to the change in reported profit.
3. **Inspect.** [Reports](bridge/report.py) carry the period dates, availability times, row numbers and source labels. The [method and file specification](docs/method.md) explains every field and rounding rule.

To analyze your own figures, start with a copy of [the ledger](examples/press.csv) outside the repository. Use one comparable product, unit, accounting basis and two-decimal currency. The ledger must supply unit counts and a defensible split between variable and fixed costs. Missing inputs are grounds to stop the analysis.

## Why FIF built this example

Financial Intelligence Factory (FIF), founded by Alex, aims to make financial knowledge accumulate across investigations. A frontier AI model might suggest a question about rising costs. A dated calculation can check the size of the change and preserve the evidence for the next analyst. A person still has to determine what the costs mean and whether the comparison is fair.

This standalone example runs without AI. It illustrates the approach. FIF's application is unreleased, and improved investment outcomes have not been demonstrated. The bridge is an accounting illustration for study and analysis. It provides no investment recommendation.

## Public roadmap

| Status | Scope |
|:--|:--|
| Implemented here | Single-product bridge, time-based revision selection, text and JSON reports, offline tests |
| Proposed | Compare two cutoffs in one command and list the exact cells that changed |
| Proposed | Add a worked multi-product example that separates mix from price when product-level data supports it |

## License and attribution

Upon public release with the approval of FIF founder Alexander Minnick, the [MIT License](LICENSE) covers this repository's original standalone code and tests, accompanying documentation, and fictional example data and reports. Other FIF software, data, reviews and assets are outside this release.

The copyright notice names Alexander Minnick (2026). The MIT terms require retaining the copyright and permission notices in copies or substantial portions of the software.

Suggested citation for an analysis — *Financial Intelligence Factory, FIF Earnings Bridge*, with the version or commit, source IDs and UTC cutoff. This citation is optional.
