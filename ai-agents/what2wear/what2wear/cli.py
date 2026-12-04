"""Command-line interface for What2Wear.

Usage:
    python -m what2wear <city-name>
    python -m what2wear "New York"
    python -m what2wear London --no-colour
"""

import argparse
import sys
from typing import NoReturn

from . import __version__
from .outfit import get_outfit_for_location
from .weather import geocode


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="what2wear",
        description="What2Wear — daily outfit suggestions based on live weather",
        epilog="Powered by Open-Meteo (free weather data, no API key needed)",
    )
    parser.add_argument(
        "location",
        nargs="?",
        help="City name (e.g. 'London', 'New York', 'Tokyo')",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parser.add_argument(
        "--no-colour",
        action="store_true",
        help="Disable coloured output",
    )
    return parser


def format_outfit_suggestion(suggestion: dict, no_colour: bool = False) -> str:
    """Format the outfit suggestion as a readable string."""
    lines: list[str] = []
    lines.append(f"  {_label('Weather', no_colour)}  {suggestion['weather_summary']}")
    lines.append("")
    lines.append(f"  {_header('👔 OUTFIT RECOMMENDATION', no_colour)}")
    lines.append(f"  {_label('Top', no_colour)}       {suggestion['top']}")
    lines.append(f"  {_label('Bottom', no_colour)}    {suggestion['bottom']}")
    lines.append(f"  {_label('Footwear', no_colour)}  {suggestion['footwear']}")
    if suggestion.get("outerwear"):
        lines.append(f"  {_label('Outerwear', no_colour)} {suggestion['outerwear']}")

    if suggestion.get("accessories"):
        lines.append("")
        lines.append(f"  {_subheader('Accessories', no_colour)}")
        for acc in suggestion["accessories"]:
            lines.append(f"    • {acc}")

    if suggestion.get("notes"):
        lines.append("")
        lines.append(f"  {_subheader('Notes', no_colour)}")
        for note in suggestion["notes"]:
            lines.append(f"    • {note}")

    lines.append("")
    lines.append(f"  ─── {_dim('what2wear v' + __version__, no_colour)} ───")
    return "\n".join(lines)


def _header(text: str, no_colour: bool) -> str:
    if no_colour:
        return text
    return f"\033[1;36m{text}\033[0m"


def _subheader(text: str, no_colour: bool) -> str:
    if no_colour:
        return text
    return f"\033[1;33m{text}\033[0m"


def _label(text: str, no_colour: bool) -> str:
    if no_colour:
        return f"{text}:"
    return f"\033[1;37m{text}:\033[0m"


def _dim(text: str, no_colour: bool) -> str:
    if no_colour:
        return text
    return f"\033[2;37m{text}\033[0m"


def main(argv: list[str] | None = None) -> None:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)

    location = args.location
    if not location:
        location = input("📍 Enter your city: ").strip()
        if not location:
            print("No location provided.", file=sys.stderr)
            sys.exit(1)

    try:
        suggestion = get_outfit_for_location(location)
        print(format_outfit_suggestion(suggestion, no_colour=args.no_colour))
    except RuntimeError as e:
        print(f"❌ {e}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nCancelled.")
        sys.exit(0)


if __name__ == "__main__":
    main()
