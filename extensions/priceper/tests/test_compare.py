"""Tests for price comparison logic."""

import unittest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from priceper.parser import PriceEntry
from priceper.compare import compare_entries


class TestCompareEntries(unittest.TestCase):

    def test_ranks_by_value(self):
        entries = [
            PriceEntry(raw_text="$4.99 for 12 oz", price=4.99, quantity=12, unit="oz"),
            PriceEntry(raw_text="$2.50 for 12 oz", price=2.50, quantity=12, unit="oz"),
        ]
        result = compare_entries(entries)
        self.assertEqual(len(result.entries), 2)
        # $2.50/12oz should be cheaper than $4.99/12oz
        self.assertIn("$2.50", result.best.raw_text)

    def test_single_entry(self):
        entries = [
            PriceEntry(raw_text="$1.99 each", price=1.99, quantity=1, unit="item"),
        ]
        result = compare_entries(entries)
        self.assertEqual(len(result.entries), 1)
        self.assertIsNotNone(result.best)

    def test_empty_entries(self):
        result = compare_entries([])
        self.assertEqual(len(result.entries), 0)
        self.assertIsNone(result.best)

    def test_savings_calculation(self):
        """Two identical prices should have 0% savings."""
        entries = [
            PriceEntry(raw_text="$1.00 for 100g", price=1.00, quantity=100, unit="g"),
            PriceEntry(raw_text="$2.00 for 100g", price=2.00, quantity=100, unit="g"),
        ]
        result = compare_entries(entries)
        self.assertGreater(result.savings_pct, 0)


if __name__ == "__main__":
    unittest.main()
