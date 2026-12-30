"""Packing Agent — generates a weather- and activity-aware packing list."""

from wanderplan.models import Preferences, WeatherForecast, Itinerary, PackingItem


class PackingAgent:
    """Generates a packing checklist based on weather, activities, and trip context."""

    def generate(
        self,
        prefs: Preferences,
        weather: WeatherForecast,
        itinerary: Itinerary,
    ) -> list[PackingItem]:
        """Create a packing list tailored to the trip."""
        items: list[PackingItem] = []
        temps = [h["temp_c"] for h in weather.hourly if h["temp_c"] is not None]

        # === Weather-based clothing ===
        if temps:
            avg_temp = sum(temps) / len(temps)
            max_temp = max(temps)
            min_temp = min(temps)

            if min_temp < 10:
                items.append(PackingItem("Jacket or warm coat", "clothing", note=f"Low of {min_temp:.0f}°C"))
            if min_temp < 5:
                items.append(PackingItem("Hat and gloves", "clothing"))
            if avg_temp > 20:
                items.append(PackingItem("Light clothing / t-shirts", "clothing", note=f"Avg {avg_temp:.0f}°C"))
            if max_temp > 28:
                items.append(PackingItem("Sunscreen (SPF 30+)", "essential"))
                items.append(PackingItem("Sunglasses", "essential"))
                items.append(PackingItem("Water bottle", "essential"))
            if any(h["precip_pct"] > 30 for h in weather.hourly if h.get("precip_pct")):
                items.append(PackingItem("Umbrella or rain jacket", "weather"))
        else:
            items.append(PackingItem("Comfortable clothing", "clothing"))

        # Comfortable walking shoes for any trip with walking
        items.append(PackingItem("Comfortable walking shoes", "clothing"))

        # === Activity-based items ===
        categories = set(s.poi.category for s in itinerary.slots)
        for cat in categories:
            cat_lower = cat.lower()
            if cat_lower in ("nature", "park", "beach", "outdoor"):
                items.append(PackingItem("Comfortable outdoor gear", "activity"))
                break

        for slot in itinerary.slots:
            if "beach" in slot.poi.tags or slot.poi.category.lower() == "nature":
                items.append(PackingItem("Swimwear / towel", "activity"))
                break

        # === Essentials ===
        items.append(PackingItem("Phone charger / power bank", "essential"))
        items.append(PackingItem("ID / wallet", "essential"))

        # Transport-specific
        if prefs.transport == "walking":
            items.append(PackingItem("Comfortable backpack", "activity"))

        # === Deduplicate ===
        seen = set()
        deduped = []
        for item in items:
            key = item.item.lower()
            if key in seen:
                continue
            seen.add(key)
            deduped.append(item)

        return deduped
