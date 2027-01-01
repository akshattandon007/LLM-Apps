"""Tests for price string parsing."""

import unittest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from priceper.parser import parse_price_string, PriceEntry


class TestParsePriceString(unittest.TestCase):

    def test_basic_price_for_quantity(self):
        """$4.99 for 12 oz"""
        e = parse_price_string("$4.99 for 12 oz")
        self.assertAlmostEqual(e.price, 4.99)
        self.assertAlmostEqual(e.quantity, 12)
        self.assertEqual(e.unit, "oz")
        self.assertEqual(e.currency, "$")

    def test_quantity_for_price(self):
        """3 for $12"""
        e = parse_price_string("3 for $12")
        self.assertAlmostEqual(e.price, 12.0)
        self.assertAlmostEqual(e.quantity, 3)
        self.assertEqual(e.unit, "item")

    def test_quantity_at_price(self):
        """500g at $3.80"""
        e = parse_price_string("500g at $3.80")
        self.assertAlmostEqual(e.price, 3.80)
        self.assertAlmostEqual(e.quantity, 500)
        self.assertEqual(e.unit, "g")

    def test_price_per_unit(self):
        """$2.50/100g"""
        e = parse_price_string("$2.50/100g")
        self.assertAlmostEqual(e.price, 2.50)
        self.assertAlmostEqual(e.quantity, 100)
        self.assertEqual(e.unit, "g")

    def test_each_keyword(self):
        """$1.99 each"""
        e = parse_price_string("$1.99 each")
        self.assertAlmostEqual(e.price, 1.99)
        self.assertAlmostEqual(e.quantity, 1)
        self.assertEqual(e.unit, "item")

    def test_bare_price(self):
        """$1.99"""
        e = parse_price_string("$1.99")
        self.assertAlmostEqual(e.price, 1.99)
        self.assertAlmostEqual(e.quantity, 1)
        self.assertEqual(e.unit, "item")

    def test_pound_sterling(self):
        """£3.50 for 1L"""
        e = parse_price_string("£3.50 for 1L")
        self.assertAlmostEqual(e.price, 3.50)
        self.assertAlmostEqual(e.quantity, 1)
        self.assertEqual(e.unit, "l")
        self.assertEqual(e.currency, "£")

    def test_dash_format(self):
        """$5.99 - 2 lb bag"""
        e = parse_price_string("$5.99 - 2 lb bag")
        self.assertAlmostEqual(e.price, 5.99)
        self.assertAlmostEqual(e.quantity, 2)
        self.assertEqual(e.unit, "lb")

    def test_dozen(self):
        """$8 for 1 dozen"""
        e = parse_price_string("$8 for 1 dozen")
        self.assertAlmostEqual(e.price, 8.0)
        self.assertAlmostEqual(e.quantity, 1)
        self.assertEqual(e.unit, "dozen")

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            parse_price_string("")

    def test_gibberish_raises(self):
        with self.assertRaises(ValueError):
            parse_price_string("this is not a price at all")


if __name__ == "__main__":
    unittest.main()
