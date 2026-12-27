"""DietCheck Agent — cross-references food/plants against pet species for toxicity."""

import json
import os


class DietCheckAgent:
    """Checks if a given food/item is toxic to a specific pet species."""

    def __init__(self):
        self._load_toxic_data()

    def _load_toxic_data(self):
        data_path = os.path.join(
            os.path.dirname(__file__), "..", "data", "toxic_foods.json"
        )
        with open(data_path, encoding="utf-8") as f:
            self.toxic_db = json.load(f)

    def get_supported_species(self) -> list:
        return list(self.toxic_db.keys())

    def check_food(self, food_item: str, species: str = "dog") -> dict:
        """Check if a food item is toxic. Returns a dict with safety info."""
        species = species.lower()
        if species not in self.toxic_db:
            return {
                "food": food_item,
                "species": species,
                "status": "unknown",
                "message": f"No toxicity data available for '{species}'.",
            }

        food_lower = food_item.lower().strip()

        # Check highly toxic list
        for item in self.toxic_db[species]["highly_toxic"]:
            if (
                item["name"].lower().startswith(food_lower)
                or food_lower in item["name"].lower()
            ):
                return {
                    "food": food_item,
                    "species": species,
                    "status": "highly_toxic",
                    "symptoms": item["symptoms"],
                    "action": item["action"],
                    "message": f"⚠️ {food_item} is HIGHLY TOXIC to {species}s!",
                }

        # Check moderate risk list
        for item in self.toxic_db[species]["moderate_risk"]:
            if (
                item["name"].lower().startswith(food_lower)
                or food_lower in item["name"].lower()
            ):
                return {
                    "food": food_item,
                    "species": species,
                    "status": "moderate_risk",
                    "symptoms": item["symptoms"],
                    "action": item["action"],
                    "message": f"⚠️ {food_item} carries MODERATE RISK for {species}s.",
                }

        # Check safe list
        for item in self.toxic_db[species]["safe"]:
            if food_lower in item.lower():
                return {
                    "food": food_item,
                    "species": species,
                    "status": "safe",
                    "message": f"✅ {food_item} is generally SAFE for {species}s in moderation.",
                }

        # Not found in database — flag as caution
        return {
            "food": food_item,
            "species": species,
            "status": "unlisted",
            "message": f"ℹ️ {food_item} is not in our database for {species}s. When in doubt, consult your veterinarian.",
        }

    def fetch_wikipedia_context(self, food_item: str, species: str) -> str | None:
        """Optionally enrich with Wikipedia context about the food item."""
        import os
        import sys

        _root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if _root not in sys.path:
            sys.path.insert(0, _root)
        from utils.apis import wikipedia_summary

        query = f"{food_item} pet toxicity"
        return wikipedia_summary(query, sentences=2)
