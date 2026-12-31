# FIF Earnings Bridge

An open-source financial calculation example from Lexvion Solutions.

[Explore FIF](https://financial-intelligence-factory.pages.dev/) · [Calculation method](docs/method.md) · [Worked example](docs/walkthrough.md)

## Revenue grew 30%. Did operating profit fall?

The answer depends on when you asked.

On February 12, 2026, the available figures showed a decline in operating profit. On March 2, a correction to variable costs reversed that conclusion.

This project demonstrates how to reproduce both answers using the information available at each point in time.

Example Press, its financial figures, source labels and reporting dates are fictional.

## What the software does

The program compares two reporting periods for a single product and explains the change in operating profit through four contributions.

- Sales volume
- Realized selling price
- Variable cost per unit
- Fixed costs

It validates the supplied figures, selects the latest eligible revision and reconciles the contributions to the reported change in operating profit.

## Worked example

| Example Press · USD | Original | Corrected |
|---|---:|---:|
| 2024 operating profit | 20,000 | 20,000 |
| Volume contribution | +9,500 | +9,800 |
| Price contribution | +11,000 | +11,000 |
| Variable cost contribution | −16,500 | −13,200 |
| Fixed cost contribution | −6,000 | −6,000 |
| 2025 operating profit | 18,000 | 21,600 |
| **Change in profit** | **−2,000** | **+1,600** |

Both columns describe the same business and fiscal year.

A $3,600 correction to variable costs changes the direction of reported profit growth.

[Inspect the source data](examples/press.csv) · [Original report](examples/initial.txt) · [Corrected report](examples/revised.json)

## Run locally

Requires Python 3.11 or later.

The example runs offline using the Python standard library. No external accounts or API keys are required.

### Reproduce the original report

```sh
python -m bridge examples/press.csv --base 2024-12-31 --current 2025-12-31 --as-of 2026-02-12T14:00:00Z
```

Expected change in operating profit is −$2,000.

### Reproduce the correction

```sh
python -m bridge examples/press.csv --base 2024-12-31 --current 2025-12-31 --as-of 2026-03-02T09:30:00Z --json
```

Expected change in operating profit is +$1,600.

### Run the tests

```sh
python -m unittest discover -s tests -v
```

The test suite covers calculation accuracy, revision boundaries, invalid inputs, rounding and reproduction of the published reports.

## Inspect the implementation

- [Evidence selection](bridge/evidence.py)
- [Financial calculations](bridge/model.py)
- [Report generation](bridge/report.py)
- [Automated tests](tests/)
- [Method and limitations](docs/method.md)

## Relationship to FIF

Financial Intelligence Factory (FIF) is the flagship product of Lexvion Solutions, founded by Alexander Minnick.

FIF is being developed to help people discover, investigate and evaluate financial opportunities.

This standalone project illustrates one principle behind that work. Financial calculations should remain traceable to their inputs and reproducible using the evidence available at a specified time.

The example runs without artificial intelligence. It does not contain the private FIF application.

## Limitations

The calculation requires comparable reporting periods, consistent accounting definitions and a defensible separation of fixed and variable costs.

It cannot independently authenticate source documents, establish the economic cause of a change or determine whether an investment is attractive.

No investment recommendation or investment performance claim is made.

## Future possibilities

- Compare multiple evidence cutoffs in a single command.
- Identify individual input changes between revisions.
- Explore multi-product calculations where sufficient information is available.

These are proposed extensions.

## License

This standalone repository is released under the [MIT License](LICENSE).

Copyright © 2026 Alexander Minnick.

The license applies to the materials released in this repository. Other FIF software, research, data and proprietary assets remain outside this release.
