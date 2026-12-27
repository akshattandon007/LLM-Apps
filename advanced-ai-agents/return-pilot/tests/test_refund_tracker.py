"""Tests for the Refund Tracker Agent."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from datetime import date, timedelta

from agents.refund_tracker import run
from models import Purchase, ReturnStatus


def _make_purchase(overrides=None) -> Purchase:
    p = Purchase(
        id="test-refund-001",
        retailer="amazon",
        item_name="USB Hub",
        item_price=24.99,
        order_date=date.today() - timedelta(days=40),
        delivery_date=date.today() - timedelta(days=35),
        order_number="RFN-001",
        status=ReturnStatus.RETURN_INITIATED,
    )
    if overrides:
        for k, v in overrides.items():
            setattr(p, k, v)
    return p


def test_awaiting_dropoff():
    p = _make_purchase()
    purchases = {"test-001": p}
    actions = run(purchases)
    assert any(a.action_type == "awaiting_dropoff" for a in actions)


def test_in_transit_alert():
    p = _make_purchase(overrides={"status": ReturnStatus.IN_TRANSIT})
    purchases = {"test-001": p}
    actions = run(purchases)
    assert any(a.action_type == "in_transit_alert" for a in actions)


def test_refund_pending_alert():
    p = _make_purchase(overrides={"status": ReturnStatus.REFUND_PENDING})
    purchases = {"test-001": p}
    actions = run(purchases)
    assert any(a.action_type == "refund_delayed" for a in actions)


def test_refunded_no_action():
    p = _make_purchase(overrides={"status": ReturnStatus.REFUNDED})
    purchases = {"test-001": p}
    actions = run(purchases)
    assert len(actions) == 0


def test_failed_no_action():
    p = _make_purchase(overrides={"status": ReturnStatus.FAILED})
    purchases = {"test-001": p}
    actions = run(purchases)
    assert len(actions) == 0


if __name__ == "__main__":
    test_awaiting_dropoff()
    test_in_transit_alert()
    test_refund_pending_alert()
    test_refunded_no_action()
    test_failed_no_action()
    print("✅ All refund_tracker tests passed")
