"""Command line: python -m signalscan data [options]"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .dataset import Dataset
from .profiles import audit
from .report import refusal_list, to_markdown


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="signalscan",
        description="Audit a dataset for the common ways noise looks like signal.")
    ap.add_argument("data", nargs="?", default="data",
                    help="directory of CSVs (default: data)")
    ap.add_argument("--markdown", metavar="FILE",
                    help="write the full report as Markdown")
    ap.add_argument("--refusals", metavar="FILE",
                    help="write just the discarded claims, phrased as refusals")
    ap.add_argument("--fast", action="store_true",
                    help="fewer resampling draws, for a quick look")
    ap.add_argument("--only", metavar="VERDICT",
                    help="print only findings with this verdict "
                         "(signal, noise, trap, structural, trivial, underpowered)")
    args = ap.parse_args(argv)

    try:
        ds = Dataset(args.data)
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(f"scanning {ds!r}{' (fast)' if args.fast else ''} ...\n", file=sys.stderr)
    report = audit(ds, fast=args.fast)

    if args.only:
        from .core import Verdict
        try:
            want = Verdict(args.only.lower())
        except ValueError:
            print(f"error: unknown verdict {args.only!r}", file=sys.stderr)
            return 2
        for f in report.of(want):
            print(f)
    else:
        print(report)

    if args.markdown:
        Path(args.markdown).write_text(to_markdown(report), encoding="utf-8")
        print(f"\nwrote {args.markdown}", file=sys.stderr)
    if args.refusals:
        Path(args.refusals).write_text(refusal_list(report), encoding="utf-8")
        print(f"wrote {args.refusals}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
