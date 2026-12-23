"""Command line interface for research-brief."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from . import __version__
from .core import (
    DEFAULT_MAX_AGE_DAYS,
    GateError,
    build_brief,
    render_markdown,
    write_claims_jsonl,
)


class BadUsage(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise BadUsage(message)


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(
        prog="research-brief",
        description="Chain public watch tools into one dated, cited brief and gate every line.",
    )
    parser.add_argument("bundle", nargs="?", help="JSON bundle of youtube, web, news and contact outputs")
    parser.add_argument("--json", action="store_true", help="print the brief as JSON (the default)")
    parser.add_argument("--markdown", action="store_true", help="print the brief as Markdown")
    parser.add_argument("--claims-out", help="write the gated claim rows as JSONL")
    parser.add_argument("--date", dest="run_date", help="override the ISO run date (YYYY-MM-DD)")
    parser.add_argument(
        "--max-age-days",
        type=int,
        default=DEFAULT_MAX_AGE_DAYS,
        help="maximum age of checked_at in days (default %d)" % DEFAULT_MAX_AGE_DAYS,
    )
    parser.add_argument("--version", action="version", version="research-brief " + __version__)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    except BadUsage as exc:
        parser.print_usage(sys.stderr)
        print("research-brief: error: %s" % exc, file=sys.stderr)
        return 2
    except SystemExit as exc:
        return int(exc.code or 0)

    if not args.bundle:
        parser.print_usage(sys.stderr)
        print("research-brief: error: a bundle JSON file is required", file=sys.stderr)
        return 2
    if args.max_age_days < 1:
        print("research-brief: error: --max-age-days must be 1 or more", file=sys.stderr)
        return 2

    path = Path(args.bundle)
    if not path.is_file():
        print("research-brief: error: file not found: %s" % args.bundle, file=sys.stderr)
        return 2
    try:
        bundle = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print("research-brief: error: could not read bundle: %s" % exc, file=sys.stderr)
        return 2

    try:
        brief = build_brief(
            bundle,
            run_date=args.run_date,
            max_age_days=args.max_age_days,
            today=date.today(),
        )
        if args.claims_out:
            write_claims_jsonl(args.claims_out, brief)
    except GateError as exc:
        print(json.dumps({
            "status": "gate_failed",
            "error": str(exc),
            "failures": [{"row": n, "reason": reason} for n, reason in exc.failures],
        }, ensure_ascii=False))
        return 2
    except (OSError, ValueError) as exc:
        print("research-brief: error: %s" % exc, file=sys.stderr)
        return 2

    if args.markdown:
        print(render_markdown(brief), end="")
    else:
        print(json.dumps(brief, indent=2, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
