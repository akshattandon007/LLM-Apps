"""CLI entry point for wanderplan."""

import sys
import textwrap
from wanderplan.coordinator import TripCoordinator


EXAMPLE_INPUTS = [
    "Paris tomorrow, interested in sightseeing and food, moderate pace, walking",
    "Tokyo next week, culture and nature, packed pace, public transit",
    "Barcelona this weekend, food and shopping, relaxed pace, 10am to 9pm",
    "London on 2026-01-15, museums and parks, walking, moderate pace",
]


def format_plan(plan) -> str:
    """Format the trip plan as a readable text output."""
    lines = []
    lines.append("=" * 62)
    lines.append(f"  🌍  {plan.preferences.destination.upper()} — {plan.preferences.date}")
    lines.append("=" * 62)

    # Weather
    lines.append(f"\n🌤️  WEATHER")
    lines.append(f"   {plan.weather.summary}")
    for w in plan.weather.warnings:
        lines.append(f"   ⚠  {w}")

    # Itinerary
    lines.append(f"\n📋  ITINERARY ({len(plan.itinerary.slots)} stops)")
    lines.append("-" * 62)
    for slot in plan.itinerary.slots:
        icon = "🏠" if slot.poi.indoor else "🌳"
        note = f"  — {slot.note}" if slot.note else ""
        lines.append(f"  {slot.start_time} – {slot.end_time}  {icon}  {slot.poi.name}{note}")
    lines.append("-" * 62)

    # Packing
    if plan.packing_list:
        lines.append(f"\n🎒  PACKING LIST ({len(plan.packing_list)} items)")
        for item in plan.packing_list:
            note = f" — {item.note}" if item.note else ""
            qty = f" x{item.quantity}" if item.quantity > 1 else ""
            lines.append(f"   □ {item.item}{qty}{note}")

    lines.append("")
    return "\n".join(lines)


def main():
    """Main CLI entry point."""
    args = sys.argv[1:]

    if not args:
        print("🌍  WANDERPLAN — Multi-Agent Day Trip Planner")
        print("=" * 50)
        print("\nDescribe your trip in natural language:")
        print("\nExamples:")
        for ex in EXAMPLE_INPUTS:
            print(f"  • {ex}")
        print("\nOr pass it as a command-line argument:")
        print("  python -m wanderplan.cli Paris tomorrow sightseeing food")
        print("  python -m wanderplan.cli \"Barcelona this weekend, food and shopping\"")
        print()
        user_input = input("Your trip description: ").strip()
        if not user_input:
            print("No input provided. Exiting.")
            sys.exit(1)
    else:
        user_input = " ".join(args)

    coordinator = TripCoordinator()
    plan = coordinator.plan(user_input)
    print()
    print(format_plan(plan))


if __name__ == "__main__":
    main()
