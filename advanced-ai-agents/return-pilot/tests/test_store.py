"""Tests for the persistence store."""

import sys
import os
import tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from datetime import date
from models import Purchase, ReturnPolicy, ReturnStatus, LabelType
from store import save_purchases, load_purchases, save_policies, load_policies


def test_roundtrip_purchases():
    purchase = Purchase(
        id="rt-test",
        retailer="walmart",
        item_name="Test Item",
        item_price=99.99,
        order_date=date(2026, 3, 15),
        delivery_date=date(2026, 3, 18),
        order_number="WMT-001",
        status=ReturnStatus.WITHIN_WINDOW,
        deadline_date=date(2026, 4, 15),
    )
    purchases = {"rt-test": purchase}
    save_purchases(purchases)
    loaded = load_purchases()
    assert "rt-test" in loaded
    p = loaded["rt-test"]
    assert p.retailer == "walmart"
    assert p.item_name == "Test Item"
    assert abs(p.item_price - 99.99) < 0.01
    assert p.status == ReturnStatus.WITHIN_WINDOW
    assert p.deadline_date == date(2026, 4, 15)
    # Cleanup
    os.remove(os.path.expanduser("~/.return-pilot/purchases.json"))


def test_roundtrip_policies():
    policy = ReturnPolicy(
        retailer="amazon",
        return_window_days=30,
        free_returns=True,
        label_provided=LabelType.QR_CODE,
        notes="Standard policy",
        refund_processing_days="3-5 business days",
        restocking_fee=False,
    )
    policies = {"amazon": policy}
    save_policies(policies)
    loaded = load_policies()
    assert "amazon" in loaded
    p = loaded["amazon"]
    assert p.return_window_days == 30
    assert p.label_provided == LabelType.QR_CODE
    # Cleanup
    os.remove(os.path.expanduser("~/.return-pilot/policies.json"))


def test_load_empty():
    # Should not crash on empty file
    files = [
        os.path.expanduser("~/.return-pilot/purchases.json"),
        os.path.expanduser("~/.return-pilot/policies.json"),
    ]
    for f in files:
        if os.path.exists(f):
            os.remove(f)
    assert load_purchases() == {}
    assert load_policies() == {}


if __name__ == "__main__":
    test_roundtrip_purchases()
    test_roundtrip_policies()
    test_load_empty()
    print("✅ All store tests passed")
