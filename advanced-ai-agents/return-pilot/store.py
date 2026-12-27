"""File-backed JSON store for Return Pilot purchases."""

import json
import os
from datetime import date, datetime

from models import LabelType, Purchase, ReturnPolicy, ReturnStatus

STORE_DIR = os.path.expanduser("~/.return-pilot")
PURCHASES_FILE = os.path.join(STORE_DIR, "purchases.json")
POLICIES_FILE = os.path.join(STORE_DIR, "policies.json")


def _ensure_store():
    os.makedirs(STORE_DIR, exist_ok=True)


def _purchase_to_dict(p: Purchase) -> dict:
    return {
        "id": p.id,
        "retailer": p.retailer,
        "item_name": p.item_name,
        "item_price": p.item_price,
        "order_date": p.order_date.isoformat(),
        "delivery_date": p.delivery_date.isoformat(),
        "order_number": p.order_number,
        "status": p.status.value,
        "deadline_date": p.deadline_date.isoformat() if p.deadline_date else None,
        "return_label_path": p.return_label_path,
        "tracking_number": p.tracking_number,
        "refund_amount": p.refund_amount,
        "notes": p.notes,
        "created_at": p.created_at.isoformat(),
        "updated_at": p.updated_at.isoformat(),
    }


def _purchase_from_dict(d: dict) -> Purchase:
    return Purchase(
        id=d["id"],
        retailer=d["retailer"],
        item_name=d["item_name"],
        item_price=d["item_price"],
        order_date=date.fromisoformat(d["order_date"]),
        delivery_date=date.fromisoformat(d["delivery_date"]),
        order_number=d["order_number"],
        status=ReturnStatus(d["status"]),
        deadline_date=date.fromisoformat(d["deadline_date"])
        if d.get("deadline_date")
        else None,
        return_label_path=d.get("return_label_path"),
        tracking_number=d.get("tracking_number"),
        refund_amount=d.get("refund_amount"),
        notes=d.get("notes", ""),
        created_at=datetime.fromisoformat(d["created_at"]),
        updated_at=datetime.fromisoformat(d["updated_at"]),
    )


def save_purchases(purchases: dict[str, Purchase]):
    _ensure_store()
    data = {pid: _purchase_to_dict(p) for pid, p in purchases.items()}
    with open(PURCHASES_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def load_purchases() -> dict[str, Purchase]:
    if not os.path.exists(PURCHASES_FILE):
        return {}
    with open(PURCHASES_FILE, encoding="utf-8") as f:
        data = json.load(f)
    return {pid: _purchase_from_dict(d) for pid, d in data.items()}


def save_policies(policies: dict[str, ReturnPolicy]):
    _ensure_store()
    data = {
        name: {
            "retailer": p.retailer,
            "return_window_days": p.return_window_days,
            "free_returns": p.free_returns,
            "label_provided": p.label_provided.value,
            "notes": p.notes,
            "refund_processing_days": p.refund_processing_days,
            "restocking_fee": p.restocking_fee,
            "restocking_fee_percent": p.restocking_fee_percent,
        }
        for name, p in policies.items()
    }
    with open(POLICIES_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def load_policies() -> dict[str, ReturnPolicy]:
    if not os.path.exists(POLICIES_FILE):
        return {}
    with open(POLICIES_FILE, encoding="utf-8") as f:
        data = json.load(f)
    result = {}
    for name, d in data.items():
        result[name] = ReturnPolicy(
            retailer=d["retailer"],
            return_window_days=d["return_window_days"],
            free_returns=d["free_returns"],
            label_provided=LabelType(d["label_provided"]),
            notes=d.get("notes", ""),
            refund_processing_days=d.get("refund_processing_days", "3-5 business days"),
            restocking_fee=d.get("restocking_fee", False),
            restocking_fee_percent=d.get("restocking_fee_percent", 0.0),
        )
    return result
