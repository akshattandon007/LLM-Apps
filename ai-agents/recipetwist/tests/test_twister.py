"""Tests for recipetwist core logic."""

from __future__ import annotations

import json
import os
import sys
from unittest.mock import patch

# Add parent to path so we can import twister
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from twister import (
    Ingredient,
    LLMClient,
    MealDBAPI,
    Recipe,
    RemixedRecipe,
    Twister,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def sample_recipe():
    return Recipe(
        name="Tacos",
        area="Mexican",
        category="Main",
        instructions="Cook the meat. Warm the tortillas. Add toppings. Serve.",
        ingredients=[
            Ingredient(name="beef", measure="500g"),
            Ingredient(name="tortillas", measure="6"),
            Ingredient(name="onion", measure="1"),
            Ingredient(name="cilantro", measure="bunch"),
            Ingredient(name="lime", measure="2"),
        ],
        thumbnail="https://example.com/tacos.jpg",
        source_meal_id="52771",
    )


@pytest.fixture
def sample_meal_dict():
    """A minimal TheMealDB meal dict for testing parsing."""
    meal = {
        "idMeal": "52771",
        "strMeal": "Tacos",
        "strArea": "Mexican",
        "strCategory": "Main",
        "strInstructions": "Cook the meat. Warm tortillas. Serve.",
        "strMealThumb": "https://example.jpg",
    }
    for i in range(1, 21):
        meal[f"strIngredient{i}"] = ""
        meal[f"strMeasure{i}"] = ""
    meal["strIngredient1"] = "beef"
    meal["strMeasure1"] = "500g"
    meal["strIngredient2"] = "tortillas"
    meal["strMeasure2"] = "6"
    meal["strIngredient3"] = "onion"
    meal["strMeasure3"] = "1"
    return meal


# ---------------------------------------------------------------------------
# Tests: Data models
# ---------------------------------------------------------------------------


class TestIngredient:
    def test_str(self):
        i = Ingredient(name="chicken", measure="2 lbs")
        assert str(i) == "2 lbs chicken"

    def test_str_empty_measure(self):
        i = Ingredient(name="salt", measure="")
        assert str(i) == "salt"


class TestRecipe:
    def test_summary(self, sample_recipe):
        s = sample_recipe.summary()
        assert "Tacos" in s
        assert "Mexican" in s
        assert "beef" in s


class TestRemixedRecipe:
    def test_to_dict(self):
        r = RemixedRecipe(
            original_name="Tacos",
            original_area="Mexican",
            target_cuisine="Japanese",
            new_name="Tokyo Tacos",
            new_instructions="Make it Japanese style.",
            new_ingredients=[Ingredient(name="fish", measure="300g")],
            changes_summary="Swapped beef for fish.",
            difficulty="easy",
        )
        d = r.to_dict()
        assert d["original_name"] == "Tacos"
        assert d["target_cuisine"] == "Japanese"
        assert d["new_name"] == "Tokyo Tacos"
        assert d["new_ingredients"][0]["name"] == "fish"


# ---------------------------------------------------------------------------
# Tests: MealDBAPI
# ---------------------------------------------------------------------------


class TestMealDBAPI:
    def test_parse_meal(self, sample_meal_dict):
        recipe = MealDBAPI._parse_meal(sample_meal_dict)
        assert recipe.name == "Tacos"
        assert recipe.area == "Mexican"
        assert len(recipe.ingredients) == 3
        assert recipe.ingredients[0].name == "beef"

    def test_search_by_name_found(self):
        """This calls the real MealDB API — should work if network is up."""
        recipe = MealDBAPI.search_by_name("tacos")
        if recipe:
            assert recipe.name is not None
            assert len(recipe.ingredients) > 0
        else:
            pytest.skip("MealDB API returned no results (network issue?)")

    def test_search_by_name_not_found(self):
        recipe = MealDBAPI.search_by_name("zzz_nonexistent_dish_12345")
        assert recipe is None

    def test_list_cuisines(self):
        cuisines = MealDBAPI.list_cuisines()
        assert len(cuisines) > 5
        assert "Mexican" in cuisines
        assert "Italian" in cuisines


# ---------------------------------------------------------------------------
# Tests: LLMClient
# ---------------------------------------------------------------------------


class TestLLMClient:
    def test_extract_json_plain(self):
        text = '{"name": "test"}'
        assert LLMClient._extract_json(text) == '{"name": "test"}'

    def test_extract_json_with_fences(self):
        text = '```json\n{"name": "test"}\n```'
        assert LLMClient._extract_json(text) == '{"name": "test"}'

    def test_extract_json_with_preamble(self):
        text = 'Here is the JSON:\n{"name": "test"}\nHope that helps.'
        assert LLMClient._extract_json(text) == '{"name": "test"}'

    def test_extract_json_no_braces(self):
        text = "just some text"
        assert LLMClient._extract_json(text) == "just some text"

    def test_fallback_remix(self, sample_recipe):
        client = LLMClient(api_key="")
        result = client._fallback_remix(sample_recipe, "Japanese")
        assert result.original_name == "Tacos"
        assert result.target_cuisine == "Japanese"
        assert result.new_name == "Japanese Tacos"
        assert any("soy sauce" in i.name for i in result.new_ingredients)
        assert result.difficulty == "easy"

    def test_available_false_when_no_key(self):
        client = LLMClient(api_key="")
        assert client.available is False

    def test_available_true_with_key(self):
        client = LLMClient(api_key="sk-test")
        assert client.available is True


# ---------------------------------------------------------------------------
# Tests: Twister orchestrator
# ---------------------------------------------------------------------------


class TestTwister:
    def test_get_cuisines(self):
        t = Twister()
        cuisines = t.get_cuisines()
        assert len(cuisines) > 10
        assert "Italian" in cuisines

    @patch("twister.MealDBAPI.search_by_name")
    @patch("twister.LLMClient.remix")
    def test_remix_by_name(self, mock_remix, mock_search, sample_recipe):
        mock_search.return_value = sample_recipe
        mock_remix.return_value = RemixedRecipe(
            original_name="Tacos",
            original_area="Mexican",
            target_cuisine="Japanese",
            new_name="Tokyo Tacos",
            new_instructions="Japanese style.",
            new_ingredients=[Ingredient(name="fish", measure="300g")],
            changes_summary="Test",
            difficulty="easy",
        )
        t = Twister()
        result = t.remix_by_name("Tacos", "Japanese")
        assert result is not None
        assert result.new_name == "Tokyo Tacos"
        mock_search.assert_called_once_with("Tacos")
        mock_remix.assert_called_once()

    @patch("twister.MealDBAPI.search_by_name")
    def test_remix_by_name_not_found(self, mock_search):
        mock_search.return_value = None
        t = Twister()
        result = t.remix_by_name("zzz_nonexistent", "Italian")
        assert result is None


# ---------------------------------------------------------------------------
# Tests: Flask app (optional, requires app context)
# ---------------------------------------------------------------------------


class TestFlaskRoutes:
    def test_health(self):
        from app import app as flask_app

        client = flask_app.test_client()
        resp = client.get("/health")
        assert resp.status_code == 200
        data = json.loads(resp.data)
        assert data["status"] == "ok"

    def test_index(self):
        from app import app as flask_app

        client = flask_app.test_client()
        resp = client.get("/")
        assert resp.status_code == 200
        assert b"recipetwist" in resp.data.lower() or b"Recipe" in resp.data

    def test_api_cuisines(self):
        from app import app as flask_app

        client = flask_app.test_client()
        resp = client.get("/api/cuisines")
        assert resp.status_code == 200
        data = json.loads(resp.data)
        assert "cuisines" in data
        assert len(data["cuisines"]) > 10

    def test_api_search_no_query(self):
        from app import app as flask_app

        client = flask_app.test_client()
        resp = client.get("/api/search")
        assert resp.status_code == 400

    def test_api_search_short_query(self):
        from app import app as flask_app

        client = flask_app.test_client()
        resp = client.get("/api/search?q=a")
        assert resp.status_code == 400

    def test_api_search_valid(self):
        from app import app as flask_app

        client = flask_app.test_client()
        resp = client.get("/api/search?q=chicken")
        assert resp.status_code == 200
        data = json.loads(resp.data)
        assert "results" in data
        assert data["count"] >= 0  # may be 0 if API is down

    def test_api_remix_no_data(self):
        from app import app as flask_app

        client = flask_app.test_client()
        resp = client.post("/api/remix", json={})
        assert resp.status_code == 400

    def test_api_remix_missing_dish(self):
        from app import app as flask_app

        client = flask_app.test_client()
        resp = client.post("/api/remix", json={"cuisine": "Italian"})
        assert resp.status_code == 400

    def test_api_remix_not_found(self):
        from app import app as flask_app

        client = flask_app.test_client()
        resp = client.post(
            "/api/remix", json={"dish": "zzz_nonexistent_123", "cuisine": "Italian"}
        )
        assert resp.status_code == 404

    def test_api_remix_random_no_cuisine(self):
        from app import app as flask_app

        client = flask_app.test_client()
        resp = client.post("/api/remix-random", json={})
        assert resp.status_code == 400
