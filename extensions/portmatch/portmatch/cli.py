"""PortMatch CLI — command-line interface for travel plug matching."""

import argparse
import sys

from .database import DEVICE_PRESETS, list_countries, lookup_country, search_countries
from .matcher import (
    CountryInfo,
    get_plug_description,
    match_device,
    resolve_device,
)


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="portmatch",
        description="Find the right travel plug adapter and voltage converter for any destination.",
        epilog="Examples:\n"
        "  portmatch thailand\n"
        "  portmatch thailand --devices phone-charger laptop-charger hair-dryer\n"
        '  portmatch uk --devices "Hair Dryer" --plug A --vmin 110 --vmax 120\n'
        "  portmatch --list-countries\n"
        "  portmatch --search america",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "country",
        nargs="?",
        help="Destination country name (e.g. 'Thailand', 'United Kingdom', 'Japan')",
    )
    parser.add_argument(
        "-d",
        "--devices",
        nargs="+",
        help="Device(s) to check. Use preset names or custom names. "
        f"Presets: {', '.join(sorted(DEVICE_PRESETS.keys()))}",
    )
    parser.add_argument(
        "--plug",
        help="Plug type for custom devices (A, B, C, D, E, F, G, H, I, J, K, L, M, N, O). Default: A",
        default=None,
    )
    parser.add_argument(
        "--vmin",
        type=int,
        help="Minimum rated voltage for custom devices (e.g. 100)",
        default=None,
    )
    parser.add_argument(
        "--vmax",
        type=int,
        help="Maximum rated voltage for custom devices (e.g. 240)",
        default=None,
    )
    parser.add_argument(
        "--list-countries",
        action="store_true",
        help="List all supported countries and their plug/voltage info",
    )
    parser.add_argument(
        "--search",
        metavar="QUERY",
        help="Search for a country by partial name",
    )
    parser.add_argument(
        "-v",
        "--version",
        action="store_true",
        help="Show version and exit",
    )

    return parser


def show_country_info(country: CountryInfo) -> str:
    """Format country electrical info as a string."""
    plug_descriptions = "\n".join(
        f"  • {get_plug_description(p)}" for p in country.plug_types
    )
    lines = [
        f"📍 {country.name}",
        f"   Voltage: {country.voltage}V",
        f"   Frequency: {country.frequency} Hz",
        f"   Plug types: {', '.join(country.plug_types)}",
        f"   {plug_descriptions}",
    ]
    return "\n".join(lines)


def format_result(device_name: str, country_name: str, result) -> str:
    """Format a single device match result."""
    status = "✅ COMPATIBLE" if result.compatible else "❌ INCOMPATIBLE"
    lines = [
        f"── {device_name} ──",
        f"   Status: {status}",
        f"   {result.adapter_description}",
        f"   {result.converter_description}",
        f"   💡 {result.warning}",
    ]
    return "\n".join(lines)


def run(args: list[str] | None = None) -> int:
    """Run the CLI. Returns exit code."""
    parser = create_parser()
    parsed = parser.parse_args(args)

    if parsed.version:
        from . import __version__

        print(f"PortMatch v{__version__}")
        return 0

    if parsed.list_countries:
        countries = list_countries()
        print(f"🌍 PortMatch supports {len(countries)} countries/territories:\n")
        for c in countries:
            plugs = ", ".join(c["plug_types"])
            print(
                f"  {c['name']:35s}  {c['voltage']}V  {c['frequency']}Hz  Plugs: {plugs}"
            )
        return 0

    if parsed.search:
        results = search_countries(parsed.search)
        if not results:
            print(f"No countries found matching '{parsed.search}'")
            return 1
        print(f"Countries matching '{parsed.search}':\n")
        for c in results:
            plugs = ", ".join(c["plug_types"])
            print(
                f"  {c['name']:35s}  {c['voltage']}V  {c['frequency']}Hz  Plugs: {plugs}"
            )
        return 0

    if not parsed.country:
        parser.print_help()
        return 0

    # Look up destination country
    country_data = lookup_country(parsed.country)
    if country_data is None:
        print(f"❌ Country '{parsed.country}' not found.")
        print("   Try --search for partial matches, or --list-countries to see all.")
        return 1

    country = CountryInfo(
        name=country_data["name"],
        plug_types=country_data["plug_types"],
        voltage=country_data["voltage"],
        frequency=country_data["frequency"],
    )

    print(f"\n{'=' * 60}")
    print(show_country_info(country))
    print(f"{'=' * 60}\n")

    # Determine devices to check
    if parsed.devices:
        device_refs = parsed.devices
        plug = parsed.plug or "A"
        vmin = parsed.vmin
        vmax = parsed.vmax

        results = []
        for ref in device_refs:
            device = resolve_device(
                ref, plug_type=plug, voltage_min=vmin, voltage_max=vmax
            )
            result = match_device(device, country)
            results.append((device, result))

        # Print results
        all_compatible = True
        for device, result in results:
            print(format_result(device.name, country.name, result))
            print()
            if not result.compatible:
                all_compatible = False

        # Summary
        print(f"{'=' * 60}")
        if all_compatible:
            print(
                f"✅ All devices are compatible with {country.name}'s electrical system."
            )
            print("   You just need a simple plug adapter.")
        else:
            print("⚠️  Some devices need attention — see warnings above.")
            print(
                "   DO NOT plug incompatible devices directly — risk of fire or damage."
            )
        print(f"{'=' * 60}")
    else:
        # No devices specified — just show country info and suggest common devices
        print("ℹ️  No devices specified. Run with --devices to check specific devices.")
        print("\nCommon devices to check:")
        presets = sorted(DEVICE_PRESETS.keys())
        for i in range(0, len(presets), 4):
            chunk = presets[i : i + 4]
            print(f"  {'  '.join(f'{p:25s}' for p in chunk)}")
        print(
            f'\nExample: portmatch "{country.name}" --devices phone-charger laptop-charger hair-dryer'
        )

    return 0


def main():
    sys.exit(run())
