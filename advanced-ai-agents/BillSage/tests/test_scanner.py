"""Tests for BillScannerAgent."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from billsage.models import ServiceType
from billsage.scanner import BillScannerAgent


class TestBillScanner:
    def setup_method(self):
        self.scanner = BillScannerAgent()

    def test_parse_verizon_mobile(self):
        """Parse a Verizon mobile bill description."""
        bill = self.scanner.scan(
            "I pay Verizon $85/month for 5G Play More with 50GB data"
        )
        assert bill.provider == "Verizon"
        assert bill.service_type == ServiceType.MOBILE
        assert bill.monthly_cost == 85.0
        assert bill.current_plan_name is not None
        assert "Play" in (bill.current_plan_name or "")

    def test_parse_comcast_internet(self):
        """Parse a Comcast internet bill."""
        bill = self.scanner.scan("My Comcast internet bill is $69.99 for 300Mbps")
        assert "Comcast" in bill.provider
        assert bill.service_type == ServiceType.INTERNET
        assert bill.monthly_cost == 69.99
        assert bill.speed_mbps == 300.0

    def test_parse_duke_electricity(self):
        """Parse an electricity bill."""
        bill = self.scanner.scan("I pay Duke Energy $122.50/month for electricity")
        assert "Duke" in bill.provider
        assert bill.service_type == ServiceType.ELECTRICITY
        assert bill.monthly_cost == 122.50

    def test_parse_netflix_streaming(self):
        """Parse a streaming service bill."""
        bill = self.scanner.scan("Netflix costs me $15.99/month for Premium")
        assert bill.provider == "Netflix"
        assert bill.service_type == ServiceType.STREAMING
        assert bill.monthly_cost == 15.99

    def test_parse_unknown_provider(self):
        """Parse a bill with no known provider."""
        bill = self.scanner.scan("I pay $50/month for some service")
        assert bill.provider == "Unknown Provider"
        assert bill.monthly_cost == 50.0

    def test_parse_with_contract(self):
        """Parse a bill with contract term."""
        bill = self.scanner.scan("AT&T Fiber $55/month for 300Mbps, 12 month contract")
        assert bill.contract_term_months == 12
        assert bill.monthly_cost == 55.0
        assert bill.speed_mbps == 300.0

    def test_extract_data_allowance(self):
        """Extract data allowance from text."""
        bill = self.scanner.scan("T-Mobile $70/month with 100GB data")
        assert bill.data_allowance_gb == 100.0

    def test_no_text_returns_defaults(self):
        """Empty text should return default bill."""
        bill = self.scanner.scan("")
        assert bill.provider is not None
        assert bill.monthly_cost == 0.0
