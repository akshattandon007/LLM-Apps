"""Tests for the Label Generation Agent."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from datetime import date, timedelta

from agents.label_gen import LabelGen
from models import LabelType, Purchase, ReturnPolicy, ReturnStatus


def _make_purchase() -> Purchase:
    return Purchase(
        id="test-label-001",
        retailer="amazon",
        item_name="Bluetooth Speaker",
        item_price=39.99,
        order_date=date.today() - timedelta(days=10),
        delivery_date=date.today() - timedelta(days=10),
        order_number="AMZ-98765",
        status=ReturnStatus.WITHIN_WINDOW,
        deadline_date=date.today() + timedelta(days=20),
    )


def test_label_gen_return_url():
    gen = LabelGen()
    url = gen._retailer_return_url("amazon", "AMZ-98765")
    assert url is not None
    assert "amazon" in url


def test_generate_printable_instructions():
    gen = LabelGen()
    purchase = _make_purchase()
    policy = ReturnPolicy(
        retailer="amazon",
        return_window_days=30,
        free_returns=True,
        label_provided=LabelType.QR_CODE,
    )
    path = gen.generate_printable_instructions(purchase, policy)
    assert path is not None
    assert os.path.exists(path), f"File not found: {path}"
    with open(path, encoding="utf-8") as f:
        content = f.read()
    assert "Bluetooth Speaker" in content
    assert "AMZ-98765" in content
    os.remove(path)


def test_unknown_retailer_url():
    gen = LabelGen()
    url = gen._retailer_return_url("nonexistent", "XXX")
    assert url is None


if __name__ == "__main__":
    test_label_gen_return_url()
    test_generate_printable_instructions()
    test_unknown_retailer_url()
    print("✅ All label_gen tests passed")
