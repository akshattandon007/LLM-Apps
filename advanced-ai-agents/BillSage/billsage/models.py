"""Data models for BillSage."""

from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class ServiceType(str, Enum):
    """Types of recurring bills BillSage can optimize."""
    INTERNET = "internet"
    MOBILE = "mobile"
    ELECTRICITY = "electricity"
    INSURANCE = "insurance"
    STREAMING = "streaming"
    CABLE = "cable"
    GAS = "gas"
    WATER = "water"
    OTHER = "other"


@dataclass
class BillDetails:
    """Structured data extracted from a bill."""
    provider: str
    service_type: ServiceType
    monthly_cost: float
    contract_term_months: Optional[int] = None
    data_allowance_gb: Optional[float] = None
    speed_mbps: Optional[float] = None
    current_plan_name: Optional[str] = None
    additional_fees: float = 0.0
    discount_ending_soon: bool = False
    original_text: str = ""
    parsed_confidence: float = 1.0

    @property
    def effective_monthly(self) -> float:
        """Total monthly cost including fees."""
        return self.monthly_cost + self.additional_fees


@dataclass
class AlternativePlan:
    """A competing plan or provider found during market comparison."""
    provider: str
    plan_name: str
    monthly_cost: float
    contract_term_months: Optional[int] = None
    data_allowance_gb: Optional[float] = None
    speed_mbps: Optional[float] = None
    setup_fee: float = 0.0
    source_url: Optional[str] = None
    promo_months: int = 0
    promo_monthly_cost: Optional[float] = None
    estimated_annual_cost: Optional[float] = None


@dataclass
class SavingsAnalysis:
    """Comparison of current bill vs alternatives."""
    current_monthly: float
    current_annual: float
    alternatives: list[AlternativePlan] = field(default_factory=list)
    best_alternative: Optional[AlternativePlan] = None
    max_monthly_savings: float = 0.0
    max_annual_savings: float = 0.0
    switching_difficulty: str = "medium"  # easy, medium, hard
    recommendation: str = ""


@dataclass
class NegotiationScript:
    """A script for negotiating a better deal."""
    title: str
    opener: str
    key_points: list[str] = field(default_factory=list)
    retention_offers_to_expect: list[str] = field(default_factory=list)
    closing: str = ""
    provider_retention_number: Optional[str] = None
    competitor_lever: Optional[str] = None


@dataclass
class BillSageReport:
    """Complete output from the BillSage pipeline."""
    bill: BillDetails
    savings: SavingsAnalysis
    script: NegotiationScript
    summary: str = ""
    tips: list[str] = field(default_factory=list)
