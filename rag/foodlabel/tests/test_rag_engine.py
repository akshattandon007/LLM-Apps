"""Tests for the RAG engine."""

from unittest.mock import patch, MagicMock

import pytest

from foodlabel.rag_engine import FoodRAGEngine


@pytest.fixture
def engine():
    e = FoodRAGEngine(api_key="DEMO_KEY")
    e._initialized = True
    # Inject some mock data
    e.store.add_items([
        {
            "fdcId": 454004,
            "description": "APPLE",
            "ingredients": "CRISP APPLE.",
            "foodNutrients": [
                {"nutrientName": "Energy", "value": 52.0, "unitName": "KCAL"}
            ],
        }
    ])
    return e


def test_build_context(engine):
    context = engine._build_context("apple nutrition", top_k=5)
    assert "APPLE" in context
    assert "52.0" in context or "Energy" in context


@patch("foodlabel.rag_engine.FoodRAGEngine._call_llm")
def test_ask_returns_answer(mock_llm, engine):
    mock_llm.return_value = "Apples are a good source of fiber and vitamin C."
    result = engine.ask("Are apples healthy?")
    assert "answer" in result
    assert "sources" in result
    assert len(result["sources"]) > 0
    assert "Apples" in result["answer"]


def test_ask_without_initialization():
    engine = FoodRAGEngine(api_key="DEMO_KEY")
    # Should auto-initialize
    with patch.object(engine, "initialize") as mock_init:
        with patch.object(engine, "_build_context", return_value="test context"):
            with patch.object(engine, "_call_llm", return_value="test answer"):
                engine.ask("test")
                mock_init.assert_called_once()
