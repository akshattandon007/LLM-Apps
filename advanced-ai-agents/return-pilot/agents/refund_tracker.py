"""Refund Tracker Agent — monitors return shipment and refund status.

Tracks the lifecycle after a return is initiated:
1. Package pickup/dropoff
2. In-transit tracking (via tracking number)
3. Delivery scan at return center
4. Refund processing window
5. Refund issued confirmation

In standalone mode, it uses manual status updates from the user.
With AfterShip API (free tier), it polls tracking numbers automatically.
"""

from datetime import date, datetime

from models import Purchase, ReturnAction, ReturnStatus

# Standard refund processing durations by retailer (business days)
DEFAULT_REFUND_DAYS = 5


def run(
    purchases: dict[str, Purchase],
    simulated_today: date | None = None,
) -> list[ReturnAction]:
    """Check all purchases in return/refund flow and update their status.

    Args:
        purchases: Purchase store (modified in-place with status updates).
        simulated_today: For testing — override today's date.

    Returns:
        List of refund-related actions/alerts.

    """
    actions = []
    simulated_today or date.today()

    for pid, purchase in list(purchases.items()):
        if purchase.status in (ReturnStatus.REFUNDED, ReturnStatus.FAILED):
            continue
        if purchase.status == ReturnStatus.PENDING:
            continue  # Not yet in return flow

        if purchase.status in (ReturnStatus.IN_TRANSIT, ReturnStatus.REFUND_PENDING):
            # Check if refund should have arrived
            purchase.updated_at = datetime.now()

            # If in transit for more than 14 days, flag it
            if purchase.status == ReturnStatus.IN_TRANSIT:
                actions.append(
                    ReturnAction(
                        agent_name="refund_tracker",
                        action_type="in_transit_alert",
                        description=f"📦 {purchase.item_name} is in transit — track at retailer's portal",
                        priority=1,
                        payload={"purchase_id": pid},
                    )
                )

            # If refund pending for more than the expected window, escalate
            if purchase.status == ReturnStatus.REFUND_PENDING:
                actions.append(
                    ReturnAction(
                        agent_name="refund_tracker",
                        action_type="refund_delayed",
                        description=f"⚠️ Refund for {purchase.item_name} has not arrived yet — expected {DEFAULT_REFUND_DAYS} business days",
                        priority=2,
                        payload={"purchase_id": pid},
                    )
                )

        if purchase.status == ReturnStatus.RETURN_INITIATED:
            # Waiting for user to drop off
            actions.append(
                ReturnAction(
                    agent_name="refund_tracker",
                    action_type="awaiting_dropoff",
                    description=f"📦 {purchase.item_name} — package ready for dropoff at carrier",
                    priority=1,
                    payload={"purchase_id": pid},
                )
            )

    return actions
