"""Calendar Agent — schedules reminders for return deadlines.

Sets calendar reminders X days before the deadline so the user
doesn't miss the return window. Falls back to printing reminder
instructions for manual calendar entry.
"""

from datetime import date

from models import Purchase, ReturnAction, ReturnStatus

# Default reminder windows before deadline (in days)
REMINDER_WINDOWS = [5, 2, 1]


def _format_reminder_text(purchase: Purchase) -> str:
    """Generate human-readable reminder text."""
    return (
        f"📦 RETURN REMINDER\n"
        f"Item: {purchase.item_name}\n"
        f"Retailer: {purchase.retailer.title()}\n"
        f"Order: #{purchase.order_number}\n"
        f"Return by: {purchase.deadline_date}\n"
        f"Price: ${purchase.item_price:.2f}\n"
        f"To start return: use 'return-pilot initiate {purchase.id}'"
    )


def run(purchases: dict[str, Purchase]) -> list[ReturnAction]:
    """Check all purchases and suggest reminders where needed.

    Args:
        purchases: All tracked purchases (read-only in this agent).

    Returns:
        List of calendar reminder actions.

    """
    actions = []
    today = date.today()

    for pid, purchase in purchases.items():
        if purchase.status in (
            ReturnStatus.REFUNDED,
            ReturnStatus.FAILED,
            ReturnStatus.RETURN_INITIATED,
            ReturnStatus.EXPIRED,
        ):
            continue

        if not purchase.deadline_date:
            continue

        days_until = (purchase.deadline_date - today).days

        if days_until < 0:
            continue  # Already expired, handled elsewhere

        # Create reminders at each window point
        reminder_text = _format_reminder_text(purchase)

        for window_days in REMINDER_WINDOWS:
            if days_until == window_days:
                actions.append(
                    ReturnAction(
                        agent_name="calendar_agent",
                        action_type="reminder",
                        description=f"⏰ Reminder: Return {purchase.item_name} in {window_days} day{'s' if window_days > 1 else ''}!",
                        priority=2 if window_days <= 2 else 1,
                        payload={
                            "purchase_id": pid,
                            "reminder_days_before": window_days,
                            "reminder_text": reminder_text,
                            "deadline": purchase.deadline_date.isoformat(),
                        },
                    )
                )

        # If within 5 days and no specific reminder triggered, one general alert
        if 0 < days_until <= 5 and not any(
            a.payload.get("reminder_days_before") == days_until
            for a in actions
            if a.payload.get("purchase_id") == pid
        ):
            actions.append(
                ReturnAction(
                    agent_name="calendar_agent",
                    action_type="deadline_alert",
                    description=f"⏰ {purchase.item_name} return deadline in {days_until} day{'s' if days_until > 1 else ''} ({purchase.deadline_date})",
                    priority=2,
                    payload={
                        "purchase_id": pid,
                        "days_remaining": days_until,
                        "reminder_text": reminder_text,
                    },
                )
            )

    return actions
