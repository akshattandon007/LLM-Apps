"""Integration test for the full orchestrator pipeline."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from datetime import date, timedelta

from models import LabelType, Purchase, ReturnPolicy, ReturnStatus
from store import load_purchases, save_purchases


def test_full_pipeline():
    """Simulate a complete purchase lifecycle through all agents."""
    from main import orchestrator_scan

    # Create a purchase that's nearing its deadline
    purchase = Purchase(
        id="integration-001",
        retailer="amazon",
        item_name="Wireless Mouse",
        item_price=34.99,
        order_date=date.today() - timedelta(days=26),
        delivery_date=date.today() - timedelta(days=26),
        order_number="INT-001",
        status=ReturnStatus.PENDING,
    )

    policy = ReturnPolicy(
        retailer="amazon",
        return_window_days=30,
        free_returns=True,
        label_provided=LabelType.QR_CODE,
    )

    purchases = {purchase.id: purchase}
    policies = {"amazon": policy}

    # Run the orchestrator
    actions = orchestrator_scan(purchases, policies)

    # Check status was updated
    p = purchases["integration-001"]
    assert p.status != ReturnStatus.PENDING, "Status should be updated"
    assert p.deadline_date is not None, "Deadline should be set"
    assert len(actions) > 0, "Should return actions"

    # Check we got policy actions
    policy_actions = [a for a in actions if a.agent_name == "policy_lookup"]
    assert len(policy_actions) > 0, "Should have policy actions"

    # Verify the purchase persists correctly
    save_purchases(purchases)
    loaded = load_purchases()
    assert "integration-001" in loaded
    assert loaded["integration-001"].status == p.status

    # Cleanup store file
    os.remove(os.path.expanduser("~/.return-pilot/purchases.json"))


def test_recent_purchase_no_urgency():
    """A just-bought item should just be within window, not urgent."""
    from main import orchestrator_scan

    purchase = Purchase(
        id="integration-002",
        retailer="target",
        item_name="New Lamp",
        item_price=45.00,
        order_date=date.today() - timedelta(days=3),
        delivery_date=date.today() - timedelta(days=1),
        order_number="INT-002",
        status=ReturnStatus.PENDING,
    )

    policy = ReturnPolicy(
        retailer="target",
        return_window_days=90,
        free_returns=True,
        label_provided=LabelType.QR_CODE,
    )

    purchases = {purchase.id: purchase}
    policies = {"target": policy}
    actions = orchestrator_scan(purchases, policies)

    p = purchases["integration-002"]
    assert p.status == ReturnStatus.WITHIN_WINDOW
    assert not any(
        a.priority >= 2 for a in actions if a.payload.get("purchase_id") == purchase.id
    )


if __name__ == "__main__":
    test_full_pipeline()
    test_recent_purchase_no_urgency()
    print("✅ All orchestrator integration tests passed")
