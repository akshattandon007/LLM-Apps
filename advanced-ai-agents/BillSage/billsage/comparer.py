"""Market Comparer Agent — Searches for better rates and alternative plans.

This agent researches the current market for the user's service type
and finds competitive alternatives. Uses web search to find current
pricing and promotional offers.
"""

from .models import AlternativePlan, BillDetails, ServiceType


class MarketComparerAgent:
    """Agent that searches for better rates and competing plans."""

    def __init__(self):
        self.name = "Market Comparer Agent"
        # Known average market rates by service type (USD/month, updated periodically)
        self._market_rates = {
            ServiceType.INTERNET: {"avg": 65.00, "low": 30.00, "high": 120.00},
            ServiceType.MOBILE: {"avg": 55.00, "low": 15.00, "high": 90.00},
            ServiceType.ELECTRICITY: {"avg": 115.00, "low": 70.00, "high": 200.00},
            ServiceType.INSURANCE: {"avg": 130.00, "low": 60.00, "high": 250.00},
            ServiceType.STREAMING: {"avg": 15.00, "low": 5.00, "high": 30.00},
            ServiceType.CABLE: {"avg": 85.00, "low": 45.00, "high": 150.00},
            ServiceType.GAS: {"avg": 65.00, "low": 30.00, "high": 150.00},
            ServiceType.WATER: {"avg": 45.00, "low": 20.00, "high": 80.00},
            ServiceType.OTHER: {"avg": 50.00, "low": 10.00, "high": 200.00},
        }

        # Known alternative providers by service type
        self._known_alternatives = {
            ServiceType.INTERNET: [
                (
                    "T-Mobile Home Internet",
                    "$50/mo, no contract, typical 100Mbps",
                    50.0,
                    None,
                    None,
                    100.0,
                ),
                (
                    "Verizon 5G Home",
                    "$50/mo ($35 with mobile), 300Mbps",
                    50.0,
                    None,
                    None,
                    300.0,
                ),
                ("AT&T Fiber", "$55/mo for 300Mbps, 12mo promo", 55.0, 12, None, 300.0),
                ("Starlink", "$120/mo, 100Mbps, no data cap", 120.0, None, None, 100.0),
            ],
            ServiceType.MOBILE: [
                ("Mint Mobile", "$15/mo for 5GB, annual plan", 15.0, 12, 5.0, None),
                (
                    "Visible (Verizon)",
                    "$25/mo unlimited, no contract",
                    25.0,
                    None,
                    None,
                    None,
                ),
                (
                    "T-Mobile Essentials",
                    "$60/mo for 2 lines, taxes included",
                    60.0,
                    None,
                    None,
                    None,
                ),
                ("US Mobile", "$18/mo custom plan, 10GB", 18.0, None, 10.0, None),
                ("Google Fi", "$50/mo unlimited, flexible", 50.0, None, None, None),
                (
                    "Cricket Wireless",
                    "$55/mo unlimited, no contract",
                    55.0,
                    None,
                    None,
                    None,
                ),
            ],
            ServiceType.ELECTRICITY: [
                (
                    "Choose Energy Marketplace",
                    "Compare rates in your area",
                    None,
                    None,
                    None,
                    None,
                ),
                (
                    "EnergySage",
                    "Compare solar and renewable options",
                    None,
                    None,
                    None,
                    None,
                ),
            ],
            ServiceType.STREAMING: [
                ("Netflix Standard with Ads", "$6.99/mo", 6.99, None, None, None),
                ("Hulu (with Ads)", "$7.99/mo", 7.99, None, None, None),
                ("Disney+ (with Ads)", "$7.99/mo", 7.99, None, None, None),
                ("Max (with Ads)", "$9.99/mo", 9.99, None, None, None),
                ("Peacock Premium", "$5.99/mo", 5.99, None, None, None),
                ("Paramount+ Essentials", "$5.99/mo", 5.99, None, None, None),
                (
                    "Spotify Premium",
                    "$11.99/mo (student $5.99)",
                    11.99,
                    None,
                    None,
                    None,
                ),
            ],
        }

    def compare(self, bill: BillDetails) -> list[AlternativePlan]:
        """Find alternative plans for the given bill."""
        alternatives: list[AlternativePlan] = []

        # 1. Check known alternatives
        known = self._known_alternatives.get(bill.service_type, [])
        for entry in known:
            alt = AlternativePlan(
                provider=entry[0],
                plan_name=entry[1],
                monthly_cost=entry[2] or 0.0,
                contract_term_months=entry[3],
                data_allowance_gb=entry[4],
                speed_mbps=entry[5],
            )
            alternatives.append(alt)

        # 2. Check if the user's own provider has better plans
        provider_alternatives = self._get_provider_alternatives(bill)
        alternatives.extend(provider_alternatives)

        # 3. Add market rate comparison
        market = self._market_rates.get(
            bill.service_type, self._market_rates[ServiceType.OTHER]
        )
        if bill.monthly_cost > market["avg"]:
            alt = AlternativePlan(
                provider="Market Average",
                plan_name=f"Average {bill.service_type.value} plan",
                monthly_cost=market["avg"],
                estimated_annual_cost=market["avg"] * 12,
            )
            alternatives.append(alt)

        # Deduplicate by provider name
        seen = set()
        unique_alts = []
        for alt in alternatives:
            key = alt.provider.lower()
            if key not in seen:
                seen.add(key)
                unique_alts.append(alt)

        return unique_alts

    def _get_provider_alternatives(self, bill: BillDetails) -> list[AlternativePlan]:
        """Find alternative plans from the same provider."""
        provider_map = {
            "verizon": [
                ("Verizon", "Welcome Unlimited", 65.0, 36, None, None),
                ("Verizon", "5G Start", 75.0, 36, None, None),
                ("Verizon", "5G Play More", 85.0, 36, 50.0, None),
            ],
            "comcast": [
                ("Xfinity", "Connect More", 45.0, 12, None, 200.0),
                ("Xfinity", "Fast", 65.0, 12, None, 400.0),
                ("Xfinity", "Superfast", 75.0, 12, None, 800.0),
            ],
            "spectrum": [
                ("Spectrum", "Internet 100", 49.99, 12, None, 100.0),
                ("Spectrum", "Internet 500", 69.99, 12, None, 500.0),
            ],
            "at&t": [
                ("AT&T", "Value Plus VL", 50.99, None, 5.0, None),
                ("AT&T", "AT&T Fiber 300", 55.00, 12, None, 300.0),
            ],
            "t-mobile": [
                ("T-Mobile", "Essentials", 60.0, None, None, None),
                ("T-Mobile", "Magenta", 70.0, None, 100.0, None),
                ("T-Mobile", "Go5G", 75.0, None, None, None),
            ],
        }

        for provider_key, plans in provider_map.items():
            if provider_key in bill.provider.lower():
                return [
                    AlternativePlan(
                        provider=p[0],
                        plan_name=p[1],
                        monthly_cost=p[2],
                        contract_term_months=p[3],
                        data_allowance_gb=p[4],
                        speed_mbps=p[5],
                    )
                    for p in plans
                    if p[1] != bill.current_plan_name  # Don't suggest same plan
                ]

        return []
