"""Tests for the vector store."""

import json
import tempfile

import pytest

from foodlabel.vector_store import FoodVectorStore


SAMPLE_FOODS = [
    {
        "fdcId": 454004,
        "description": "APPLE",
        "ingredients": "CRISP APPLE.",
        "foodNutrients": [
            {"nutrientName": "Energy", "value": 52.0, "unitName": "KCAL"}
        ],
    },
    {
        "fdcId": 123456,
        "description": "BANANA",
        "ingredients": "BANANA.",
        "foodNutrients": [
            {"nutrientName": "Energy", "value": 105.0, "unitName": "KCAL"}
        ],
    },
]


@pytest.fixture
def store():
    s = FoodVectorStore()
    s.add_items(SAMPLE_FOODS)
    return s


def test_add_items(store):
    assert store.size == 2


def test_search_returns_results(store):
    results = store.search("apple fruit", top_k=5)
    assert len(results) >= 1
    # Apple should have a decent score
    assert any(r.get("description") == "APPLE" for r in results)


def test_search_empty_store():
    store = FoodVectorStore()
    results = store.search("anything", top_k=5)
    assert results == []


def test_save_and_load(store):
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w") as f:
        path = f.name
        store.save(path)

    loaded = FoodVectorStore.load(path)
    assert loaded.size == 2
    assert loaded.model_name == "all-MiniLM-L6-v2"
