"""CLI entry point for Plant Pal."""

import argparse
import sys
from typing import NoReturn

from plantpal.diagnostic import diagnose
from plantpal.geocode import resolve_location
from plantpal.weather import get_weather


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="plantpal",
        description="AI-powered houseplant diagnostic tool.\n"
        "Describe your plant's symptoms and get a detailed diagnosis + care plan.",
    )
    parser.add_argument(
        "--plant",
        "-p",
        required=True,
        help="Name or type of plant (e.g. 'Monstera', 'Snake Plant')",
    )
    parser.add_argument(
        "--symptoms",
        "-s",
        required=True,
        help="Describe the symptoms — yellow leaves, drooping, brown tips, etc.",
    )
    parser.add_argument(
        "--light",
        "-l",
        default="unknown",
        help="Light conditions: 'bright indirect', 'low light', 'direct sun', "
        "'north window', 'east window', etc.",
    )
    parser.add_argument(
        "--location",
        "-c",
        default=None,
        help="Your city or ZIP code (for local weather data). "
        "If omitted, weather data is skipped.",
    )
    parser.add_argument(
        "--soil",
        default="unknown",
        help="Soil type or last repot time (e.g. 'standard potting mix', "
        "'reported 6 months ago')",
    )
    parser.add_argument(
        "--watering",
        default="unknown",
        help="Watering schedule (e.g. 'once a week', 'when top inch is dry')",
    )
    parser.add_argument(
        "--model",
        default="deepseek/deepseek-v4-flash",
        help="OpenRouter model to use for diagnosis (default: deepseek/deepseek-v4-flash)",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Print debug information including raw weather data",
    )
    return parser


def main(argv: list[str] | None = None) -> NoReturn:
    """Run the Plant Pal CLI."""
    parser = build_parser()
    args = parser.parse_args(argv)

    # Step 1: Resolve location to coordinates if provided
    lat_lon = None
    if args.location:
        if args.verbose:
            print(f"[*] Resolving location: {args.location}...", file=sys.stderr)
        try:
            lat_lon = resolve_location(args.location)
            if args.verbose:
                print(
                    f"[*] Resolved to: {lat_lon['lat']}, {lat_lon['lon']}",
                    file=sys.stderr,
                )
        except Exception as e:
            print(
                f"[!] Warning: Could not resolve location '{args.location}': {e}",
                file=sys.stderr,
            )

    # Step 2: Fetch weather data if we have coordinates
    weather_info = {}
    if lat_lon:
        if args.verbose:
            print(f"[*] Fetching weather data...", file=sys.stderr)
        try:
            weather_info = get_weather(lat_lon["lat"], lat_lon["lon"])
            if args.verbose:
                print(f"[*] Weather: {weather_info}", file=sys.stderr)
        except Exception as e:
            print(
                f"[!] Warning: Could not fetch weather data: {e}",
                file=sys.stderr,
            )

    # Step 3: Generate diagnosis
    if args.verbose:
        print(f"[*] Generating diagnosis...", file=sys.stderr)

    try:
        result = diagnose(
            plant_name=args.plant,
            symptoms=args.symptoms,
            light_conditions=args.light,
            weather=weather_info,
            soil=args.soil,
            watering=args.watering,
            model=args.model,
        )
    except Exception as e:
        print(f"[!] Error generating diagnosis: {e}", file=sys.stderr)
        sys.exit(1)

    # Step 4: Print result
    print(result)
    sys.exit(0)


if __name__ == "__main__":
    main()
