"""POI Agent — finds points of interest near a destination using Nominatim + Overpass."""

import json
import urllib.request
import urllib.parse
import time
from wanderplan.models import PointOfInterest

# OSM tag queries for different interest categories
INTEREST_QUERIES = {
    "sightseeing": [
        'node["tourism"="attraction"](around:3000,{lat},{lon});',
        'node["historic"](around:3000,{lat},{lon});',
    ],
    "culture": [
        'node["tourism"="museum"](around:3000,{lat},{lon});',
        'node["amenity"="theatre"](around:3000,{lat},{lon});',
        'node["tourism"="gallery"](around:3000,{lat},{lon});',
    ],
    "food": [
        'node["amenity"="restaurant"](around:2000,{lat},{lon});',
        'node["amenity"="cafe"](around:2000,{lat},{lon});',
    ],
    "nature": [
        'node["leisure"="park"](around:3000,{lat},{lon});',
        'node["natural"="beach"](around:5000,{lat},{lon});',
        'node["leisure"="garden"](around:3000,{lat},{lon});',
    ],
    "shopping": [
        'node["shop"](around:2000,{lat},{lon});',
    ],
    "nightlife": [
        'node["amenity"="bar"](around:2000,{lat},{lon});',
        'node["amenity"="pub"](around:2000,{lat},{lon});',
        'node["amenity"="nightclub"](around:2000,{lat},{lon});',
    ],
    "adventure": [
        'node["leisure"="sports_centre"](around:3000,{lat},{lon});',
        'node["sport"](around:3000,{lat},{lon});',
    ],
    "landmark": [
        'node["tourism"="viewpoint"](around:3000,{lat},{lon});',
        'node["man_made"="lighthouse"](around:5000,{lat},{lon});',
    ],
}

CATEGORY_NAMES = {
    "sightseeing": "Attractions",
    "culture": "Culture",
    "food": "Food & Drink",
    "nature": "Nature & Outdoors",
    "shopping": "Shopping",
    "nightlife": "Nightlife",
    "adventure": "Adventure",
    "landmark": "Landmarks",
}

# Category → indoor flag
INDOOR_CATEGORIES = {"museum", "gallery", "theatre", "restaurant", "cafe", "shop"}


class POIAgent:
    """Finds points of interest using Nominatim (geocoding) + Overpass API (POI search)."""

    NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
    OVERPASS_URL = "https://overpass-api.de/api/interpreter"

    def geocode(self, place_name: str) -> tuple[float, float] | None:
        """Convert a place name to lat/lon coordinates."""
        params = {
            "q": place_name,
            "format": "json",
            "limit": 1,
        }
        url = f"{self.NOMINATIM_URL}?{urllib.parse.urlencode(params)}"
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "wanderplan/1.0 (trip planner)",
                    "Accept": "application/json",
                },
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                results = json.loads(resp.read().decode())
            if results:
                return (float(results[0]["lat"]), float(results[0]["lon"]))
        except Exception as e:
            print(f"  ⚠ Geocoding warning: {e}")
        return None

    def find_pois(
        self,
        lat: float,
        lon: float,
        interests: list[str],
        limit_per_category: int = 5,
    ) -> list[PointOfInterest]:
        """Find POIs near coordinates matching user interests."""
        all_pois: list[PointOfInterest] = []
        seen_names: set[str] = set()

        # Map general interests to OSM queries
        interest_tags = []
        for interest in interests:
            queries = INTEREST_QUERIES.get(interest, [])
            interest_tags.extend(queries)

        # If nothing specific, add a broad attraction search
        if not interest_tags:
            interest_tags = INTEREST_QUERIES["sightseeing"]

        # Build Overpass query
        node_queries = "\n".join(interest_tags).format(lat=lat, lon=lon)
        overpass_query = f"""
        [out:json][timeout:15];
        (
            {node_queries}
        );
        out body 30;
        """

        try:
            req = urllib.request.Request(
                self.OVERPASS_URL,
                data=urllib.parse.urlencode({"data": overpass_query}).encode(),
                headers={
                    "User-Agent": "wanderplan/1.0 (trip planner)",
                    "Content-Type": "application/x-www-form-urlencoded",
                },
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode())
        except Exception as e:
            print(f"  ⚠ Overpass API warning: {e}")
            # Fall back to Nominatim-based POI search
            return self._nominatim_poi_fallback(lat, lon, interests, limit_per_category)

        elements = data.get("elements", [])
        for elem in elements[:30]:
            name = (elem.get("tags", {}) or {}).get("name", "")
            if not name or name.lower() in seen_names:
                continue
            seen_names.add(name.lower())

            tags = elem.get("tags", {}) or {}
            cat = self._categorize_elem(tags)
            poi = PointOfInterest(
                name=name,
                category=cat,
                lat=float(elem.get("lat", elem.get("center", {}).get("lat", lat))) if "lat" in elem or "center" in elem else lat,
                lon=float(elem.get("lon", elem.get("center", {}).get("lon", lon))) if "lon" in elem or "center" in elem else lon,
                address=tags.get("addr:street", "") or tags.get("address", "") or "",
                description=tags.get("description", "") or tags.get("opening_hours", "") or "",
                opening_hours=tags.get("opening_hours", ""),
                indoor=cat.lower() in INDOOR_CATEGORIES or cat.lower() in ("restaurant", "cafe", "shop", "museum", "gallery", "theatre"),
            )

            # Estimate duration
            if cat in ("museum", "gallery"):
                poi.estimated_duration_min = 120
            elif cat in ("restaurant",):
                poi.estimated_duration_min = 90
            elif cat in ("cafe",):
                poi.estimated_duration_min = 45
            elif cat in ("park", "nature", "beach"):
                poi.estimated_duration_min = 60
            elif cat in ("shop", "shopping"):
                poi.estimated_duration_min = 45
            else:
                poi.estimated_duration_min = 30

            all_pois.append(poi)

        # Deduplicate and sort — prefer named, high-interest POIs
        # Prioritize by relevance to user interests
        interest_categories = set(interests)
        scored = []
        for poi in all_pois:
            score = 0
            if poi.category.lower() in interest_categories:
                score += 3
            if poi.indoor:
                score += 1  # bonus for weather-flexible
            if poi.opening_hours:
                score += 1
            scored.append((score, poi))

        scored.sort(key=lambda x: -x[0])
        return [p for _, p in scored][:20]

    def _categorize_elem(self, tags: dict) -> str:
        """Map OSM tags to our category system."""
        tourism = tags.get("tourism", "")
        amenity = tags.get("amenity", "")
        leisure = tags.get("leisure", "")
        shop = tags.get("shop", "")
        historic = tags.get("historic", "")
        natural = tags.get("natural", "")

        if tourism == "museum" or tourism == "gallery":
            return "culture"
        if tourism == "attraction" or historic:
            return "sightseeing"
        if tourism == "viewpoint":
            return "landmark"
        if amenity in ("restaurant", "fast_food"):
            return "food"
        if amenity in ("cafe",):
            return "food"
        if amenity in ("bar", "pub", "nightclub"):
            return "nightlife"
        if amenity == "theatre":
            return "culture"
        if leisure in ("park", "garden"):
            return "nature"
        if natural == "beach":
            return "nature"
        if shop:
            return "shopping"
        if leisure == "sports_centre":
            return "adventure"
        return "sightseeing"

    def _nominatim_poi_fallback(
        self, lat: float, lon: float, interests: list[str], limit: int
    ) -> list[PointOfInterest]:
        """Fallback POI search using Nominatim's structured query."""
        all_pois = []
        seen_names = set()

        category_map = {
            "sightseeing": "tourist_attraction",
            "culture": "museum",
            "food": "restaurant",
            "nature": "park",
            "shopping": "mall",
        }

        for interest in interests:
            if interest not in category_map:
                continue
            poi_type = category_map[interest]
            params = {
                "format": "json",
                "limit": 5,
                "q": poi_type,
                "viewbox": f"{lon-0.05},{lat-0.05},{lon+0.05},{lat+0.05}",
                "bounded": "1",
            }
            url = f"{self.NOMINATIM_URL}?{urllib.parse.urlencode(params)}"
            try:
                req = urllib.request.Request(
                    url,
                    headers={
                        "User-Agent": "wanderplan/1.0 (trip planner)",
                        "Accept": "application/json",
                    },
                )
                with urllib.request.urlopen(req, timeout=10) as resp:
                    results = json.loads(resp.read().decode())
            except Exception:
                continue

            for r in results:
                name = r.get("display_name", "").split(",")[0]
                if not name or name.lower() in seen_names:
                    continue
                seen_names.add(name.lower())
                cat = poi_type.replace("_", " ")
                all_pois.append(
                    PointOfInterest(
                        name=name,
                        category=cat,
                        lat=float(r["lat"]),
                        lon=float(r["lon"]),
                        address=r.get("display_name", ""),
                        indoor=poi_type in ("museum", "restaurant"),
                        estimated_duration_min=90 if poi_type == "museum" else 60,
                    )
                )
            time.sleep(1)  # Nominatim rate limit

        return all_pois[:limit]
