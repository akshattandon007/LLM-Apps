#!/usr/bin/env python3
"""
meethalf — Find the geographic midpoint between two addresses
and discover great places to meet there.

Usage:
    python meethalf.py "Address A" "Address B"
    python meethalf.py --interactive
    python meethalf.py "Address A" "Address B" --category cafe --radius 500
"""

import argparse
import sys
import time
from dataclasses import dataclass, field
from typing import Optional

from geopy.geocoders import Nominatim
from geopy.distance import geodesic
import requests


# ── Data models ──────────────────────────────────────────────────────────────

@dataclass
class Place:
    name: str
    lat: float
    lon: float
    category: str
    address: str = ""
    rating_info: str = ""


@dataclass
class MidpointResult:
    lat: float
    lon: float
    address_a: str
    address_b: str
    coords_a: tuple[float, float]
    coords_b: tuple[float, float]
    distance_km: float
    places: list[Place] = field(default_factory=list)


# ── Geocoding ────────────────────────────────────────────────────────────────

def _make_geocoder() -> Nominatim:
    """Create a Nominatim geocoder with a polite user-agent."""
    return Nominatim(user_agent="meethalf-extension/1.0")


def geocode(address: str, geocoder: Nominatim) -> tuple[float, float]:
    """
    Resolve an address to (lat, lon).

    Raises ValueError if the address cannot be found.
    """
    location = geocoder.geocode(address, exactly_one=True, timeout=10)
    if location is None:
        raise ValueError(f"Could not geocode address: {address}")
    return (location.latitude, location.longitude)


# ── Midpoint calculation ─────────────────────────────────────────────────────

def compute_midpoint(
    coord_a: tuple[float, float], coord_b: tuple[float, float]
) -> tuple[float, float]:
    """
    Calculate the geographic midpoint between two coordinates using the
    equirectangular approximation, which is accurate enough for the
    distances typical in a "where do we meet?" scenario.

    The midpoint in 3D space is computed from spherical coordinates,
    then converted back to lat/lon. This avoids the pole-singularity
    issues of a simple average.
    """
    import math

    lat1, lon1 = map(math.radians, coord_a)
    lat2, lon2 = map(math.radians, coord_b)

    # Convert to Cartesian
    x1 = math.cos(lat1) * math.cos(lon1)
    y1 = math.cos(lat1) * math.sin(lon1)
    z1 = math.sin(lat1)

    x2 = math.cos(lat2) * math.cos(lon2)
    y2 = math.cos(lat2) * math.sin(lon2)
    z2 = math.sin(lat2)

    # Midpoint in Cartesian space
    x = (x1 + x2) / 2
    y = (y1 + y2) / 2
    z = (z1 + z2) / 2

    # Normalise back to unit sphere
    hyp = math.sqrt(x * x + y * y + z * z)
    if hyp == 0:
        raise ValueError("Identical antipodal points — no unique midpoint")
    x /= hyp
    y /= hyp
    z /= hyp

    mid_lat = math.degrees(math.asin(z))
    mid_lon = math.degrees(math.atan2(y, x))

    return (round(mid_lat, 6), round(mid_lon, 6))


def great_circle_distance_km(
    coord_a: tuple[float, float], coord_b: tuple[float, float]
) -> float:
    """Return the great-circle distance in km between two coordinates."""
    return round(geodesic(coord_a, coord_b).kilometers, 1)


# ── Overpass API (POI search) ────────────────────────────────────────────────

CATEGORY_MAP = {
    "cafe":        ['"amenity"="cafe"'],
    "restaurant":  ['"amenity"="restaurant"'],
    "park":        ['"leisure"="park"'],
    "bar":         ['"amenity"="bar"', '"amenity"="pub"'],
    "library":     ['"amenity"="library"'],
    "museum":      ['"tourism"="museum"'],
    "mall":        ['"shop"="mall"', '"shop"="department_store"'],
}

DEFAULT_CATEGORIES = ["cafe", "restaurant", "park", "bar"]


def _build_overpass_query(lat: float, lon: float, radius_m: int, categories: list[str]) -> str:
    """Build an Overpass QL query for the given categories around a point."""
    category_filters = []
    for cat in categories:
        filters = CATEGORY_MAP.get(cat, [f'"amenity"="{cat}"'])
        category_filters.extend(filters)

    # Combine filters with OR
    filter_str = " || ".join(category_filters)

    query = f"""
    [out:json][timeout:25];
    (
      node[{filter_str}](around:{radius_m},{lat},{lon});
      way[{filter_str}](around:{radius_m},{lat},{lon});
    );
    out center body {radius_m};
    """
    return query.strip()


def search_places(
    lat: float, lon: float,
    radius_m: int = 1000,
    categories: Optional[list[str]] = None,
) -> list[Place]:
    """
    Query Overpass API for places matching the given categories near (lat, lon).
    Returns up to 15 results sorted by distance.
    """
    if categories is None:
        categories = DEFAULT_CATEGORIES

    query = _build_overpass_query(lat, lon, radius_m, categories)
    url = "https://overpass-api.de/api/interpreter"

    import time as _time

    data = None
    for attempt in range(3):
        try:
            resp = requests.post(
                url,
                data={"data": query},
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                    "User-Agent": "meethalf-extension/1.0",
                },
                timeout=45,
            )
            resp.raise_for_status()
            data = resp.json()
            break
        except requests.RequestException as e:
            if attempt < 2:
                print(f"  ⚠  Overpass retry {attempt+1}/3...", file=sys.stderr)
                _time.sleep(2)
                continue
            print(f"  ⚠  Overpass API request failed: {e}", file=sys.stderr)
            return []

    elements = (data or {}).get("elements", [])
    places: list[Place] = []
    seen_names: set[str] = set()

    for el in elements:
        tags = el.get("tags", {})
        name = tags.get("name", "").strip()
        if not name or name.lower() in seen_names:
            continue
        seen_names.add(name.lower())

        # Get coordinates
        if el["type"] == "node":
            plat, plon = el["lat"], el["lon"]
        else:  # way — use center
            center = el.get("center", {})
            plat, plon = center.get("lat"), center.get("lon")
            if plat is None or plon is None:
                continue

        category = (
            tags.get("amenity")
            or tags.get("leisure")
            or tags.get("tourism")
            or tags.get("shop", "other")
        )

        addr_parts = [
            tags.get(k, "") for k in ("addr:housenumber", "addr:street")
            if tags.get(k)
        ]
        address = ", ".join(addr_parts) if addr_parts else ""

        place = Place(
            name=name,
            lat=plat,
            lon=plon,
            category=category,
            address=address,
        )
        places.append(place)

        if len(places) >= 15:
            break

    # Sort by distance from midpoint
    places.sort(key=lambda p: geodesic((lat, lon), (p.lat, p.lon)).meters)
    return places


# ── Reverse geocode midpoint for a human-readable address ────────────────────

def reverse_geocode(lat: float, lon: float, geocoder: Nominatim) -> str:
    """Get a human-readable address for the midpoint coordinates."""
    try:
        location = geocoder.reverse((lat, lon), exactly_one=True, timeout=10)
        if location:
            return location.address
    except Exception:
        pass
    return f"{lat:.4f}, {lon:.4f}"


# ── Display ──────────────────────────────────────────────────────────────────

def format_report(result: MidpointResult) -> str:
    """Format the full midpoint report as a readable string."""
    lines = [
        "══════════════════════════════��════════════",
        "           🗺  MEET HALF  🗺",
        "═══════════════════════════════════════════",
        "",
        f"  From:    {result.address_a}",
        f"  To:      {result.address_b}",
        f"  Distance: {result.distance_km} km apart",
        "",
        "── Midpoint ──",
        f"  📍 {result.lat:.4f}, {result.lon:.4f}",
        "",
        "── Suggested meeting spots ──",
    ]

    if not result.places:
        lines.append("  (No places found — try a larger radius or different category)")
    else:
        for i, place in enumerate(result.places, 1):
            lines.append(f"  {i}. {place.name}")
            info = f"     🏷 {place.category}"
            if place.address:
                info += f"  📬 {place.address}"
            lines.append(info)

    lines.append("")
    lines.append("───────────────────────────────────────────")
    lines.append("  Data © OpenStreetMap contributors (ODbL)")
    lines.append("═══════════════════════════════════════════")

    return "\n".join(lines)


# ── CLI entry point ──────────────────────────────────────────────────────────

def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Find the midpoint between two addresses and places to meet.",
    )
    parser.add_argument("address_a", nargs="?", help="First address")
    parser.add_argument("address_b", nargs="?", help="Second address")
    parser.add_argument(
        "--interactive", "-i",
        action="store_true",
        help="Prompt for addresses interactively",
    )
    parser.add_argument(
        "--category", "-c",
        action="append",
        dest="categories",
        help="POI category (cafe, restaurant, park, bar, library, museum, mall). "
             "Can be specified multiple times.",
    )
    parser.add_argument(
        "--radius", "-r",
        type=int,
        default=1000,
        help="Search radius in meters around the midpoint (default: 1000)",
    )
    parser.add_argument(
        "--output", "-o",
        choices=["text", "json"],
        default="text",
        help="Output format (default: text)",
    )
    return parser.parse_args(argv)


def run(
    address_a: str,
    address_b: str,
    radius_m: int = 1000,
    categories: Optional[list[str]] = None,
) -> MidpointResult:
    """Main pipeline: geocode → midpoint → POI search → result."""
    geocoder = _make_geocoder()

    print("  🔍 Geocoding addresses...", file=sys.stderr)
    coord_a = geocode(address_a, geocoder)
    time.sleep(1)  # Nominatim rate limit: 1 req/s
    coord_b = geocode(address_b, geocoder)

    print("  🧮 Computing midpoint...", file=sys.stderr)
    mid = compute_midpoint(coord_a, coord_b)
    distance = great_circle_distance_km(coord_a, coord_b)

    print(f"  📡 Searching for places nearby...", file=sys.stderr)
    places = search_places(mid[0], mid[1], radius_m=radius_m, categories=categories)

    return MidpointResult(
        lat=mid[0],
        lon=mid[1],
        address_a=address_a,
        address_b=address_b,
        coords_a=coord_a,
        coords_b=coord_b,
        distance_km=distance,
        places=places,
    )


def main(argv: Optional[list[str]] = None) -> int:
    args = parse_args(argv)

    address_a = args.address_a
    address_b = args.address_b

    if args.interactive or not address_a or not address_b:
        address_a = input("📍 Address A: ").strip()
        address_b = input("📍 Address B: ").strip()
        if not address_a or not address_b:
            print("Both addresses are required.", file=sys.stderr)
            return 1

    categories = args.categories or DEFAULT_CATEGORIES

    result = run(address_a, address_b, radius_m=args.radius, categories=categories)

    if args.output == "json":
        import json
        data = {
            "midpoint": {"lat": result.lat, "lon": result.lon},
            "address_a": result.address_a,
            "address_b": result.address_b,
            "distance_km": result.distance_km,
            "places": [
                {"name": p.name, "lat": p.lat, "lon": p.lon,
                 "category": p.category, "address": p.address}
                for p in result.places
            ],
        }
        print(json.dumps(data, indent=2))
    else:
        print(format_report(result))

    return 0


if __name__ == "__main__":
    sys.exit(main())