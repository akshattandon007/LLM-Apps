"""Tests for BarcodeLookup."""

import json
import os
import sys
import tempfile
from unittest.mock import MagicMock, patch

# Add parent to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from barcodelookup import (
    CACHE_DIR,
    Product,
    cache_clear,
    cache_get,
    cache_set,
    format_compare,
    lookup_barcode,
    lookup_product,
)

# ── Fixtures ──────────────────────────────────────────────────────────────

SAMPLE_PRODUCT_DATA = {
    "status": 1,
    "code": "5901234123457",
    "product": {
        "product_name": "Test Product",
        "brands": "TestBrand",
        "categories": "Snacks, Chips",
        "quantity": "200g",
        "ingredients_text": "Potatoes, sunflower oil, salt",
        "labels": "Organic, Gluten-free",
        "nutriscore_grade": "c",
        "nova_group": "3",
        "ecoscore_grade": "b",
        "image_url": "https://example.com/img.jpg",
        "nutriments": {
            "energy-kcal_100g": 500,
            "fat_100g": 25.0,
            "saturated-fat_100g": 3.0,
            "carbohydrates_100g": 60.0,
            "sugars_100g": 2.0,
            "fiber_100g": 4.0,
            "proteins_100g": 7.0,
            "salt_100g": 1.2,
        },
    },
}

SAMPLE_PRODUCT_B_DATA = {
    "status": 1,
    "code": "4001234567890",
    "product": {
        "product_name": "Test Product B",
        "brands": "OtherBrand",
        "categories": "Snacks",
        "quantity": "150g",
        "ingredients_text": "Corn, oil, salt, flavorings",
        "labels": "",
        "nutriscore_grade": "d",
        "nova_group": "4",
        "ecoscore_grade": "",
        "image_url": "",
        "nutriments": {
            "energy-kcal_100g": 550,
            "fat_100g": 30.0,
            "saturated-fat_100g": 5.0,
            "carbohydrates_100g": 55.0,
            "sugars_100g": 3.0,
            "fiber_100g": 2.0,
            "proteins_100g": 5.0,
            "salt_100g": 1.8,
        },
    },
}


# ── Product Tests ─────────────────────────────────────────────────────────


class TestProduct:
    def test_basic_creation(self):
        prod = Product("5901234123457", SAMPLE_PRODUCT_DATA)
        assert prod.barcode == "5901234123457"
        assert prod.product_name == "Test Product"
        assert prod.brands == "TestBrand"
        assert prod.quantity == "200g"

    def test_nutriscore_display(self):
        prod = Product("1", SAMPLE_PRODUCT_DATA)
        assert "C" in prod.nutriscore_display
        assert "🟠" in prod.nutriscore_display

        # Empty grade
        prod2 = Product("2", {"status": 1, "code": "2", "product": {}})
        assert prod2.nutriscore_display == "Not available"

    def test_has_ingredients(self):
        prod = Product("1", SAMPLE_PRODUCT_DATA)
        assert prod.has_ingredients is True

        prod2 = Product("2", {"status": 1, "code": "2", "product": {}})
        assert prod2.has_ingredients is False

    def test_to_dict(self):
        prod = Product("5901234123457", SAMPLE_PRODUCT_DATA)
        d = prod.to_dict()
        assert d["barcode"] == "5901234123457"
        assert d["product_name"] == "Test Product"
        assert d["nutriments"]["energy-kcal_100g"] == 500

    def test_format_basic(self):
        prod = Product("5901234123457", SAMPLE_PRODUCT_DATA)
        output = prod.format_basic()
        assert "Test Product" in output
        assert "5901234123457" in output
        assert "TestBrand" in output
        assert "Nutri-Score" in output
        assert "NOVA" in output
        assert "Ingredients" in output
        assert "Nutrition" in output

    def test_empty_product(self):
        prod = Product("999", {"status": 1, "code": "999", "product": {}})
        output = prod.format_basic()
        assert "Unknown Product" in output
        assert "999" in output


# ── Cache Tests ───────────────────────────────────────────────────────────


class TestCache:
    def setup_method(self):
        # Use a temp dir for cache
        self._orig_cache_dir = CACHE_DIR
        self._tmpdir = tempfile.mkdtemp()
        import barcodelookup as bl

        bl.CACHE_DIR = self._tmpdir

    def teardown_method(self):
        import barcodelookup as bl

        bl.CACHE_DIR = self._orig_cache_dir
        import shutil

        shutil.rmtree(self._tmpdir, ignore_errors=True)

    def test_cache_set_get(self):
        data = {"foo": "bar"}
        cache_set("test123", data)
        result = cache_get("test123")
        assert result == data

    def test_cache_miss(self):
        result = cache_get("nonexistent")
        assert result is None

    def test_cache_clear(self):
        cache_set("abc", {"x": 1})
        cache_set("def", {"y": 2})
        count = cache_clear()
        assert count == 2
        assert cache_get("abc") is None
        assert cache_get("def") is None

    def test_cache_expiry(self):
        import barcodelookup as bl

        old_ttl = bl.CACHE_TTL
        bl.CACHE_TTL = -1  # Expire immediately
        cache_set("exp", {"val": 1})
        result = cache_get("exp")
        assert result is None
        bl.CACHE_TTL = old_ttl


# ── API Layer Tests (mocked) ──────────────────────────────────────────────


class TestLookup:
    @patch("barcodelookup.urllib.request.urlopen")
    def test_lookup_barcode_success(self, mock_urlopen):
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps(SAMPLE_PRODUCT_DATA).encode("utf-8")
        mock_urlopen.return_value.__enter__.return_value = mock_resp

        result = lookup_barcode("5901234123457", use_cache=False)
        assert result is not None
        assert result["status"] == 1
        assert result["product"]["product_name"] == "Test Product"

    @patch("barcodelookup.urllib.request.urlopen")
    def test_lookup_barcode_not_found(self, mock_urlopen):
        from urllib.error import HTTPError

        mock_urlopen.side_effect = HTTPError(
            "https://example.com",
            404,
            "Not Found",
            {},
            None,
        )
        result = lookup_barcode("9999999999999", use_cache=False)
        assert result is None

    @patch("barcodelookup.lookup_barcode")
    def test_lookup_product(self, mock_lookup):
        mock_lookup.return_value = SAMPLE_PRODUCT_DATA
        prod = lookup_product("5901234123457", use_cache=False)
        assert prod is not None
        assert isinstance(prod, Product)
        assert prod.product_name == "Test Product"

    @patch("barcodelookup.lookup_barcode")
    def test_lookup_product_missing(self, mock_lookup):
        mock_lookup.return_value = None
        prod = lookup_product("999", use_cache=False)
        assert prod is None


# ── Compare Tests ─────────────────────────────────────────────────────────


class TestCompare:
    def test_format_compare(self):
        prod_a = Product("5901234123457", SAMPLE_PRODUCT_DATA)
        prod_b = Product("4001234567890", SAMPLE_PRODUCT_B_DATA)
        output = format_compare(prod_a, prod_b)
        assert "Test Product" in output
        assert "Test Product B" in output
        assert "Nutri-Score" in output
        assert "Nutrition per 100g" in output
        assert "500" in output  # kcal for A
        assert "550" in output  # kcal for B
