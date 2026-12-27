"""Tests for the Calendar Agent."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from datetime import date, timedelta

from agents.calendar_agent import run
from models import Purchase, ReturnStatus


def _make_purchase(overrides=None) -> Purchase:
    p = Purchase(
        id="test-001",
        retailer="amazon",
        item_name="Test Item",
        item_price=49.99,
        order_date=date.today() - timedelta(days=25),
        delivery_date=date.today() - timedelta(days=25),
        order_number="ORD-001",
        status=ReturnStatus.WITHIN_WINDOW,
        deadline_date=date.today() + timedelta(days=5),
    )
    if overrides:
        for k, v in overrides.items():
            setattr(p, k, v)
    return p


def test_reminder_5_days():
    p = _make_purchase(overrides={"deadline_date": date.today() + timedelta(days=5)})
    purchases = {"test-001": p}
    actions = run(purchases)
    assert any(a.action_type == "reminder" for a in actions)


def test_no_reminder_for_refunded():
    p = _make_purchase(
        overrides={
            "status": ReturnStatus.REFUNDED,
            "deadline_date": date.today() + timedelta(days=5),
        }
    )
    purchases = {"test-001": p}
    actions = run(purchases)
    # Should not produce actions for refunded items
    assert len(actions) == 0


def test_no_reminder_for_expired():
    p = _make_purchase(
        overrides={
            "status": ReturnStatus.EXPIRED,
            "deadline_date": date.today() - timedelta(days=1),
        }
    )
    purchases = {"test-001": p}
    actions = run(purchases)
    assert len(actions) == 0


def test_no_deadline_no_reminder():
    p = _make_purchase(overrides={"deadline_date": None})
    purchases = {"test-001": p}
    actions = run(purchases)
    assert len(actions) == 0


if __name__ == "__main__":
    test_reminder_5_days()
    test_no_reminder_for_refunded()
    test_no_reminder_for_expired()
    test_no_deadline_no_reminder()
    print("✅ All calendar_agent tests passed")
