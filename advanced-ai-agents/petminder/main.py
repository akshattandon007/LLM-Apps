#!/usr/bin/env python3
"""PetMinder — Pet Care Coordination Agent.

A multi-agent system that coordinates:
1. DietCheck Agent — checks food toxicity for pets
2. MedTracker Agent — manages medication schedules
3. EmergencyPrep Agent — finds nearby/emergency vets
4. SitterBrief Agent — generates comprehensive pet-sitting guides

Usage:
  python main.py diet-check --food chocolate --species dog
  python main.py med-schedule --medication Heartgard --frequency monthly
  python main.py emergency --location "New York, NY"
  python main.py sitter-brief --name Buddy --species dog --breed Labrador
  python main.py interactive    # Full interactive mode
"""

import argparse
import os
import sys

# Add parent to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agents.dietcheck import DietCheckAgent
from agents.emergencyprep import EmergencyChecklist, EmergencyPrepAgent
from agents.medtracker import MedTrackerAgent
from agents.sitterbrief import SitterBriefAgent


def cmd_diet_check(args):
    """Check if a food is toxic to your pet."""
    agent = DietCheckAgent()
    result = agent.check_food(args.food, args.species)
    print(f"\n🔍 DietCheck Agent — Food Safety Analysis\n{'=' * 50}")
    print(f"  Item:    {result['food']}")
    print(f"  Species: {result['species'].capitalize()}")
    print(f"  Status:  {result['status'].replace('_', ' ').upper()}")
    print(f"\n  {result['message']}")
    if result.get("symptoms"):
        print(f"  Symptoms: {result['symptoms']}")
    if result.get("action"):
        print(f"  Action:   {result['action']}")


def cmd_med_schedule(args):
    """Generate a medication schedule for a pet."""
    agent = MedTrackerAgent()
    # Try to look up the medication first
    info = agent.suggest_medication_info(args.medication)
    if info:
        print(f"\n💊 MedTracker — Known Medication\n{'=' * 50}")
        print(f"  {info['medication']}")
        print(f"  Purpose:  {info['purpose']}")
        print(f"  Usual:    {info['frequency']}")
        print(f"  Notes:    {info['notes']}")
        frequency = info["frequency"]
    else:
        print(f"\n💊 MedTracker — Custom Medication\n{'=' * 50}")
        print(f"  Medication: {args.medication}")
        frequency = args.frequency or "daily"

    schedule = agent.build_schedule(
        args.medication,
        frequency,
        start_date=args.start_date,
        duration_days=args.duration,
    )
    print(
        f"\n📅 Schedule ({schedule['dose_count']} doses over {schedule['duration_days']} days)"
    )
    for dose in schedule["schedule"][:10]:
        print(f"  • {dose}")
    if schedule["dose_count"] > 10:
        print(f"  • ... and {schedule['dose_count'] - 10} more doses")


def cmd_emergency(args):
    """Find emergency veterinary services near a location."""
    agent = EmergencyPrepAgent()
    print(f"\n🚨 EmergencyPrep Agent — Vet Locator\n{'=' * 50}")
    result = agent.find_nearest_vet(args.location)
    print(result.get("summary", result.get("message", "No results.")))


def cmd_sitter_brief(args):
    """Generate a comprehensive pet-sitting guide."""
    agent = SitterBriefAgent()
    DietCheckAgent()
    med_agent = MedTrackerAgent()
    emergency_agent = EmergencyPrepAgent()

    # Gather data from other agents
    diet_info = {"diet_notes": args.diet_notes} if args.diet_notes else {}
    med_info = (
        med_agent.build_schedule(
            args.medication or "None listed",
            args.med_frequency or "daily",
        )
        if args.medication
        else None
    )

    emergency_info = None
    if args.location:
        emergency_info = emergency_agent.find_nearest_vet(args.location)

    brief = agent.generate_brief(
        pet_name=args.name,
        species=args.species,
        breed=args.breed,
        diet_info=diet_info,
        medication_info=med_info,
        emergency_info=emergency_info,
        additional_notes=args.notes,
    )
    print(f"\n{brief}")

    if args.include_checklist:
        print(f"\n\n{agent.generate_checklist()}")


def cmd_interactive():
    """Run PetMinder in full interactive mode."""
    print("\n🐾 PetMinder — Pet Care Coordination Agent")
    print("=" * 55)
    print("  Ask me anything about your pet's health & care!\n")

    while True:
        print("\nOptions:")
        print("  1. 🍽️  Check if a food is safe for your pet")
        print("  2. 💊  Build a medication schedule")
        print("  3. 🏥  Find emergency vets near you")
        print("  4. 📋  Generate a pet sitter brief")
        print("  5. ✅  Emergency preparedness checklist")
        print("  6. ❌  Exit")
        choice = input("\nChoice (1-6): ").strip()

        if choice == "1":
            food = input("Food item to check: ").strip()
            species = input("Species (dog/cat): ").strip().lower() or "dog"
            cmd_diet_check(type("Args", (), {"food": food, "species": species})())

        elif choice == "2":
            med = input("Medication name: ").strip()
            freq = (
                input("Frequency (daily/twice daily/weekly/monthly): ").strip()
                or "daily"
            )
            days = input("Duration in days (default 30): ").strip()
            duration = int(days) if days.isdigit() else 30
            agent = MedTrackerAgent()
            info = agent.suggest_medication_info(med)
            freq_use = info["frequency"] if info else freq
            schedule = agent.build_schedule(med, freq_use, duration_days=duration)
            print(f"\n📅 Schedule for {med} ({schedule['dose_count']} doses)")
            for dose in schedule["schedule"][:10]:
                print(f"  • {dose}")
            if schedule["dose_count"] > 10:
                print(f"  • ... and {schedule['dose_count'] - 10} more")

        elif choice == "3":
            loc = input("Location (city, state or address): ").strip()
            if loc:
                cmd_emergency(type("Args", (), {"location": loc})())
            else:
                print("  ⚠️  Location is required.")

        elif choice == "4":
            name = input("Pet's name: ").strip()
            species = input("Species (dog/cat): ").strip().lower() or "dog"
            breed = input("Breed: ").strip() or "Unknown"
            diet = input("Diet notes (optional): ").strip()
            med = input("Medication (optional): ").strip()
            loc = input("Your location (for emergency vets, optional): ").strip()
            notes = input("Additional notes for sitter: ").strip()
            cmd_sitter_brief(
                type(
                    "Args",
                    (),
                    {
                        "name": name,
                        "species": species,
                        "breed": breed,
                        "diet_notes": diet,
                        "medication": med or None,
                        "med_frequency": None,
                        "location": loc or None,
                        "notes": notes or None,
                        "include_checklist": True,
                    },
                )()
            )

        elif choice == "5":
            print(f"\n✅ EMERGENCY PREPAREDNESS CHECKLIST\n{'=' * 55}")
            checklist = EmergencyChecklist.generate_checklist()
            for category, items in checklist:
                print(f"\n{category}")
                for item in items:
                    print(f"  ☐ {item}")

        elif choice == "6":
            print("\n  Bye! 🐾 Keep your pets safe!")
            break

        else:
            print("  ⚠️  Invalid choice. Please enter 1-6.")


def main():
    parser = argparse.ArgumentParser(
        description="PetMinder — Pet Care Coordination Agent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py diet-check --food chocolate --species dog
  python main.py med-schedule --medication Heartgard --frequency monthly
  python main.py emergency --location "New York, NY"
  python main.py sitter-brief --name Buddy --species dog --breed Labrador --location "Austin, TX"  # noqa: E501
  python main.py interactive
        """,
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # diet-check
    dc = subparsers.add_parser("diet-check", help="Check if a food is toxic")
    dc.add_argument("--food", required=True, help="Food item to check")
    dc.add_argument(
        "--species", default="dog", choices=["dog", "cat"], help="Pet species"
    )

    # med-schedule
    ms = subparsers.add_parser("med-schedule", help="Generate medication schedule")
    ms.add_argument("--medication", required=True, help="Medication name")
    ms.add_argument(
        "--frequency",
        choices=[
            "daily",
            "twice daily",
            "weekly",
            "monthly",
            "every 3 months",
            "as needed",
        ],
        help="Dosing frequency",
    )
    ms.add_argument("--start-date", help="Start date (YYYY-MM-DD)")
    ms.add_argument("--duration", type=int, default=30, help="Duration in days")

    # emergency
    em = subparsers.add_parser("emergency", help="Find emergency vets")
    em.add_argument("--location", required=True, help="City, state or address")

    # sitter-brief
    sb = subparsers.add_parser("sitter-brief", help="Generate pet-sitting guide")
    sb.add_argument("--name", required=True, help="Pet's name")
    sb.add_argument(
        "--species", default="dog", choices=["dog", "cat"], help="Pet species"
    )
    sb.add_argument("--breed", default="Unknown", help="Pet's breed")
    sb.add_argument("--diet-notes", help="Dietary instructions")
    sb.add_argument("--medication", help="Active medication name")
    sb.add_argument("--med-frequency", help="Medication frequency")
    sb.add_argument("--location", help="Your location for emergency vet lookup")
    sb.add_argument("--notes", help="Additional notes for sitter")
    sb.add_argument(
        "--include-checklist", action="store_true", help="Include handoff checklist"
    )

    # interactive
    subparsers.add_parser("interactive", help="Full interactive mode")

    args = parser.parse_args()

    if not args.command or args.command == "interactive":
        cmd_interactive()
    elif args.command == "diet-check":
        cmd_diet_check(args)
    elif args.command == "med-schedule":
        cmd_med_schedule(args)
    elif args.command == "emergency":
        cmd_emergency(args)
    elif args.command == "sitter-brief":
        cmd_sitter_brief(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
