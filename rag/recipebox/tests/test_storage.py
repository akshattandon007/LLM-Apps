"""Tests for RecipeBox storage and models."""

from __future__ import annotations

import tempfile

from recipebox.models import Recipe, RecipeCollection
from recipebox.storage import load_recipes, save_recipes


def test_recipe_creation():
    r = Recipe(
        title="Test Recipe",
        ingredients=["1 cup flour", "2 eggs"],
        instructions="Mix and cook",
        cuisine="Italian",
        meal_type="dinner",
        prep_time_minutes=10,
        cook_time_minutes=20,
        servings=4,
        tags=["test"],
    )
    assert r.title == "Test Recipe"
    assert r.total_time_minutes == 30
    assert "flour" in r.ingredient_lines[0]


def test_recipe_to_search_text():
    r = Recipe(
        title="Pasta",
        ingredients=["Pasta", "Tomato sauce"],
        instructions="Boil and serve",
        cuisine="Italian",
        meal_type="dinner",
        tags=["quick"],
    )
    text = r.to_search_text()
    assert "Pasta" in text
    assert "Italian" in text
    assert "dinner" in text
    assert "quick" in text


def test_recipe_collection():
    col = RecipeCollection()
    assert len(col) == 0

    r = Recipe(title="Test")
    col.add(r)
    assert len(col) == 1

    assert col.get("test") is not None
    assert col.get("nonexistent") is None

    assert col.remove("test") is True
    assert len(col) == 0
    assert col.remove("test") is False  # already gone


def test_save_and_load():
    r = Recipe(
        title="Save Test",
        ingredients=["a", "b"],
        instructions="do stuff",
        cuisine="Mexican",
    )
    col = RecipeCollection(recipes=[r], name="test")

    with tempfile.TemporaryDirectory() as tmpdir:
        save_recipes(col, tmpdir)
        loaded = load_recipes(tmpdir)
        assert len(loaded) == 1
        assert loaded.recipes[0].title == "Save Test"
        assert loaded.recipes[0].cuisine == "Mexican"


def test_load_empty():
    with tempfile.TemporaryDirectory() as tmpdir:
        col = load_recipes(tmpdir)
        assert len(col) == 0


def test_keyword_search():
    from recipebox.indexer import RecipeIndex

    col = RecipeCollection(
        recipes=[
            Recipe(
                title="Chicken Pasta",
                ingredients=["chicken", "pasta"],
                cuisine="Italian",
                meal_type="dinner",
            ),
            Recipe(
                title="Fruit Smoothie",
                ingredients=["banana", "strawberry"],
                cuisine="American",
                meal_type="breakfast",
            ),
        ]
    )
    index = RecipeIndex()
    index.index_recipes(col)
    results = index.keyword_search("chicken", col)
    assert len(results) == 1
    assert results[0].recipe.title == "Chicken Pasta"


def test_ingredient_match():
    from recipebox.indexer import RecipeIndex

    col = RecipeCollection(
        recipes=[
            Recipe(
                title="Garlic Bread",
                ingredients=["bread", "garlic", "butter"],
                cuisine="Italian",
            ),
            Recipe(
                title="Chocolate Cake",
                ingredients=["flour", "cocoa", "sugar"],
                cuisine="French",
            ),
        ]
    )
    index = RecipeIndex()
    results = index.keyword_search("garlic", col)
    assert len(results) == 1
    assert "garlic" in results[0].recipe.ingredients
