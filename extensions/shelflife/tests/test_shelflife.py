#!/usr/bin/env python3
"""Tests for ShelfLife — food storage and shelf-life lookup."""

import os
import sys
from datetime import date, timedelta

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from food_data import (
    FOOD_DATABASE,
    list_categories,
    list_foods_by_category,
    search_food,
)
from shelflife import (
    expired_check,
    list_foods,
    lookup_food,
    parse_date,
    show_categories,
    tip_food,
)


def test_search_food_exact():
    """Exact name search returns the food as the only result."""
    results = search_food("milk")
    assert len(results) >= 1
    assert results[0]["name"] == "milk"


def test_search_food_alias():
    """Alias search finds the correct food."""
    results = search_food("cheddar")
    assert len(results) >= 1
    assert results[0]["name"] == "cheese hard"


def test_search_food_partial():
    """Partial match works."""
    results = search_food("chicken")
    assert len(results) >= 1
    names = [r["name"] for r in results]
    assert "chicken raw" in names


def test_search_food_not_found():
    """Returns empty list for unknown foods."""
    results = search_food("zzznotafood")
    assert results == []


def test_search_food_case_insensitive():
    """Search is case-insensitive."""
    results1 = search_food("MILK")
    results2 = search_food("milk")
    assert results1 == results2


def test_database_has_required_fields():
    """Every food entry has all required fields."""
    required = {"name", "category", "pantry", "fridge", "freezer", "tips"}
    for food in FOOD_DATABASE:
        for field in required:
            assert field in food, f"Food '{food['name']}' missing field '{field}'"
        assert isinstance(food["tips"], list), (
            f"Food '{food['name']}' tips is not a list"
        )


def test_database_all_categories_valid():
    """Categories are sensible."""
    valid_categories = {
        "dairy",
        "meat",
        "seafood",
        "fruit",
        "vegetable",
        "grains",
        "canned",
        "condiment",
        "spices",
        "frozen",
    }
    for food in FOOD_DATABASE:
        assert food["category"] in valid_categories, (
            f"Food '{food['name']}' has invalid category '{food['category']}'"
        )


def test_list_categories():
    """Returns sorted unique categories."""
    cats = list_categories()
    assert isinstance(cats, list)
    assert len(cats) >= 5
    assert "dairy" in cats
    assert "meat" in cats
    # Verify sorted
    assert cats == sorted(cats), "Categories not sorted"


def test_list_foods_by_category():
    """Returns foods for a valid category."""
    foods = list_foods_by_category("dairy")
    assert len(foods) >= 3
    assert "milk" in foods


def test_list_foods_by_category_nonexistent():
    """Returns empty list for invalid category."""
    foods = list_foods_by_category("nonexistent")
    assert foods == []


def test_parse_date_valid():
    """Parse a valid date string."""
    d = parse_date("2024-03-15")
    assert d == date(2024, 3, 15)


def test_parse_date_invalid(capsys):
    """Invalid date string exits with error."""
    try:
        parse_date("not-a-date")
        assert False, "Should have exited"
    except SystemExit:
        captured = capsys.readouterr()
        assert "Error: Invalid date" in captured.out


def test_lookup_food_output(capsys):
    """lookup_food prints storage info."""
    lookup_food("milk")
    captured = capsys.readouterr()
    assert "Milk" in captured.out or "milk" in captured.out
    assert "Fridge" in captured.out
    assert "Freezer" in captured.out


def test_lookup_food_not_found(capsys):
    """lookup_food for unknown food prints not-found."""
    lookup_food("zzzimaginary")
    captured = capsys.readouterr()
    assert "No food found" in captured.out


def test_expired_check_still_good(capsys):
    """Expired check for recently opened food says it's good."""
    opened = (date.today() - timedelta(days=1)).isoformat()
    expired_check("milk", opened)
    captured = capsys.readouterr()
    assert "Still good" in captured.out


def test_expired_check_spoiled(capsys):
    """Expired check for long-opened food says it may be unsafe."""
    opened = (date.today() - timedelta(days=30)).isoformat()
    expired_check("milk", opened)
    captured = capsys.readouterr()
    assert "May no longer be safe" in captured.out


def test_expired_check_future_date(capsys):
    """Future date in expired check shows error."""
    opened = (date.today() + timedelta(days=10)).isoformat()
    expired_check("milk", opened)
    captured = capsys.readouterr()
    assert "future" in captured.out.lower() or "Error" in captured.out


def test_tip_food(capsys):
    """tip_food prints storage tips."""
    tip_food("eggs")
    captured = capsys.readouterr()
    assert "Storage Tips" in captured.out
    assert "float test" in captured.out.lower() or "eggs" in captured.out.lower()


def test_tip_food_not_found(capsys):
    """tip_food for unknown food prints not-found."""
    tip_food("zzzimaginary")
    captured = capsys.readouterr()
    assert "No food found" in captured.out


def test_list_foods_all(capsys):
    """list_foods without category shows all foods grouped."""
    list_foods()
    captured = capsys.readouterr()
    assert "All Foods by Category" in captured.out
    assert "Dairy:" in captured.out or "dairy:" in captured.out


def test_list_foods_by_category_cli(capsys):
    """list_foods with a valid category shows filtered list."""
    list_foods("dairy")
    captured = capsys.readouterr()
    assert "dairy" in captured.out.lower() or "Dairy" in captured.out
    assert "Milk" in captured.out


def test_show_categories(capsys):
    """show_categories prints all food categories."""
    show_categories()
    captured = capsys.readouterr()
    assert "Food Categories" in captured.out
    assert "Dairy" in captured.out or "dairy" in captured.out


def test_database_has_minimum_size():
    """Database should have at least 30 entries for usefulness."""
    assert len(FOOD_DATABASE) >= 30, f"Only {len(FOOD_DATABASE)} foods — needs more"


def test_all_storage_times_reasonable():
    """Storage times should be positive or zero, not negative."""
    for food in FOOD_DATABASE:
        for zone in ["pantry", "fridge", "freezer"]:
            assert food[zone]["days"] >= 0, (
                f"Food '{food['name']}' has negative {zone} days"
            )


def test_opened_fridge_if_exists_positive():
    """opened_fridge days should be positive if present."""
    for food in FOOD_DATABASE:
        if "opened_fridge" in food:
            assert food["opened_fridge"]["days"] >= 0


if __name__ == "__main__":
    import pytest

    sys.exit(pytest.main([__file__, "-v"]))
