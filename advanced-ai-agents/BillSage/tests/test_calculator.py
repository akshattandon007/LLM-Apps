"""Tests for SavingsCalculatorAgent."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from billsage.calculator import SavingsCalculatorAgent
from billsage.models import AlternativePlan, BillDetails, ServiceType


class TestSavingsCalculator:
    def setup_method(self):
        self.calculator = SavingsCalculatorAgent()

    def test_savings_with_better_alternative(self):
        """Should calculate positive savings when alternative is cheaper."""
        bill = BillDetails(
            provider="Verizon",
            service_type=ServiceType.MOBILE,
            monthly_cost=85.0,
        )
        alts = [
            AlternativePlan(
                provider="Mint Mobile",
                plan_name="15GB Plan",
                monthly_cost=20.0,
            ),
            AlternativePlan(
                provider="Visible",
                plan_name="Unlimited",
                monthly_cost=25.0,
            ),
        ]
        analysis = self.calculator.analyze(bill, alts)
        assert analysis.max_annual_savings > 0
        assert analysis.current_annual == 85.0 * 12
        assert analysis.best_alternative is not None
        assert analysis.best_alternative.provider == "Mint Mobile"

    def test_no_savings_when_cheapest_is_current(self):
        """Should return zero savings when no better option."""
        bill = BillDetails(
            provider="CheapCo",
            service_type=ServiceType.STREAMING,
            monthly_cost=5.0,
        )
        alts = [
            AlternativePlan(
                provider="ExpensiveCo",
                plan_name="Premium",
                monthly_cost=15.0,
            ),
        ]
        analysis = self.calculator.analyze(bill, alts)
        assert analysis.max_annual_savings == 0.0

    def test_empty_alternatives(self):
        """Should handle empty alternatives list."""
        bill = BillDetails(
            provider="Provider",
            service_type=ServiceType.INTERNET,
            monthly_cost=50.0,
        )
        analysis = self.calculator.analyze(bill, [])
        assert analysis.max_annual_savings == 0.0
        assert analysis.best_alternative is None

    def test_switching_difficulty_with_contract(self):
        """Should mark switching as hard when under long contract."""
        bill = BillDetails(
            provider="Provider",
            service_type=ServiceType.MOBILE,
            monthly_cost=80.0,
            contract_term_months=24,
        )
        analysis = self.calculator.analyze(bill, [])
        assert analysis.switching_difficulty == "hard"

    def test_switching_difficulty_no_contract(self):
        """Should mark switching as easy when no contract."""
        bill = BillDetails(
            provider="Provider",
            service_type=ServiceType.MOBILE,
            monthly_cost=80.0,
        )
        analysis = self.calculator.analyze(bill, [])
        assert analysis.switching_difficulty == "easy"

    def test_effective_monthly_with_fees(self):
        """Should include additional fees in effective cost."""
        bill = BillDetails(
            provider="Provider",
            service_type=ServiceType.INTERNET,
            monthly_cost=50.0,
            additional_fees=15.0,
        )
        assert bill.effective_monthly == 65.0
        assert bill.monthly_cost == 50.0  # base cost unchanged
