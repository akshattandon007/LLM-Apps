"""CLI entry point: python3 -m priceper <args>"""

import sys
import argparse

from .parser import parse_price_string, PriceEntry
from .compare import compare_entries
from .display import print_comparison, print_error, print_help


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="priceper",
        description="Compare unit prices to find the best value.",
        add_help=False,
    )
    parser.add_argument("prices", nargs="*", help="Price strings to compare")
    parser.add_argument("-i", "--interactive", action="store_true",
                        help="Interactive mode")
    parser.add_argument("--no-color", action="store_true",
                        help="Disable ANSI color output")
    parser.add_argument("-h", "--help", action="store_true",
                        help="Show help")
    return parser.parse_args(argv)


def run_interactive(use_color: bool) -> None:
    """Interactive mode — enter prices one by one."""
    print("PricePer — Interactive Mode")
    print("Enter price strings (one per line). Empty line to finish.")
    print()

    entries: list[PriceEntry] = []
    line_no = 1
    while True:
        try:
            raw = input(f"  [{line_no}] > ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not raw:
            break

        try:
            entry = parse_price_string(raw)
            entries.append(entry)
            line_no += 1
        except ValueError as e:
            print_error(str(e))

    if entries:
        result = compare_entries(entries)
        print_comparison(result, use_color=use_color)
    else:
        print("No valid entries to compare.")


def run_from_stdin(use_color: bool) -> None:
    """Read price strings from stdin (one per line)."""
    entries: list[PriceEntry] = []
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            entries.append(parse_price_string(line))
        except ValueError as e:
            print_error(str(e))

    if entries:
        result = compare_entries(entries)
        print_comparison(result, use_color=use_color)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    use_color = not args.no_color and sys.stdout.isatty()

    if args.help:
        print_help()
        return 0

    if args.interactive:
        run_interactive(use_color)
        return 0

    # If no args and stdin is a pipe, read from stdin
    if not args.prices and not sys.stdin.isatty():
        run_from_stdin(use_color)
        return 0

    # No prices given and no pipe
    if not args.prices:
        print_help()
        return 0

    # Parse positional args
    entries: list[PriceEntry] = []
    for raw in args.prices:
        try:
            entries.append(parse_price_string(raw))
        except ValueError as e:
            print_error(str(e))
            return 1

    result = compare_entries(entries)
    print_comparison(result, use_color=use_color)
    return 0


if __name__ == "__main__":
    sys.exit(main())
