"""Policy Lookup Agent — determines return deadlines and eligibility.

For each registered purchase, this agent:
1. Looks up the retailer's return policy
2. Calculates the deadline date (order_date + window)
3. Checks if deadline is approaching or expired
4. Flags any special conditions (restocking fees, exceptions)
"""

from datetime import date, timedelta

from models import Purchase, ReturnAction, ReturnPolicy, ReturnStatus

# Holiday extended window period (Nov 1 - Dec 31)
HOLIDAY_START = date(date.today().year, 11, 1)
HOLIDAY_END = date(date.today().year, 12, 31)


def _get_effective_window(purchase: Purchase, policy: ReturnPolicy) -> int:
    """Get the effective return window, accounting for holiday extensions."""
    # Many retailers extend holiday returns
    if (
        policy.retailer == "amazon"
        and HOLIDAY_START <= purchase.order_date <= HOLIDAY_END
    ):
        return (
            policy.extended_holiday_window_days
            if hasattr(policy, "extended_holiday_window_days")
            and policy.extended_holiday_window_days
            else policy.return_window_days
        )
    return policy.return_window_days


def calculate_deadline(purchase: Purchase, policy: ReturnPolicy) -> date:
    """Calculate the return deadline date."""
    window = _get_effective_window(purchase, policy)
    # Use delivery date as start, fall back to order date
    start = purchase.delivery_date or purchase.order_date
    return start + timedelta(days=window)


def run(
    purchases: dict[str, Purchase], policies: dict[str, ReturnPolicy]
) -> list[ReturnAction]:
    """Evaluate every purchase against return policies.

    Args:
        purchases: All tracked purchases (modified in-place with status/date updates).
        policies: Return policy database.

    Returns:
        List of actions/recommendations.

    """
    actions = []
    today = date.today()

    for pid, purchase in list(purchases.items()):
        if purchase.status in (
            ReturnStatus.REFUNDED,
            ReturnStatus.FAILED,
            ReturnStatus.RETURN_INITIATED,
        ):
            continue  # Already handled

        policy = policies.get(purchase.retailer.lower())
        if not policy:
            actions.append(
                ReturnAction(
                    agent_name="policy_lookup",
                    action_type="unknown_retailer",
                    description=f"No return policy found for '{purchase.retailer}' — please add manually",
                    priority=1,
                    payload={"purchase_id": pid},
                )
            )
            continue

        # Calculate deadline
        deadline = calculate_deadline(purchase, policy)
        purchase.deadline_date = deadline

        days_remaining = (deadline - today).days

        # Determine status
        if days_remaining < 0:
            purchase.status = ReturnStatus.EXPIRED
            actions.append(
                ReturnAction(
                    agent_name="policy_lookup",
                    action_type="window_expired",
                    description=f"Return window EXPIRED for {purchase.item_name} ({abs(days_remaining)} days ago)",
                    priority=0,
                    payload={"purchase_id": pid, "days_overdue": abs(days_remaining)},
                )
            )
        elif days_remaining <= 5:
            purchase.status = ReturnStatus.DEADLINE_SOON
            actions.append(
                ReturnAction(
                    agent_name="policy_lookup",
                    action_type="deadline_approaching",
                    description=f"⚠️ {days_remaining} days left to return {purchase.item_name} from {purchase.retailer}! Deadline: {deadline}",
                    priority=2,
                    payload={
                        "purchase_id": pid,
                        "days_remaining": days_remaining,
                        "deadline": deadline.isoformat(),
                    },
                )
            )
        else:
            purchase.status = ReturnStatus.WITHIN_WINDOW
            actions.append(
                ReturnAction(
                    agent_name="policy_lookup",
                    action_type="within_window",
                    description=f"{purchase.item_name} — return by {deadline} ({days_remaining} days remaining)",
                    priority=0,
                    payload={
                        "purchase_id": pid,
                        "days_remaining": days_remaining,
                        "deadline": deadline.isoformat(),
                    },
                )
            )

        # Flag restocking fees
        if policy.restocking_fee:
            actions.append(
                ReturnAction(
                    agent_name="policy_lookup",
                    action_type="restocking_fee_warning",
                    description=f"⚠️ {policy.retailer} charges a {policy.restocking_fee_percent}% restocking fee on opened items",
                    priority=1,
                    payload={
                        "purchase_id": pid,
                        "fee_percent": policy.restocking_fee_percent,
                    },
                )
            )

    return actions
