"""Client for the USDA FoodData Central (FDC) API."""

import os
import time
from typing import Any
from urllib.parse import urljoin

import httpx

BASE_URL = "https://api.nal.usda.gov/fdc/v1/"
DEFAULT_API_KEY = "DEMO_KEY"
REQUEST_INTERVAL = 1.1  # DEMO_KEY: 1 req/sec; real key: 3600/hr


class FDCClient:
    """Thin wrapper around the USDA FoodData Central API."""

    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or os.environ.get("USDA_FDC_API_KEY") or DEFAULT_API_KEY
        self._client = httpx.Client(base_url=BASE_URL, timeout=15.0)
        self._last_request: float = 0.0

    def _rate_limited(self) -> None:
        """Ensure we don't exceed the demo rate limit."""
        elapsed = time.time() - self._last_request
        if elapsed < REQUEST_INTERVAL:
            time.sleep(REQUEST_INTERVAL - elapsed)
        self._last_request = time.time()

    def search_foods(
        self,
        query: str,
        page_size: int = 25,
        data_type: str | None = None,
    ) -> dict[str, Any]:
        """Search foods by keyword.

        data_type: "Branded", "SR Legacy", "Foundation", "Survey (FNDDS)", or None for all.
        """
        self._rate_limited()
        params: dict[str, Any] = {
            "api_key": self.api_key,
            "query": query,
            "pageSize": page_size,
        }
        if data_type:
            params["dataType"] = data_type
        resp = self._client.get("foods/search", params=params)
        resp.raise_for_status()
        return resp.json()

    def get_food(self, fdc_id: int) -> dict[str, Any]:
        """Get detailed info for a specific food by FDC ID."""
        self._rate_limited()
        params = {"api_key": self.api_key}
        resp = self._client.get(f"food/{fdc_id}", params=params)
        resp.raise_for_status()
        return resp.json()

    def get_foods_list(
        self,
        data_type: str = "SR Legacy",
        page_size: int = 50,
        page_number: int = 1,
    ) -> dict[str, Any]:
        """Get a paginated list of foods (abridged format)."""
        self._rate_limited()
        params: dict[str, Any] = {
            "api_key": self.api_key,
            "dataType": data_type,
            "pageSize": page_size,
            "pageNumber": page_number,
        }
        resp = self._client.get("foods/list", params=params)
        resp.raise_for_status()
        return resp.json()

    def close(self) -> None:
        self._client.close()


def extract_nutrients(food: dict[str, Any]) -> dict[str, Any]:
    """Extract a clean dict of nutrients from a food item."""
    nutrients: dict[str, Any] = {}
    for n in food.get("foodNutrients", []):
        name = n.get("nutrientName", "")
        value = n.get("value")
        unit = n.get("unitName", "")
        if name and value is not None:
            nutrients[name] = {"value": value, "unit": unit}
    return nutrients


def format_food_summary(food: dict[str, Any]) -> str:
    """Format a food item as a readable text block for LLM context."""
    desc = food.get("description", "Unknown")
    brand = food.get("brandOwner", "")
    ingredients = food.get("ingredients", "")
    nutrients = extract_nutrients(food)

    lines = [f"## {desc}"]
    if brand:
        lines.append(f"**Brand:** {brand}")
    if ingredients:
        lines.append(f"**Ingredients:** {ingredients}")

    if nutrients:
        lines.append("**Nutrients (per serving):**")
        for name, info in sorted(nutrients.items()):
            lines.append(f"  - {name}: {info['value']} {info['unit']}")

    serving = food.get("servingSize")
    serving_unit = food.get("servingSizeUnit", "g")
    if serving:
        lines.append(f"**Serving size:** {serving} {serving_unit}")

    food_category = food.get("foodCategory")
    if food_category:
        lines.append(f"**Category:** {food_category}")

    return "\n".join(lines)
