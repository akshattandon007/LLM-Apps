"""Tests for unit normalisation."""

import unittest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from priceper.parser import PriceEntry
from priceper.units import normalize, get_unit_category, convert_to_grams, convert_to_ml


class TestGetUnitCategory(unittest.TestCase):

    def test_mass_units(self):
        for u in ("g", "kg", "oz", "lb"):
            self.assertEqual(get_unit_category(u), "mass")

    def test_volume_units(self):
        for u in ("ml", "l", "floz", "cup", "pt", "qt", "gal"):
            self.assertEqual(get_unit_category(u), "volume")

    def test_count_units(self):
        self.assertEqual(get_unit_category("item"), "count")
        self.assertEqual(get_unit_category("dozen"), "count")


class TestConvert(unittest.TestCase):

    def test_grams(self):
        self.assertAlmostEqual(convert_to_grams(1, "kg"), 1000.0)
        self.assertAlmostEqual(convert_to_grams(1, "oz"), 28.3495)
        self.assertAlmostEqual(convert_to_grams(1, "lb"), 453.592)

    def test_ml(self):
        self.assertAlmostEqual(convert_to_ml(1, "l"), 1000.0)
        self.assertAlmostEqual(convert_to_ml(1, "cup"), 236.588)


class TestNormalize(unittest.TestCase):

    def test_price_per_100g(self):
        """$4.99 for 12 oz → price per 100g"""
        e = PriceEntry(raw_text="$4.99 for 12 oz", price=4.99, quantity=12, unit="oz")
        n = normalize(e)
        self.assertEqual(n.category, "mass")
        self.assertEqual(n.reference_unit, "100g")
        # 12 oz = 12 * 28.3495 = 340.194 g
        # price per g = 4.99 / 340.194 = 0.01466...
        # price per 100g = 1.466... → round to 1.47
        self.assertAlmostEqual(n.price_per_reference, 1.47, places=1)

    def test_price_per_100ml(self):
        """£3.50 for 1L → price per 100ml"""
        e = PriceEntry(raw_text="£3.50 for 1L", price=3.50, quantity=1, unit="l",
                       currency="£")
        n = normalize(e)
        self.assertEqual(n.category, "volume")
        self.assertEqual(n.reference_unit, "100ml")
        self.assertAlmostEqual(n.price_per_reference, 0.35, places=2)

    def test_price_per_item(self):
        """$12 for 3 → price per item"""
        e = PriceEntry(raw_text="3 for $12", price=12.0, quantity=3, unit="item")
        n = normalize(e)
        self.assertEqual(n.category, "count")
        self.assertEqual(n.reference_unit, "item")
        self.assertAlmostEqual(n.price_per_reference, 4.0)

    def test_dozen_normalizes_to_item(self):
        """$8 for 1 dozen → $0.67 per item"""
        e = PriceEntry(raw_text="$8 for 1 dozen", price=8.0, quantity=1, unit="dozen")
        n = normalize(e)
        self.assertEqual(n.category, "count")
        self.assertAlmostEqual(n.price_per_reference, 0.67, places=1)


if __name__ == "__main__":
    unittest.main()
