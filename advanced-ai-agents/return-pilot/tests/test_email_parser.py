"""Tests for the Email Parser Agent."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from datetime import date

from agents.email_parser import (
    extract_purchase,
    parse_date,
    parse_order_number,
    parse_price,
)


def test_parse_price():
    assert parse_price("Total: $45.99") == 45.99
    assert parse_price("Amount: $129.00") == 129.00
    assert parse_price("No price here") is None
    assert parse_price("paid $19.99 via card") == 19.99


def test_parse_order_number():
    assert parse_order_number("Order #ABC-12345") == "ABC-12345"
    assert parse_order_number("order no: 98765XYZ") == "98765XYZ"
    assert parse_order_number("Confirmation #12345678") == "12345678"
    assert parse_order_number("no reference") is None


def test_parse_date():
    text = "Order date: January 15, 2026"
    result = parse_date(text)
    assert result == date(2026, 1, 15), f"Got {result}"


def test_extract_purchase_basic():
    text = """
    Order #ABC-12345
    Total: $79.99
    Order date: March 10, 2026
    """
    purchase = extract_purchase(text, "amazon", "Wireless Headphones")
    assert purchase is not None
    assert purchase.retailer == "amazon"
    assert purchase.item_name == "Wireless Headphones"
    assert purchase.item_price == 79.99
    assert purchase.order_number == "ABC-12345"
    assert purchase.order_date == date(2026, 3, 10)


def test_extract_purchase_minimal():
    """Should still work with minimal info."""
    text = "Thanks for your order!"
    purchase = extract_purchase(text, "etsy", "Handmade Mug")
    assert purchase is not None
    assert purchase.retailer == "etsy"
    # Should generate defaults
    assert purchase.order_number != ""


def test_extract_purchase_price_only():
    text = "Receipt: you paid $245.00"
    purchase = extract_purchase(text, "bestbuy", "External SSD")
    assert purchase is not None
    assert purchase.item_price == 245.00


if __name__ == "__main__":
    test_parse_price()
    test_parse_order_number()
    test_parse_date()
    test_extract_purchase_basic()
    test_extract_purchase_minimal()
    test_extract_purchase_price_only()
    print("✅ All email_parser tests passed")
