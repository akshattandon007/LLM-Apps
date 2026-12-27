#!/usr/bin/env python3
"""Return Pilot — Multi-agent return tracking & label generation system.

Orchestrates 5 specialized agents:
1. Email Parser Agent    — extracts purchase data (from Gmail or CLI)
2. Policy Lookup Agent   — checks return windows & deadlines
3. Calendar Agent        — sets reminder schedules
4. Label Gen Agent       — generates QR-code return labels
5. Refund Tracker Agent  — monitors refund status

Usage:
    python main.py add <retailer> <item_name> <price> [--order-date YYYY-MM-DD]
    python main.py list [--all]
    python main.py scan
    python main.py initiate <purchase-id>
    python main.py track <purchase-id> <status>
    python main.py status
"""

import argparse
import json
import os
import sys
from datetime import date, datetime

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agents import (
    calendar_agent,
    label_gen,
    policy_lookup,
    refund_tracker,
)
from models import Purchase, ReturnAction, ReturnPolicy, ReturnStatus
from store import (
    POLICIES_FILE,
    PURCHASES_FILE,
    load_policies,
    load_purchases,
    save_policies,
    save_purchases,
)

# ── Register built-in return policies ────────────────────────────────────
BUILTIN_POLICIES_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "data", "return_policies.json"
)


def _load_builtin_policies() -> dict[str, ReturnPolicy]:
    """Load the built-in return policy database."""
    path = BUILTIN_POLICIES_PATH
    if not os.path.exists(path):
        print(f"Warning: built-in policies not found at {path}", file=sys.stderr)
        return {}

    with open(path, encoding="utf-8") as f:
        raw = json.load(f)

    from models import LabelType

    policies = {}
    for name, data in raw.items():
        policies[name] = ReturnPolicy(
            retailer=data.get("retailer", name),
            return_window_days=data["return_window_days"],
            free_returns=data.get("free_returns", True),
            label_provided=LabelType(data.get("label_provided", "printable_label")),
            notes=data.get("notes", ""),
            refund_processing_days=data.get(
                "refund_processing_days", "3-5 business days"
            ),
            restocking_fee=data.get("restocking_fee", False),
            restocking_fee_percent=data.get("restocking_fee_percent", 0.0),
        )
    return policies


def _init_policies():
    """Load or copy built-in policies to user store."""
    stored = load_policies()
    if not stored:
        stored = _load_builtin_policies()
        if stored:
            save_policies(stored)
    return stored


def orchestrator_scan(
    purchases: dict[str, Purchase], policies: dict[str, ReturnPolicy]
) -> list[ReturnAction]:
    """Run all agents and collect their actions.

    This is the core orchestration loop.
    """
    all_actions = []

    # 1. Policy Lookup Agent — check deadlines
    policy_actions = policy_lookup.run(purchases, policies)
    all_actions.extend(policy_actions)

    # 2. Calendar Agent — set reminders
    cal_actions = calendar_agent.run(purchases)
    all_actions.extend(cal_actions)

    # 3. Label Generation Agent — generate labels
    label_actions = label_gen.run(purchases, policies)
    all_actions.extend(label_actions)

    # 4. Refund Tracker — track refund status
    refund_actions = refund_tracker.run(purchases)
    all_actions.extend(refund_actions)

    return all_actions


# ── CLI Handlers ─────────────────────────────────────────────────────────


def cmd_add(args):
    """Add a purchase manually."""
    purchases = load_purchases()
    policies = _init_policies()

    import uuid

    from models import Purchase

    order_date = date.today()
    if args.order_date:
        order_date = date.fromisoformat(args.order_date)

    purchase = Purchase(
        id=uuid.uuid4().hex[:12],
        retailer=args.retailer.lower(),
        item_name=args.item_name,
        item_price=args.price,
        order_date=order_date,
        delivery_date=order_date,
        order_number=args.order_number or f"CLI-{uuid.uuid4().hex[:8].upper()}",
        status=ReturnStatus.PENDING,
    )
    purchases[purchase.id] = purchase

    # Run single scan
    actions = orchestrator_scan(purchases, policies)
    save_purchases(purchases)

    print(f"✅ Added {purchase.item_name} from {purchase.retailer}")
    for a in actions:
        if a.payload.get("purchase_id") == purchase.id:
            _print_action(a)

    # Persist policies if not yet saved
    if not os.path.exists(POLICIES_FILE):
        save_policies(policies)


def cmd_list(args):
    """List all tracked purchases."""
    purchases = load_purchases()
    if not purchases:
        print(
            "📭 No purchases tracked yet. Add one with: python main.py add <retailer> <item> <price>"
        )
        return

    # Sort by deadline or creation
    sorted_purchases = sorted(
        purchases.values(),
        key=lambda p: (p.deadline_date or date(2099, 1, 1), p.created_at),
    )

    print(f"\n{'📦 RETURN PILOT':^60}")
    print("=" * 60)
    for p in sorted_purchases:
        if p.status == ReturnStatus.REFUNDED and not args.all:
            continue

        status_icon = {
            ReturnStatus.WITHIN_WINDOW: "✅",
            ReturnStatus.DEADLINE_SOON: "⚠️",
            ReturnStatus.EXPIRED: "❌",
            ReturnStatus.RETURN_INITIATED: "📋",
            ReturnStatus.LABEL_GENERATED: "🏷️",
            ReturnStatus.IN_TRANSIT: "📦",
            ReturnStatus.REFUND_PENDING: "⏳",
            ReturnStatus.REFUNDED: "💰",
            ReturnStatus.FAILED: "🚫",
            ReturnStatus.PENDING: "⏸️",
        }.get(p.status, "❓")

        remaining = ""
        if p.deadline_date:
            days = (p.deadline_date - date.today()).days
            if days > 0:
                remaining = f" ({days}d left)"
            elif days == 0:
                remaining = " (LAST DAY!)"
            else:
                remaining = f" (OVERDUE by {abs(days)}d)"

        print(f"\n  {status_icon} {p.item_name[:40]:40s}  ${p.item_price:>6.2f}")
        print(f"     {p.retailer.title():15s}  Order #{p.order_number}")
        print(f"     Deadline: {p.deadline_date or 'TBD'}{remaining}")
        print(f"     ID: {p.id}")

    print("=" * 60)
    print(
        f"  {len([p for p in sorted_purchases if p.status != ReturnStatus.REFUNDED])} active  •  {len([p for p in purchases.values() if p.status == ReturnStatus.REFUNDED])} refunded"
    )
    print()


def cmd_scan(args):
    """Run the full orchestration scan on all tracked purchases."""
    purchases = load_purchases()
    policies = _init_policies()

    if not purchases:
        print("📭 No purchases to scan. Add one first with: python main.py add ...")
        return

    print("\n🔄 Running Return Pilot Orchestration Scan...")
    print(f"   {len(purchases)} purchase(s) tracked\n")

    all_actions = orchestrator_scan(purchases, policies)
    save_purchases(purchases)

    # Group by priority
    urgent = [a for a in all_actions if a.priority >= 2]
    normal = [a for a in all_actions if a.priority == 1]
    info = [a for a in all_actions if a.priority == 0]

    if urgent:
        print(f"{'⚠️  URGENT ACTIONS':^60}")
        print("-" * 60)
        for a in urgent:
            _print_action(a)
        print()

    if normal:
        print(f"{'📋  RECOMMENDED':^60}")
        print("-" * 60)
        for a in normal:
            _print_action(a)
        print()

    if info:
        print(f"{'ℹ️  INFO':^60}")
        print("-" * 60)
        for a in info:
            _print_action(a)
        print()

    print(f"✅ Scan complete. {len(all_actions)} action(s) generated.\n")


def cmd_initiate(args):
    """Mark a purchase as return-initiated."""
    purchases = load_purchases()
    if args.purchase_id not in purchases:
        print(f"❌ Purchase '{args.purchase_id}' not found. Use 'list' to see IDs.")
        return

    p = purchases[args.purchase_id]
    p.status = ReturnStatus.RETURN_INITIATED
    p.updated_at = datetime.now()
    save_purchases(purchases)

    print(f"✅ Return initiated for {p.item_name} from {p.retailer}")
    print(
        f"   Next: drop off package and use 'track {p.id} in_transit' to update status"
    )


def cmd_track(args):
    """Update tracking status for a purchase."""
    valid_statuses = {
        "in_transit": ReturnStatus.IN_TRANSIT,
        "refund_pending": ReturnStatus.REFUND_PENDING,
        "refunded": ReturnStatus.REFUNDED,
        "failed": ReturnStatus.FAILED,
    }
    if args.status not in valid_statuses:
        print(f"❌ Invalid status. Choose from: {', '.join(valid_statuses.keys())}")
        return

    purchases = load_purchases()
    if args.purchase_id not in purchases:
        print(f"❌ Purchase '{args.purchase_id}' not found. Use 'list' to see IDs.")
        return

    p = purchases[args.purchase_id]
    p.status = valid_statuses[args.status]
    if args.status == "refunded":
        p.refund_amount = p.item_price
    p.updated_at = datetime.now()
    save_purchases(purchases)

    print(f"✅ {p.item_name} → {args.status}")
    if args.status == "refunded":
        print(f"💰 ${p.refund_amount:.2f} refunded back to your payment method")


def cmd_status(args):
    """Show overall system status."""
    purchases = load_purchases()
    policies = load_policies()

    print(f"\n{'📊 RETURN PILOT STATUS':^60}")
    print("=" * 60)
    print(f"  Purchases tracked:   {len(purchases)}")
    print(f"  Policies cached:     {len(policies)} retailer(s)")
    print(f"  Store file:          {PURCHASES_FILE}")

    active = [
        p
        for p in purchases.values()
        if p.status not in (ReturnStatus.REFUNDED, ReturnStatus.FAILED)
    ]
    expired = [p for p in purchases.values() if p.status == ReturnStatus.EXPIRED]
    trouble = [p for p in purchases.values() if p.status == ReturnStatus.DEADLINE_SOON]
    refunded = [p for p in purchases.values() if p.status == ReturnStatus.REFUNDED]

    print(f"  Active:               {len(active)}")
    print(f"  ⚠️  Deadline soon:     {len(trouble)}")
    print(f"  ❌ Expired:            {len(expired)}")
    print(f"  💰 Refunded:           {len(refunded)}")
    print("=" * 60)
    print()


def _print_action(action: ReturnAction):
    """Pretty-print a single action."""
    icon = {
        "reminder": "⏰",
        "deadline_alert": "🔔",
        "deadline_approaching": "⚠️",
        "label_generated": "📱",
        "window_expired": "❌",
        "refund_delayed": "⏳",
        "awaiting_dropoff": "📦",
        "in_transit_alert": "🚚",
        "purchase_registered": "✅",
        "within_window": "✅",
        "restocking_fee_warning": "💸",
        "instructions_generated": "📄",
    }.get(action.action_type, "🔹")

    print(f"  {icon} [{action.agent_name}] {action.description}")


def main():
    parser = argparse.ArgumentParser(
        description="Return Pilot — Multi-agent return tracking & label generator",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # add
    p_add = sub.add_parser("add", help="Add a purchase")
    p_add.add_argument("retailer", help="Retailer name (e.g. amazon, walmart)")
    p_add.add_argument("item_name", help="Item description")
    p_add.add_argument("price", type=float, help="Purchase price")
    p_add.add_argument("--order-date", help="Order date (YYYY-MM-DD, default: today)")
    p_add.add_argument(
        "--order-number", help="Order number (auto-generated if omitted)"
    )

    # list
    p_list = sub.add_parser("list", help="List tracked purchases")
    p_list.add_argument("--all", action="store_true", help="Include refunded items")

    # scan
    sub.add_parser("scan", help="Run full orchestration scan")

    # initiate
    p_init = sub.add_parser("initiate", help="Mark a purchase as return-initiated")
    p_init.add_argument("purchase_id", help="Purchase ID from 'list'")

    # track
    p_track = sub.add_parser("track", help="Update tracking status")
    p_track.add_argument("purchase_id", help="Purchase ID")
    p_track.add_argument(
        "status",
        choices=["in_transit", "refund_pending", "refunded", "failed"],
        help="New tracking status",
    )

    # status
    sub.add_parser("status", help="Show system status")

    args = parser.parse_args()

    # Ensure policies are loaded
    _init_policies()

    handlers = {
        "add": cmd_add,
        "list": cmd_list,
        "scan": cmd_scan,
        "initiate": cmd_initiate,
        "track": cmd_track,
        "status": cmd_status,
    }
    handlers[args.command](args)


if __name__ == "__main__":
    main()
