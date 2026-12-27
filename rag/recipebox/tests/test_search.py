"""Tests for RecipeBox search functionality."""

from __future__ import annotations

from recipebox.indexer import RecipeIndex
from recipebox.models import Recipe, RecipeCollection
from recipebox.search import RecipeSearch


def _make_collection():
    return RecipeCollection(
        recipes=[
            Recipe(
                title="Pasta Carbonara",
                ingredients=["spaghetti", "eggs", "parmesan", "bacon", "pepper"],
                instructions="Cook pasta, mix eggs and cheese, combine with bacon.",
                cuisine="Italian",
                meal_type="dinner",
            ),
            Recipe(
                title="Chicken Curry",
                ingredients=["chicken", "coconut milk", "curry paste", "rice"],
                instructions="Cook curry paste, add coconut milk and chicken, serve with rice.",
                cuisine="Thai",
                meal_type="dinner",
            ),
            Recipe(
                title="Oatmeal",
                ingredients=["oats", "milk", "honey", "banana"],
                instructions="Cook oats with milk, top with banana and honey.",
                cuisine="American",
                meal_type="breakfast",
            ),
        ]
    )


def test_search_by_ingredient_keyword():
    col = _make_collection()
    index = RecipeIndex()
    results = index.keyword_search("chicken", col)
    assert len(results) >= 1
    titles = [r.recipe.title for r in results]
    assert "Chicken Curry" in titles


def test_search_by_cuisine():
    col = _make_collection()
    index = RecipeIndex()
    results = index.keyword_search("Italian", col)
    assert len(results) >= 1
    assert all("Italian" in r.recipe.cuisine for r in results)


def test_search_empty_collection():
    col = RecipeCollection()
    index = RecipeIndex()
    results = index.keyword_search("anything", col)
    assert results == []


def test_hybrid_search():
    col = _make_collection()
    index = RecipeIndex()
    results = index.hybrid_search("breakfast", col)
    assert len(results) >= 1
    assert results[0].recipe.meal_type == "breakfast"


def test_search_stats():
    col = _make_collection()
    index = RecipeIndex()
    index.index_recipes(col)
    searcher = RecipeSearch(index, col)
    stats = searcher.stats()
    assert stats["total"] == 3
    assert stats["cuisines"] == 3  # Italian, Thai, American


def test_list_cuisines():
    col = _make_collection()
    index = RecipeIndex()
    searcher = RecipeSearch(index, col)
    cuisines = searcher.list_cuisines()
    assert "Italian" in cuisines
    assert "Thai" in cuisines


def test_suggest_meal():
    col = _make_collection()
    index = RecipeIndex()
    searcher = RecipeSearch(index, col)
    suggestion = searcher.suggest_meal("chicken")
    assert "Chicken" in suggestion or "chicken" in suggestion.lower()


def test_search_result_ordering():
    col = _make_collection()
    index = RecipeIndex()
    results = index.keyword_search("dinner", col)
    assert len(results) > 0
    # scores should be descending
    scores = [r.score for r in results]
    assert all(scores[i] >= scores[i + 1] for i in range(len(scores) - 1))
