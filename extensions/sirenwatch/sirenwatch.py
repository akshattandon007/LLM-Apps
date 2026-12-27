#!/usr/bin/env python3
"""SirenWatch — Active emergency alerts for your location.
Queries the NWS API for severe weather, amber alerts, evacuation orders,
boil-water advisories, and more.

Usage:
    python sirenwatch.py 90210          # by ZIP code
    python sirenwatch.py --lat 34.05 --lng -118.25   # by coordinates
    python sirenwatch.py --all          # all active US alerts
    python sirenwatch.py --poll 300     # poll every 5 minutes (CTRL+C to stop)
"""

import argparse
import json
import sys
import time
from datetime import UTC, datetime

from alerts import (
    Alert,
    NWS_APIError,
    fetch_alerts_by_point,
    fetch_all_active_alerts,
)
from geocode import zip_to_coords


def format_alerts(alerts: list[Alert], brief: bool = False) -> str:
    """Format a list of Alert objects for terminal display."""
    if not alerts:
        return "✅ No active alerts for this location."

    lines: list[str] = []
    lines.extend(
        (
            f"⚠️  {len(alerts)} active alert(s) — {datetime.now(UTC).strftime('%Y-%m-%d %H:%M UTC')}",
            "",
        )
    )

    for i, alert in enumerate(alerts, 1):
        severity_tag = {
            "Extreme": "🔴 EXTREME",
            "Severe": "🟠 SEVERE",
            "Moderate": "🟡 MODERATE",
            "Minor": "🔵 MINOR",
            "Unknown": "⚪ UNKNOWN",
        }.get(alert.severity, "⚪ UNKNOWN")

        lines.extend(
            (
                f"─── Alert {i} ───",
                f"  Event:    {alert.event}",
                f"  Severity: {severity_tag}",
                f"  Area:     {alert.area}",
                f"  Expires:  {alert.expires or 'N/A'}",
                f"  Source:   {alert.sender_name or 'NWS'}",
            )
        )

        if brief:
            lines.append(f"  Headline: {alert.headline or alert.description[:120]}")
        else:
            if alert.headline:
                lines.append(f"  Headline: {alert.headline}")
            lines.append("")
            if alert.description:
                # Truncate very long descriptions
                desc = alert.description[:2000]
                lines.append("  Details:")
                for line in desc.split("\n"):
                    lines.append(f"    {line}")
            if alert.instruction:
                lines.append("  Instructions:")
                for line in alert.instruction.split("\n"):
                    lines.append(f"    {line}")

        lines.append("")

    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="SirenWatch — live emergency alerts from the NWS",
        epilog="Powered by api.weather.gov (free, no auth required)",
    )
    parser.add_argument("zipcode", nargs="?", type=str, help="US ZIP code to check")
    parser.add_argument("--lat", type=float, help="Latitude (use with --lng)")
    parser.add_argument("--lng", type=float, help="Longitude (use with --lat)")
    parser.add_argument("--all", action="store_true", help="Fetch ALL active US alerts")
    parser.add_argument(
        "--brief", action="store_true", help="Compact output (headlines only)"
    )
    parser.add_argument(
        "--poll",
        type=int,
        metavar="SECONDS",
        help="Polling interval (re-check every N seconds)",
    )
    parser.add_argument(
        "--json", action="store_true", help="Output raw JSON instead of formatted text"
    )
    parser.add_argument(
        "--no-color", action="store_true", help="Disable emoji/color (terminal-safe)"
    )
    return parser.parse_args(argv)


def main() -> int:
    args = parse_args()

    try:
        if args.all:
            alerts = fetch_all_active_alerts()
        elif args.lat is not None and args.lng is not None:
            alerts = fetch_alerts_by_point(args.lat, args.lng)
        elif args.zipcode:
            coords = zip_to_coords(args.zipcode)
            if coords is None:
                print(f"❌ Could not geocode ZIP code: {args.zipcode}")
                return 1
            alerts = fetch_alerts_by_point(coords[0], coords[1])
        else:
            print("❌ Provide a ZIP code, --lat/--lng, or --all")
            return 1

        if args.json:
            print(json.dumps([a.__dict__ for a in alerts], indent=2, default=str))
        else:
            print(format_alerts(alerts, brief=args.brief))

        # Polling loop
        if args.poll and args.poll > 0:
            print(f"\n📡 Polling every {args.poll}s — press CTRL+C to stop\n")
            try:
                while True:
                    time.sleep(args.poll)
                    if args.all:
                        fresh = fetch_all_active_alerts()
                    elif args.lat is not None and args.lng is not None:
                        fresh = fetch_alerts_by_point(args.lat, args.lng)
                    else:
                        coords = zip_to_coords(args.zipcode)
                        fresh = fetch_alerts_by_point(coords[0], coords[1])

                    if args.json:
                        print(
                            json.dumps(
                                [a.__dict__ for a in fresh], indent=2, default=str
                            )
                        )
                    else:
                        print(f"\n{'=' * 60}")
                        print(format_alerts(fresh, brief=args.brief))
            except KeyboardInterrupt:
                print("\n🛑 Polling stopped.")
                return 0

        return 0

    except NWS_APIError as e:
        print(f"❌ NWS API error: {e}", file=sys.stderr)
        return 1
    except Exception as e:  # ruff: ignore[catch-exception-or-base-exception]  # noqa: BLE001
        print(f"❌ Unexpected error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
