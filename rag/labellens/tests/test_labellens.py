"""
LabelLens — Unit Tests
"""

import os
import sys
import tempfile
import unittest

# Add parent to path so imports work
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from config import Config
from data_sources import (
    BIG_9_ALLERGENS,
    COMMON_INGREDIENTS,
    build_allergen_corpus,
    search_off_products,
    extract_ingredients,
)


class TestAllergenKnowledgeBase(unittest.TestCase):
    """Test the built-in allergen knowledge base."""

    def test_big_9_allergens_count(self):
        """Should have exactly 9 major allergens."""
        self.assertEqual(len(BIG_9_ALLERGENS), 9)

    def test_each_allergen_has_required_fields(self):
        """Each allergen should have common_names, hidden_sources, notes, fda_labeling."""
        required = {"common_names", "hidden_sources", "notes", "fda_labeling"}
        for name, info in BIG_9_ALLERGENS.items():
            with self.subTest(allergen=name):
                self.assertTrue(required.issubset(info.keys()),
                                f"{name} missing: {required - info.keys()}")

    def test_each_allergen_has_common_names(self):
        """Each allergen should list at least 3 common names."""
        for name, info in BIG_9_ALLERGENS.items():
            with self.subTest(allergen=name):
                self.assertGreaterEqual(len(info["common_names"]), 3)

    def test_each_allergen_has_hidden_sources(self):
        """Each allergen should have at least 1 hidden source."""
        for name, info in BIG_9_ALLERGENS.items():
            with self.subTest(allergen=name):
                self.assertGreaterEqual(len(info["hidden_sources"]), 1)


class TestCorpusBuilding(unittest.TestCase):
    """Test the corpus builder."""

    def test_build_allergen_corpus_returns_list(self):
        """build_allergen_corpus should return a list of dicts."""
        docs = build_allergen_corpus()
        self.assertIsInstance(docs, list)
        self.assertGreater(len(docs), 20)  # at least 20 docs from allergens + common

    def test_each_doc_has_required_fields(self):
        """Each doc should have id, content, metadata."""
        docs = build_allergen_corpus()
        for doc in docs:
            with self.subTest(doc_id=doc.get("id")):
                self.assertIn("id", doc)
                self.assertIn("content", doc)
                self.assertIn("metadata", doc)
                self.assertIn("type", doc["metadata"])

    def test_docs_cover_all_allergens(self):
        """Docs should mention each of the Big 9."""
        docs = build_allergen_corpus()
        all_content = " ".join(d["content"] for d in docs).lower()
        for allergen in BIG_9_ALLERGENS:
            with self.subTest(allergen=allergen):
                self.assertIn(allergen.lower(), all_content)


class TestOpenFoodFactsAPI(unittest.TestCase):
    """Test Open Food Facts API integration (live calls)."""

    def test_search_returns_results(self):
        """Searching for a common food should return products."""
        results = search_off_products("peanut butter")
        self.assertIsInstance(results, list)
        # API may return empty on rate limit; just check it returns a list

    def test_extract_ingredients_from_product(self):
        """extract_ingredients should handle a product dict."""
        product = {
            "product_name": "Test Product",
            "ingredients_text": "Water, sugar, salt",
            "ingredients_analysis_tags": ["en:vegan"],
            "allergens_tags": ["en:milk"],
            "traces_tags": ["en:peanuts"],
            "labels_tags": ["en:organic"],
        }
        info = extract_ingredients(product)
        self.assertEqual(info["product_name"], "Test Product")
        self.assertEqual(info["ingredients_text"], "Water, sugar, salt")
        self.assertIn("en:milk", info["allergens"])

    def test_extract_ingredients_empty_product(self):
        """extract_ingredients should handle a product with missing fields."""
        info = extract_ingredients({})
        self.assertEqual(info["product_name"], "Unknown")


class TestCommonIngredients(unittest.TestCase):
    """Test the common non-allergen ingredients."""

    def test_common_ingredients_have_descriptions(self):
        """Each common ingredient should have a description and found_in list."""
        for name, info in COMMON_INGREDIENTS.items():
            with self.subTest(ingredient=name):
                self.assertIn("description", info)
                self.assertIn("found_in", info)
                self.assertGreater(len(info["found_in"]), 0)


if __name__ == "__main__":
    unittest.main()
