"""Command-line entry point."""
import argparse
import sys
from pathlib import Path

from .compare import compare
from .inputs import InputError, load_fixtures, load_schema
from .report import format_report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="tool-fixture-check",
        description="Check whether a schema change breaks saved tool calls.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    compare_command = commands.add_parser("compare", help="compare two JSON Schemas")
    compare_command.add_argument("--before", type=Path, required=True, help="baseline schema")
    compare_command.add_argument("--after", type=Path, required=True, help="candidate schema")
    compare_command.add_argument("--fixtures", type=Path, required=True, help="JSONL fixture file")
    args = parser.parse_args(argv)

    try:
        result = compare(
            load_schema(args.before),
            load_schema(args.after),
            load_fixtures(args.fixtures),
        )
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(format_report(result))
    return int(bool(result.regressions))
