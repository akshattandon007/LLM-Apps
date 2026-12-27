"""API wrappers for PetMinder agents."""

import json
import time
import urllib.error
import urllib.parse
import urllib.request


def wikipedia_summary(query: str, sentences: int = 3) -> str | None:
    """Fetch a Wikipedia summary for a given query. Returns None on failure."""
    url = "https://en.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(
        query
    )
    try:  # nosec
        req = urllib.request.Request(url, headers={"User-Agent": "PetMinder/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
            if "extract" in data:
                return data["extract"]
            return None
    except (
        urllib.error.HTTPError,
        urllib.error.URLError,
        json.JSONDecodeError,
        OSError,
    ):
        return None


def geocode_location(location_name: str) -> dict | None:
    """Geocode a location string via Nominatim. Returns lat, lon, display_name."""
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(
        {  # nosec
            "q": location_name,
            "format": "json",
            "limit": 1,
        }
    )
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "PetMinder/1.0"})
        time.sleep(1)  # Nominatim rate limit: 1 req/sec
        with urllib.request.urlopen(req, timeout=10) as resp:
            results = json.loads(resp.read().decode())
            if results:
                r = results[0]
                return {
                    "lat": float(r["lat"]),
                    "lon": float(r["lon"]),
                    "display_name": r["display_name"],
                }
            return None
    except (
        urllib.error.HTTPError,
        urllib.error.URLError,
        json.JSONDecodeError,
        OSError,
    ):
        return None  # nosec


def find_nearby_vets(lat: float, lon: float) -> list:
    """Find nearby vet clinics via OSM Overpass API."""
    overpass_url = "https://overpass-api.de/api/interpreter"
    query = f"""
    [out:json];
    node["amenity"="veterinary"](around:10000,{lat},{lon});
    out body 10;
    """
    try:
        data = urllib.parse.urlencode({"data": query}).encode()
        req = urllib.request.Request(
            overpass_url, data=data, headers={"User-Agent": "PetMinder/1.0"}
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            results = json.loads(resp.read().decode())
            vets = []
            for element in results.get("elements", []):
                tags = element.get("tags", {})
                vets.append(
                    {
                        "name": tags.get("name", "Veterinary Clinic"),
                        "lat": element.get("lat"),
                        "lon": element.get("lon"),
                        "address": tags.get("addr:street", "Address not listed"),
                        "phone": tags.get("phone", ""),
                        "type": "veterinary",
                    }
                )
            return vets
    except (  # nosec
        urllib.error.HTTPError,
        urllib.error.URLError,
        json.JSONDecodeError,
        OSError,
    ):
        return []


def find_24hour_emergency_vet(lat: float, lon: float) -> list:
    """Search for 24-hour emergency vets via Overpass."""
    overpass_url = "https://overpass-api.de/api/interpreter"
    query = f"""
    [out:json];
    (
      node["amenity"="veterinary"]["opening_hours"~"24/7"](around:20000,{lat},{lon});
      node["emergency"="veterinary"](around:20000,{lat},{lon});
    );
    out body 5;
    """
    try:
        data = urllib.parse.urlencode({"data": query}).encode()
        req = urllib.request.Request(
            overpass_url, data=data, headers={"User-Agent": "PetMinder/1.0"}
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            results = json.loads(resp.read().decode())
            vets = []
            for element in results.get("elements", []):
                tags = element.get("tags", {})
                vets.append(
                    {
                        "name": tags.get("name", "Emergency Veterinary Hospital"),
                        "lat": element.get("lat"),
                        "lon": element.get("lon"),
                        "address": tags.get("addr:street", "Address not listed"),
                        "phone": tags.get("phone", ""),
                        "hours": tags.get("opening_hours", "24/7"),
                        "type": "emergency",
                    }
                )
            return vets
    except (
        urllib.error.HTTPError,
        urllib.error.URLError,
        json.JSONDecodeError,
        OSError,
    ):
        return []
