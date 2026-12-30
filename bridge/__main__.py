"""Run with python -m bridge from the repository root."""

import argparse
from pathlib import Path
import sys

from .evidence import parse_cutoff, parse_date, select
from .model import decompose
from .report import render_json, render_text


class Once(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            parser.error(f"repeated option {option_string}")
        setattr(namespace, self.dest, values)


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="python -m bridge", allow_abbrev=False,
        description="Explain a change in operating profit using a dated, single-product ledger.",
    )
    parser.add_argument("ledger", type=Path, help="path to an unquoted CSV file")
    for name in ("--base", "--current"):
        parser.add_argument(name, action=Once, required=True, metavar="YYYY-MM-DD",
                            type=parse_date, help="inclusive period end")
    parser.add_argument("--as-of", action=Once, required=True, type=parse_cutoff,
                        metavar="YYYY-MM-DDTHH:MM:SSZ", help="inclusive evidence cutoff in UTC")
    parser.add_argument("--json", action=Once, nargs=0, help="include exact effects and row digests")
    args = parser.parse_args()
    try:
        base, current = select(args.ledger, args.base, args.current, args.as_of)
        result = decompose(base, current)
    except OSError:
        print("error: cannot read ledger", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    render = render_json if args.json is not None else render_text
    print(render(base, current, args.as_of, result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
