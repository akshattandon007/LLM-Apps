"""Tests for MarketComparerAgent."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from billsage.comparer import MarketComparerAgent
from billsage.models import BillDetails, ServiceType


class TestMarketComparer:
    def setup_method(self):
        self.comparer = MarketComparerAgent()

    def test_internet_alternatives(self):
        """Should return internet alternatives."""
        bill = BillDetails(
            provider="Comcast",
            service_type=ServiceType.INTERNET,
            monthly_cost=69.99,
        )
        alts = self.comparer.compare(bill)
        assert len(alts) > 0
        # Should include some known internet providers
        names = [a.provider.lower() for a in alts]
        assert any("t-mobile" in n or "verizon" in n or "starlink" in n for n in names)

    def test_mobile_alternatives(self):
        """Should return mobile alternatives."""
        bill = BillDetails(
            provider="Verizon",
            service_type=ServiceType.MOBILE,
            monthly_cost=85.0,
        )
        alts = self.comparer.compare(bill)
        assert len(alts) > 0
        names = [a.provider.lower() for a in alts]
        assert any("mint" in n or "visible" in n for n in names)

    def test_deduplicates_providers(self):
        """Should not return duplicate providers."""
        bill = BillDetails(
            provider="SomeProvider",
            service_type=ServiceType.INTERNET,
            monthly_cost=80.0,
        )
        alts = self.comparer.compare(bill)
        providers = [a.provider.lower() for a in alts]
        assert len(providers) == len(set(providers)), "Duplicate providers found"

    def test_provider_specific_alternatives(self):
        """Should suggest alternative plans from the same provider."""
        bill = BillDetails(
            provider="Verizon",
            service_type=ServiceType.MOBILE,
            monthly_cost=85.0,
            current_plan_name="5G Play More",
        )
        alts = self.comparer.compare(bill)
        verizon_alts = [a for a in alts if "verizon" in a.provider.lower()]
        assert len(verizon_alts) > 0

    def test_unknown_service_type(self):
        """Should handle unknown service types gracefully."""
        bill = BillDetails(
            provider="RandomCo",
            service_type=ServiceType.OTHER,
            monthly_cost=50.0,
        )
        alts = self.comparer.compare(bill)
        assert len(alts) >= 0  # Should not crash
