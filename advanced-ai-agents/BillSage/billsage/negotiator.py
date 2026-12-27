"""Negotiator Agent — Drafts scripts for negotiating better deals.

This agent creates structured negotiation scripts that users can follow
when calling their provider to ask for a better rate. It leverages
competitor pricing and the user's loyalty as leverage.
"""

from .models import BillDetails, NegotiationScript, SavingsAnalysis


class NegotiatorAgent:
    """Agent that drafts negotiation scripts."""

    def __init__(self):
        self.name = "Negotiator Agent"

    def draft_script(
        self, bill: BillDetails, savings: SavingsAnalysis
    ) -> NegotiationScript:
        """Create a negotiation script based on bill and savings analysis."""
        best_alt = savings.best_alternative
        competitor_lever = None
        if best_alt:
            competitor_lever = f"{best_alt.provider} is offering {best_alt.plan_name} at ${best_alt.monthly_cost:.2f}/month"

        provider_retention_numbers = {
            "verizon": "1-800-922-0204",
            "comcast": "1-800-934-6489",
            "xfinity": "1-800-934-6489",
            "spectrum": "1-833-224-6601",
            "at&t": "1-800-288-2020",
            "t-mobile": "1-877-453-1304",
            "geico": "1-800-861-8380",
            "progressive": "1-800-776-4737",
            "netflix": "1-800-585-7264",
            "hulu": "1-888-276-1089",
        }

        ret_number = None
        for key, number in provider_retention_numbers.items():
            if key in bill.provider.lower():
                ret_number = number
                break

        script = NegotiationScript(
            title=f"How to negotiate a better deal with {bill.provider}",
            opener=self._build_opener(bill, competitor_lever),
            key_points=self._build_key_points(bill, savings, competitor_lever),
            retention_offers_to_expect=self._expected_offers(bill),
            closing=self._build_closing(),
            provider_retention_number=ret_number,
            competitor_lever=competitor_lever,
        )

        return script

    def _build_opener(self, bill: BillDetails, competitor_lever: str | None) -> str:
        """Draft the opening statement for the call."""
        parts = [
            (
                f"\"Hi, I'm calling about my {bill.service_type.value} account. "
                f"I've been a customer for a while and I'm currently paying "
                f'${bill.monthly_cost:.2f}/month for {bill.current_plan_name or "my current plan"}."'
            ),
        ]

        if competitor_lever:
            parts.append(
                f"\n\n\"I've been looking at other options and {competitor_lever}. "
                f"Before I decide to switch, I wanted to see if you can offer "
                f"a better rate or match what they're offering.\"",
            )
        else:
            parts.append(
                "\n\n\"I'm reviewing my monthly expenses and wondering if there "
                "are any current promotions or loyalty discounts you can apply "
                'to my account to bring the cost down."',
            )

        return " ".join(parts)

    def _build_key_points(
        self, bill: BillDetails, savings: SavingsAnalysis, competitor_lever: str | None
    ) -> list[str]:
        """Build talking points for the negotiation."""
        points = [
            f"Your current cost: ${bill.monthly_cost:.2f}/month (${savings.current_annual:.0f}/year)",
        ]

        if savings.max_annual_savings > 0 and competitor_lever:
            points.append(
                f"Competitor offer: Save ${savings.max_annual_savings:.0f}/year "
                f"with {savings.best_alternative.provider if savings.best_alternative else 'a competitor'}",
            )

        points.extend(
            [
                "Be polite but firm — retention agents are trained to offer discounts to customers who ask",
                "Ask about: 'loyalty discount', 'retention offer', 'current promotions', 'price match'",
                "If they say no, ask to speak to the retention/cancellation department",
                "Mention you're a long-time customer who wants to stay but needs the price to be competitive",
                "Have the competitor offer ready to reference as leverage",
            ]
        )

        if bill.contract_term_months and bill.contract_term_months > 0:
            points.append(
                f"You're under contract for {bill.contract_term_months} more months — "
                f"ask about early upgrade or plan change options within your contract",
            )
        else:
            points.append(
                "You're not under contract — this gives you maximum leverage to negotiate or leave",
            )

        return points

    def _expected_offers(self, bill: BillDetails) -> list[str]:
        """What retention offers to expect."""
        offers = [
            "10-20% discount for 6-12 months",
            "A free service upgrade at the same price",
            "Waived late fees or equipment charges",
            "A 'new customer' promo rate match",
            "Bundle discount (adding another service)",
        ]

        if bill.service_type.value in ("internet", "mobile"):
            offers.append("Increased speed/data at no extra charge")

        return offers

    def _build_closing(self) -> str:
        """Draft the closing statement."""
        return (
            '"Thanks for checking on that. I appreciate you working with me '
            "on the price. If you can send me a confirmation email with the "
            "new rate and how long it's guaranteed for, that would be great.\""
        )
