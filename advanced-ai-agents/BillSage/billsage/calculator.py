"""Savings Calculator Agent — Computes potential savings across options.

This agent takes the current bill details and a list of alternative plans,
then calculates annual savings, switching costs, and break-even periods.
"""

from .models import AlternativePlan, BillDetails, SavingsAnalysis


class SavingsCalculatorAgent:
    """Agent that computes savings analysis."""

    def __init__(self):
        self.name = "Savings Calculator Agent"

    def analyze(
        self, bill: BillDetails, alternatives: list[AlternativePlan]
    ) -> SavingsAnalysis:
        """Compare current bill against alternatives and compute savings."""
        current_monthly = bill.effective_monthly
        current_annual = current_monthly * 12

        # Score and rank alternatives
        scored_alts = []
        for alt in alternatives:
            if alt.monthly_cost <= 0:
                continue

            effective_alt_monthly = alt.monthly_cost
            if alt.promo_months > 0 and alt.promo_monthly_cost is not None:
                # Average over first year
                effective_alt_monthly = (
                    alt.promo_monthly_cost * alt.promo_months
                    + alt.monthly_cost * (12 - alt.promo_months)
                ) / 12

            monthly_saving = current_monthly - effective_alt_monthly
            annual_saving = current_annual - (effective_alt_monthly * 12)

            # Adjust for setup fees
            if alt.setup_fee > 0:
                annual_saving -= alt.setup_fee
                monthly_saving = annual_saving / 12

            alt.estimated_annual_cost = effective_alt_monthly * 12

            scored_alts.append(
                {
                    "alt": alt,
                    "monthly_saving": monthly_saving,
                    "annual_saving": annual_saving,
                    "score": annual_saving,  # Simple: higher annual savings = better
                }
            )

        # Sort by savings (highest first)
        scored_alts.sort(key=lambda x: x["annual_saving"], reverse=True)

        # Build analysis
        analysis = SavingsAnalysis(
            current_monthly=current_monthly,
            current_annual=current_annual,
        )

        for item in scored_alts:
            analysis.alternatives.append(item["alt"])

        if scored_alts:
            best = scored_alts[0]
            analysis.best_alternative = best["alt"]
            analysis.max_monthly_savings = max(0, best["monthly_saving"])
            analysis.max_annual_savings = max(0, best["annual_saving"])

        # Determine switching difficulty
        if bill.contract_term_months and bill.contract_term_months > 6:
            analysis.switching_difficulty = "hard"
        elif bill.contract_term_months and bill.contract_term_months > 0:
            analysis.switching_difficulty = "medium"
        else:
            analysis.switching_difficulty = "easy"

        # Generate recommendation
        analysis.recommendation = self._generate_recommendation(bill, analysis)

        return analysis

    def _generate_recommendation(
        self, bill: BillDetails, analysis: SavingsAnalysis
    ) -> str:
        """Generate a plain-language recommendation."""
        if analysis.max_annual_savings <= 0:
            return (
                f"Your current {bill.service_type.value} plan at {bill.provider} "
                f"is already competitively priced. Consider checking back in 3-6 months "
                f"for new promotions."
            )

        best = analysis.best_alternative
        if not best:
            return "No clear alternative found. Consider calling your provider to negotiate."

        if analysis.switching_difficulty == "hard":
            return (
                f"You could save ${analysis.max_annual_savings:.0f}/year by switching to "
                f"{best.provider} ({best.plan_name}), but your current contract makes "
                f"switching difficult. First, call {bill.provider} and ask about early "
                f"termination fee waivers or retention offers."
            )

        return (
            f"Switch to {best.provider} - {best.plan_name} to save "
            f"${analysis.max_annual_savings:.0f}/year "
            f"(${analysis.max_monthly_savings:.0f}/month). "
            f"This is a {'no-contract' if best.contract_term_months is None else f'{best.contract_term_months}-month contract'} option."
        )
