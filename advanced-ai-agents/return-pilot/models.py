"""Shared data models for Return Pilot."""

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from enum import Enum
from typing import Optional


class ReturnStatus(str, Enum):
    """Lifecycle of a tracked purchase return."""
    PENDING = "pending"              # Just added, before deadline check
    WITHIN_WINDOW = "within_window"  # Can still be returned
    DEADLINE_SOON = "deadline_soon"  # Within 5 days of deadline
    EXPIRED = "expired"              # Past return window
    RETURN_INITIATED = "return_initiated"  # User started return process
    LABEL_GENERATED = "label_generated"    # Return label ready
    IN_TRANSIT = "in_transit"        # Package with carrier
    REFUND_PENDING = "refund_pending"      # Delivered but refund not issued
    REFUNDED = "refunded"            # Money back
    FAILED = "failed"                # Return rejected


class LabelType(str, Enum):
    """Type of return label available."""
    QR_CODE = "qr_code"
    PRINTABLE_LABEL = "printable_label"
    PREPAID_LABEL = "prepaid_label"
    IN_STORE = "in_store"
    SELLER_ARRANGED = "seller_arranged"


@dataclass
class ReturnPolicy:
    """Return policy for a retailer."""
    retailer: str
    return_window_days: int
    free_returns: bool
    label_provided: LabelType
    notes: str = ""
    refund_processing_days: str = "3-5 business days"
    restocking_fee: bool = False
    restocking_fee_percent: float = 0.0


@dataclass
class Purchase:
    """A tracked purchase with return information."""
    id: str
    retailer: str
    item_name: str
    item_price: float
    order_date: date
    delivery_date: date
    order_number: str
    status: ReturnStatus = ReturnStatus.PENDING
    deadline_date: Optional[date] = None
    return_label_path: Optional[str] = None
    tracking_number: Optional[str] = None
    refund_amount: Optional[float] = None
    notes: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class ReturnAction:
    """An action recommended by an agent."""
    agent_name: str
    action_type: str      # e.g. 'set_reminder', 'generate_label', 'check_refund'
    description: str
    priority: int = 0     # 0=info, 1=recommended, 2=urgent
    payload: dict = field(default_factory=dict)


# In-memory store for purchases (file-backed via JSON)
PURCHASES: dict[str, Purchase] = {}
POLICIES: dict[str, ReturnPolicy] = {}
