#!/usr/bin/env python3
"""ShelfLife — Food storage & shelf-life lookup tool.

Find out how to store any food, how long it lasts in pantry/fridge/freezer,
and get expert storage tips. Uses USDA FoodKeeper and FDA guidelines.

Usage:
    shelflife lookup <food>       Show storage info for a food
    shelflife expired <food> <date>  Check if a food is still good
    shelflife tip <food>          Show storage tips
    shelflife list [category]     List all foods or foods in a category
    shelflife categories          List all food categories
    shelflife help                Show this help
"""

import argparse
import sys
from datetime import date, datetime

from food_data import (
    FOOD_DATABASE,
    list_categories,
    list_foods_by_category,
    search_food,
)


def parse_date(date_str: str) -> date:
    """Parse a date string in YYYY-MM-DD format."""
    try:
        return datetime.strptime(date_str.strip(), "%Y-%m-%d").date()
    except ValueError:
        print(
            f"Error: Invalid date '{date_str}'. Use YYYY-MM-DD format (e.g. 2024-03-15)"
        )
        sys.exit(1)


def days_since_opened(opened_date: date) -> int:
    """Calculate days since a food was opened."""
    return (date.today() - opened_date).days


def lookup_food(query: str):
    """Look up a food and display its storage info."""
    results = search_food(query)

    if not results:
        print(
            f"No food found matching '{query}'. Try 'shelflife list' to see available foods."
        )
        return

    for idx, food in enumerate(results):
        if idx > 0:
            print()

        name_display = food["name"].title()
        print(f"╔═══ {name_display} ═══╗")

        # Pantry
        if food["pantry"]["days"] > 0:
            print(f"  🏪 Pantry:    {food['pantry']['days']} days")
        else:
            print("  🏪 Pantry:    Not recommended")
        print(f"     tip: {food['pantry']['tip']}")

        # Fridge
        print(f"  🧊 Fridge:   {food['fridge']['days']} days")
        print(f"     tip: {food['fridge']['tip']}")

        # Freezer
        if food["freezer"]["days"] > 0:
            print(f"  ❄️  Freezer:  {food['freezer']['days']} days")
        else:
            print("  ❄️  Freezer:  Not recommended")
        print(f"     tip: {food['freezer']['tip']}")

        # Opened fridge
        if food.get("opened_fridge", {}).get("days", 0) > 0:
            print(f"  🥡 Opened:   {food['opened_fridge']['days']} days in fridge")


def expired_check(query: str, opened_date_str: str):
    """Check if a food is still good given when it was opened."""
    results = search_food(query)
    if not results:
        print(f"No food found matching '{query}'.")
        return

    opened = parse_date(opened_date_str)
    days_since = days_since_opened(opened)

    food = results[0]
    fridge_days = food.get("opened_fridge", {}).get("days", food["fridge"]["days"])

    if days_since < 0:
        print(f"❌ Error: The date '{opened_date_str}' is in the future!")
        return

    if days_since <= fridge_days:
        remaining = fridge_days - days_since
        print(f"✅ {food['name'].title()}: Still good!")
        print(
            f"   Opened {days_since} day(s) ago. It should be safe for about {remaining} more day(s) in the fridge."
        )
    else:
        overdue = days_since - fridge_days
        print(f"⚠️  {food['name'].title()}: May no longer be safe!")
        print(
            f"   Opened {days_since} day(s) ago. It's {overdue} day(s) past the recommended fridge storage ({fridge_days} days)."
        )
        if "tips" in food:
            spoil_tips = [
                t
                for t in food["tips"]
                if "discard" in t.lower() or "mold" in t.lower() or "smell" in t.lower()
            ]
            if spoil_tips:
                print(f"   💡 Tip: {spoil_tips[0]}")


def tip_food(query: str):
    """Show storage tips for a food."""
    results = search_food(query)
    if not results:
        print(f"No food found matching '{query}'.")
        return

    food = results[0]
    tips = food.get("tips", [])
    if not tips:
        print(f"No specific tips for {food['name'].title()}.")
        return

    print(f"💡 Storage Tips for {food['name'].title()}:")
    for i, tip in enumerate(tips, 1):
        print(f"  {i}. {tip}")


def list_foods(category: str | None = None):
    """List all foods, optionally filtered by category."""
    if category:
        foods = list_foods_by_category(category)
        if not foods:
            print(f"No foods found in category '{category}'.")
            print(f"Categories: {', '.join(list_categories())}")
            return
        print(f"📋 Foods in '{category.title()}':")
        for f in foods:
            print(f"  • {f.title()}")
    else:
        by_cat = {}
        for f in FOOD_DATABASE:
            by_cat.setdefault(f["category"], []).append(f["name"])
        print("📋 All Foods by Category:")
        for cat in sorted(by_cat.keys()):
            print(f"\n  {cat.title()}:")
            for name in sorted(by_cat[cat]):
                print(f"    • {name.title()}")


def show_categories():
    """List all food categories."""
    cats = list_categories()
    print("📁 Food Categories:")
    for c in cats:
        print(f"  • {c.title()}")
    print(f"\nTotal: {len(FOOD_DATABASE)} foods across {len(cats)} categories")


def main():
    parser = argparse.ArgumentParser(
        prog="shelflife",
        description="Food storage & shelf-life lookup tool. Based on USDA FoodKeeper data.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  shelflife lookup eggs
  shelflife lookup "chicken raw"
  shelflife expired milk 2024-12-01
  shelflife tip avocado
  shelflife list
  shelflife list dairy
  shelflife categories
        """,
    )

    sub = parser.add_subparsers(dest="command", help="Available commands")

    p_lookup = sub.add_parser("lookup", help="Show storage info for a food")
    p_lookup.add_argument("food", help="Food name to look up")

    p_expired = sub.add_parser("expired", help="Check if an opened food is still good")
    p_expired.add_argument("food", help="Food name")
    p_expired.add_argument("date", help="Date opened (YYYY-MM-DD)")

    p_tip = sub.add_parser("tip", help="Show storage tips for a food")
    p_tip.add_argument("food", help="Food name")

    p_list = sub.add_parser("list", help="List all foods or foods in a category")
    p_list.add_argument(
        "category", nargs="?", default=None, help="Optional category filter"
    )

    sub.add_parser("categories", help="List all food categories")

    sub.add_parser("help", help="Show this help")

    args = parser.parse_args()

    if not args.command or args.command == "help":
        parser.print_help()
        return

    command_map = {
        "lookup": lambda: lookup_food(args.food),
        "expired": lambda: expired_check(args.food, args.date),
        "tip": lambda: tip_food(args.food),
        "list": lambda: list_foods(args.category),
        "categories": show_categories,
    }

    command_map.get(args.command, parser.print_help)()


if __name__ == "__main__":
    main()
