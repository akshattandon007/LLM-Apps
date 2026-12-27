"""BillSage Orchestrator — Coordinates the multi-agent pipeline.

The orchestrator runs the full pipeline:
1. Bill Scanner parses user input
2. Market Comparer finds alternatives
3. Savings Calculator computes savings
4. Negotiator drafts scripts
5. Report is assembled and returned
"""

from .calculator import SavingsCalculatorAgent
from .comparer import MarketComparerAgent
from .models import BillDetails, BillSageReport
from .negotiator import NegotiatorAgent
from .scanner import BillScannerAgent
from .utils import save_report


class BillSageOrchestrator:
    """Coordinates the full multi-agent bill optimization pipeline."""

    def __init__(self):
        self.scanner = BillScannerAgent()
        self.comparer = MarketComparerAgent()
        self.calculator = SavingsCalculatorAgent()
        self.negotiator = NegotiatorAgent()

    def analyze(
        self, user_input: str, output_path: str | None = None
    ) -> BillSageReport:
        """Run the full pipeline: scan → compare → calculate → negotiate.

        Args:
            user_input: Free-form description of the bill
            output_path: Optional path to save JSON report

        Returns:
            Complete BillSageReport with all findings

        """
        # Step 1: Scan bill
        bill = self.scanner.scan(user_input)

        # Step 2: Compare market
        alternatives = self.comparer.compare(bill)

        # Step 3: Calculate savings
        savings = self.calculator.analyze(bill, alternatives)

        # Step 4: Draft negotiation script
        script = self.negotiator.draft_script(bill, savings)

        # Step 5: Build report
        summary = self._generate_summary(bill, savings)
        tips = self._generate_tips(bill, savings)

        report = BillSageReport(
            bill=bill,
            savings=savings,
            script=script,
            summary=summary,
            tips=tips,
        )

        if output_path:
            save_report(report, output_path)

        return report

    def _generate_summary(self, bill: BillDetails, savings) -> str:
        """Generate a one-paragraph summary of findings."""
        if savings.max_annual_savings > 0:
            return (
                f"BillSage found potential savings of ${savings.max_annual_savings:.0f}/year "
                f"(${savings.max_monthly_savings:.0f}/month) on your {bill.service_type.value} "
                f"bill from {bill.provider}. "
                f"We recommend {savings.recommendation}"
            )
        return (
            f"Your {bill.service_type.value} bill from {bill.provider} at "
            f"${bill.monthly_cost:.2f}/month is competitively priced. "
            f"Check back in 3-6 months for new promotions."
        )

    def _generate_tips(self, bill: BillDetails, savings) -> list[str]:
        """Generate money-saving tips based on bill analysis."""
        tips = []

        if bill.discount_ending_soon:
            tips.append(
                "Your promotional discount is ending soon — call now to lock in a renewal rate"
            )

        if bill.contract_term_months and bill.contract_term_months > 6:
            tips.append(
                "Set a calendar reminder for when your contract ends to shop around"
            )
        elif not bill.contract_term_months:
            tips.append(
                "Being out of contract gives you maximum negotiating power — use it!"
            )

        if (
            bill.service_type in ("internet", "mobile")
            and bill.speed_mbps
            and bill.speed_mbps > 200
        ):
            tips.append(
                "You may be paying for more speed than you need — check if a lower tier saves money"
            )

        tips.extend(
            [
                "Call during business hours (Tue-Wed morning) for the most patient retention agents",
                "Have your latest bill handy before calling — know exactly what you're paying",
                "If the first agent can't help, politely ask for the retention/cancellation department",
                "Set a reminder to re-negotiate every 12 months — loyalty doesn't automatically earn discounts",
            ]
        )

        return tips
