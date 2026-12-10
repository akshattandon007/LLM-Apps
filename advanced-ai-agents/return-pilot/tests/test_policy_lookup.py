"""Tests for the Policy Lookup Agent."""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from datetime import date, timedelta
from models import Purchase, ReturnPolicy, ReturnStatus, LabelType
from agents.policy_lookup import run, calculate_deadline


def _make_purchase(overrides=None) -> Purchase:
    p = Purchase(
        id="test-001",
        retailer="amazon",
        item_name="Test Item",
        item_price=49.99,
        order_date=date.today(),
        delivery_date=date.today(),
        order_number="ORD-001",
    )
    if overrides:
        for k, v in overrides.items():
            setattr(p, k, v)
    return p


def _make_policy(retailer="amazon") -> ReturnPolicy:
    return ReturnPolicy(
        retailer=retailer,
        return_window_days=30,
        free_returns=True,
        label_provided=LabelType.QR_CODE,
        refund_processing_days="3-5 days",
    )


def test_within_window():
    purchases = {"test-001": _make_purchase()}
    policies = {"amazon": _make_policy()}
    actions = run(purchases, policies)

    assert purchases["test-001"].status == ReturnStatus.WITHIN_WINDOW
    assert purchases["test-001"].deadline_date is not None
    # Should be 30 days from today
    expected = date.today() + timedelta(days=30)
    assert purchases["test-001"].deadline_date == expected


def test_deadline_soon():
    purchases = {"test-001": _make_purchase()}
    policies = {"amazon": _make_policy()}
    # Set delivery to 26 days ago so 4 days remain
    purchases["test-001"].delivery_date = date.today() - timedelta(days=26)
    actions = run(purchases, policies)

    assert purchases["test-001"].status == ReturnStatus.DEADLINE_SOON
    assert purchases["test-001"].deadline_date == date.today() + timedelta(days=4)


def test_expired():
    purchases = {"test-001": _make_purchase()}
    policies = {"amazon": _make_policy()}
    purchases["test-001"].delivery_date = date.today() - timedelta(days=31)
    actions = run(purchases, policies)

    assert purchases["test-001"].status == ReturnStatus.EXPIRED


def test_unknown_retailer():
    purchases = {"test-001": _make_purchase(overrides={"retailer": "unknownstore"})}
    policies = {}
    actions = run(purchases, policies)

    # Should still get an unknown_retailer action
    assert any(a.action_type == "unknown_retailer" for a in actions)


def test_restocking_fee_warning():
    policy = _make_policy("bestbuy")
    policy.restocking_fee = True
    policy.restocking_fee_percent = 15

    purchases = {"test-001": _make_purchase(overrides={"retailer": "bestbuy"})}
    policies = {"bestbuy": policy}
    actions = run(purchases, policies)

    assert any(a.action_type == "restocking_fee_warning" for a in actions)


if __name__ == "__main__":
    test_within_window()
    test_deadline_soon()
    test_expired()
    test_unknown_retailer()
    test_restocking_fee_warning()
    print("✅ All policy_lookup tests passed")
