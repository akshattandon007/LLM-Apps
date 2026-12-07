# Decisions.md — MeetHalf

## Overview
A standalone utility that finds the geographic midpoint between two addresses and discovers places to meet there. Built as an extension for the LLM-Apps repo.

---

### 1. Pure CLI tool (not web app)
**Chosen:** Python CLI
**Rejected:** Flask web app, Streamlit UI, mobile app
**Why:** An extension should be lightweight and composable. A CLI can be piped, scripted, and embedded. A web app adds deployment overhead with no benefit for a utility meant to be run ad-hoc.

### 2. Nominatim for geocoding (not Google Maps API)
**Chosen:** OpenStreetMap Nominatim (free, no API key)
**Rejected:** Google Geocoding API, Mapbox, Here Maps
**Why:** Nominatim is free, zero-auth, and sufficiently accurate for address resolution. Google Maps requires billing setup and an API key. Nominatim's 1 req/s rate limit is acceptable for a two-address lookup.

### 3. Overpass API for POI search (not Google Places)
**Chosen:** Overpass API (free, no API key)
**Rejected:** Google Places API, Foursquare, Yelp Fusion
**Why:** Overpass is free, no-auth, and returns rich OSM data. Google Places requires billing and an API key. Yelp has rate limits and requires registration. Overpass data is community-maintained and globally consistent.

### 4. 3D Cartesian midpoint (not simple average)
**Chosen:** Convert to Cartesian → average → normalise → convert back
**Rejected:** Simple (lat₁+lat₂)/2, (lon₁+lon₂)/2
**Why:** Simple averaging of lat/lon is wrong near the poles and for long distances (e.g., a point at 170°E and -170°E averages to 0°, which is on the opposite side of the globe). The 3D Cartesian method is correct for all distances and coordinates.

### 5. Geopy for distance (not haversine from scratch)
**Chosen:** `geopy.distance.geodesic`
**Rejected:** Custom haversine formula, Vincenty formula
**Why:** Geopy's geodesic uses the WGS-84 ellipsoid, which is more accurate than a sphere-based haversine. It's a well-tested library with no extra dependencies beyond what we already need (geopy also provides Nominatim access).

### 6. geopy also for Nominatim geocoding (not raw requests)
**Chosen:** `geopy.geocoders.Nominatim`
**Rejected:** Raw HTTP requests to the Nominatim API
**Why:** Geopy handles rate limiting, retries, user-agent headers, and response parsing. Raw requests would duplicate this logic and be more error-prone.

### 7. Predefined category map (not free-text category)
**Chosen:** Mapped categories (cafe, restaurant, park, bar, library, museum, mall)
**Rejected:** Accepting arbitrary OSM amenity/leisure values
**Why:** Predefined categories give users a simple vocabulary. Free-text would require users to know OSM tag conventions. The map is extensible — adding a new category is a one-line change.

### 8. Output formats: text and JSON (not just text)
**Chosen:** Both `--output text` and `--output json`
**Rejected:** Text-only, HTML-only
**Why:** Text is human-readable for ad-hoc use. JSON enables programmatic consumption (piping to jq, embedding in other tools). Both cost little to maintain.

### 9. Rate-limit sleep (not queuing)
**Chosen:** Explicit `time.sleep(1)` between geocoding calls
**Rejected:** Thread-based rate limiter, token bucket, asyncio
**Why:** We make exactly 2 geocoding calls. A simple sleep is the clearest, most testable approach. A full rate limiter is over-engineering for two requests.

### 10. Default radius 1 km (not configurable-only)
**Chosen:** Default 1000 m with `--radius` override
**Rejected:** Fixed radius, radius as positional argument
**Why:** 1 km is walkable and yields enough results in most urban areas. Making it configurable lets users adjust for rural areas or specific needs.

### 11. User-agent with contact info (not default)
**Chosen:** Custom user-agent "meethalf-extension/1.0 (contact@example.com)"
**Rejected:** Default geopy user-agent
**Why:** Nominatim requires a custom user-agent per their terms of service. A descriptive agent helps API maintainers contact us if needed.

### 12. Nominatim for reverse geocoding (not included in main output)
**Chosen:** Reverse geocode available but not called by default
**Rejected:** Always reverse-geocode the midpoint
**Why:** The midpoint is often in the middle of a road, river, or field — the reverse-geocoded address is rarely useful. It's available for programmatic use if needed.

### 13. No caching layer (not adding file/DB cache)
**Chosen:** No caching
**Rejected:** SQLite cache, file-based cache
**Why:** Caching adds complexity for marginal benefit. Nominatim geocoding is fast, and users typically call this on different addresses each time. If usage patterns change, caching can be added later.

### 14. Single-file module (not multi-file package)
**Chosen:** Single `meethalf.py`
**Rejected:** `meethalf/__init__.py`, `meethalf/geocode.py`, `meethalf/midpoint.py` etc.
**Why:** The utility is ~350 lines of logic. Splitting into multiple files adds import overhead and cognitive load without benefit. A single file is easy to read, install, and distribute.