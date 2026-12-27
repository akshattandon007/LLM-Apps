"""NOAA Tide Station database — curated coastal locations with their station IDs.
Station IDs from NOAA CO-OPS (https://tidesandcurrents.noaa.gov/).
"""

TIDE_STATIONS = {
    # --- Northeast ---
    "boston": {
        "name": "Boston, MA",
        "id": "8443970",
        "state": "MA",
        "region": "Northeast",
    },
    "portland_me": {
        "name": "Portland, ME",
        "id": "8418150",
        "state": "ME",
        "region": "Northeast",
    },
    "portsmouth_nh": {
        "name": "Portsmouth, NH",
        "id": "8423898",
        "state": "NH",
        "region": "Northeast",
    },
    "providence": {
        "name": "Providence, RI",
        "id": "8454000",
        "state": "RI",
        "region": "Northeast",
    },
    "new_london": {
        "name": "New London, CT",
        "id": "8461490",
        "state": "CT",
        "region": "Northeast",
    },
    "newport_ri": {
        "name": "Newport, RI",
        "id": "8452660",
        "state": "RI",
        "region": "Northeast",
    },
    "woods_hole": {
        "name": "Woods Hole, MA",
        "id": "8447930",
        "state": "MA",
        "region": "Northeast",
    },
    "nantucket": {
        "name": "Nantucket, MA",
        "id": "8449130",
        "state": "MA",
        "region": "Northeast",
    },
    # --- Mid-Atlantic ---
    "new_york": {
        "name": "The Battery, NY",
        "id": "8518750",
        "state": "NY",
        "region": "Mid-Atlantic",
    },
    "montauk": {
        "name": "Montauk, NY",
        "id": "8510560",
        "state": "NY",
        "region": "Mid-Atlantic",
    },
    "atlantic_city": {
        "name": "Atlantic City, NJ",
        "id": "8534720",
        "state": "NJ",
        "region": "Mid-Atlantic",
    },
    "cape_may": {
        "name": "Cape May, NJ",
        "id": "8536110",
        "state": "NJ",
        "region": "Mid-Atlantic",
    },
    "philadelphia": {
        "name": "Philadelphia, PA",
        "id": "8545240",
        "state": "PA",
        "region": "Mid-Atlantic",
    },
    "baltimore": {
        "name": "Baltimore, MD",
        "id": "8574680",
        "state": "MD",
        "region": "Mid-Atlantic",
    },
    "annapolis": {
        "name": "Annapolis, MD",
        "id": "8575512",
        "state": "MD",
        "region": "Mid-Atlantic",
    },
    "washington_dc": {
        "name": "Washington, DC",
        "id": "8594900",
        "state": "DC",
        "region": "Mid-Atlantic",
    },
    "norfolk": {
        "name": "Norfolk, VA",
        "id": "8638610",
        "state": "VA",
        "region": "Mid-Atlantic",
    },
    "virginia_beach": {
        "name": "Virginia Beach, VA",
        "id": "8638863",
        "state": "VA",
        "region": "Mid-Atlantic",
    },
    # --- Southeast ---
    "charleston": {
        "name": "Charleston, SC",
        "id": "8665530",
        "state": "SC",
        "region": "Southeast",
    },
    "savannah": {
        "name": "Savannah, GA",
        "id": "8670870",
        "state": "GA",
        "region": "Southeast",
    },
    "jacksonville": {
        "name": "Jacksonville, FL",
        "id": "8720218",
        "state": "FL",
        "region": "Southeast",
    },
    "daytona_beach": {
        "name": "Daytona Beach, FL",
        "id": "8721120",
        "state": "FL",
        "region": "Southeast",
    },
    "canaveral": {
        "name": "Cape Canaveral, FL",
        "id": "8721604",
        "state": "FL",
        "region": "Southeast",
    },
    "west_palm_beach": {
        "name": "West Palm Beach, FL",
        "id": "8722588",
        "state": "FL",
        "region": "Southeast",
    },
    "miami": {
        "name": "Miami, FL",
        "id": "8723214",
        "state": "FL",
        "region": "Southeast",
    },
    "key_west": {
        "name": "Key West, FL",
        "id": "8724580",
        "state": "FL",
        "region": "Southeast",
    },
    "naples": {
        "name": "Naples, FL",
        "id": "8725110",
        "state": "FL",
        "region": "Southeast",
    },
    "tampa": {
        "name": "Tampa, FL",
        "id": "8726667",
        "state": "FL",
        "region": "Southeast",
    },
    "panama_city": {
        "name": "Panama City, FL",
        "id": "8729108",
        "state": "FL",
        "region": "Southeast",
    },
    "pensacola": {
        "name": "Pensacola, FL",
        "id": "8729840",
        "state": "FL",
        "region": "Southeast",
    },
    # --- Gulf Coast ---
    "mobile": {
        "name": "Mobile, AL",
        "id": "8736897",
        "state": "AL",
        "region": "Gulf Coast",
    },
    "biloxi": {
        "name": "Biloxi, MS",
        "id": "8747437",
        "state": "MS",
        "region": "Gulf Coast",
    },
    "new_orleans": {
        "name": "New Orleans, LA",
        "id": "8761724",
        "state": "LA",
        "region": "Gulf Coast",
    },
    "grand_isle": {
        "name": "Grand Isle, LA",
        "id": "8761724",
        "state": "LA",
        "region": "Gulf Coast",
    },
    "galveston": {
        "name": "Galveston, TX",
        "id": "8771341",
        "state": "TX",
        "region": "Gulf Coast",
    },
    "houston": {
        "name": "Houston, TX",
        "id": "8770613",
        "state": "TX",
        "region": "Gulf Coast",
    },
    "corpus_christi": {
        "name": "Corpus Christi, TX",
        "id": "8775870",
        "state": "TX",
        "region": "Gulf Coast",
    },
    "south_padre": {
        "name": "South Padre Island, TX",
        "id": "8779748",
        "state": "TX",
        "region": "Gulf Coast",
    },
    # --- West Coast ---
    "san_diego": {
        "name": "San Diego, CA",
        "id": "9410170",
        "state": "CA",
        "region": "West Coast",
    },
    "la_jolla": {
        "name": "La Jolla, CA",
        "id": "9410230",
        "state": "CA",
        "region": "West Coast",
    },
    "newport_beach": {
        "name": "Newport Beach, CA",
        "id": "9410580",
        "state": "CA",
        "region": "West Coast",
    },
    "los_angeles": {
        "name": "Los Angeles, CA",
        "id": "9410660",
        "state": "CA",
        "region": "West Coast",
    },
    "santa_monica": {
        "name": "Santa Monica, CA",
        "id": "9410840",
        "state": "CA",
        "region": "West Coast",
    },
    "ventura": {
        "name": "Ventura, CA",
        "id": "9411340",
        "state": "CA",
        "region": "West Coast",
    },
    "santa_barbara": {
        "name": "Santa Barbara, CA",
        "id": "9411340",
        "state": "CA",
        "region": "West Coast",
    },
    "morro_bay": {
        "name": "Morro Bay, CA",
        "id": "9412118",
        "state": "CA",
        "region": "West Coast",
    },
    "monterey": {
        "name": "Monterey, CA",
        "id": "9413450",
        "state": "CA",
        "region": "West Coast",
    },
    "san_francisco": {
        "name": "San Francisco, CA",
        "id": "9414290",
        "state": "CA",
        "region": "West Coast",
    },
    "sausalito": {
        "name": "Sausalito, CA",
        "id": "9414575",
        "state": "CA",
        "region": "West Coast",
    },
    "half_moon_bay": {
        "name": "Half Moon Bay, CA",
        "id": "9414575",
        "state": "CA",
        "region": "West Coast",
    },
    "santa_cruz": {
        "name": "Santa Cruz, CA",
        "id": "9414750",
        "state": "CA",
        "region": "West Coast",
    },
    "eureka": {
        "name": "Eureka, CA",
        "id": "9418767",
        "state": "CA",
        "region": "West Coast",
    },
    "crescent_city": {
        "name": "Crescent City, CA",
        "id": "9419750",
        "state": "CA",
        "region": "West Coast",
    },
    "astoria": {
        "name": "Astoria, OR",
        "id": "9439040",
        "state": "OR",
        "region": "West Coast",
    },
    "portland_or": {
        "name": "Portland, OR",
        "id": "9439098",
        "state": "OR",
        "region": "West Coast",
    },
    "newport_or": {
        "name": "Newport, OR",
        "id": "9435380",
        "state": "OR",
        "region": "West Coast",
    },
    "coos_bay": {
        "name": "Coos Bay, OR",
        "id": "9432780",
        "state": "OR",
        "region": "West Coast",
    },
    "seattle": {
        "name": "Seattle, WA",
        "id": "9447130",
        "state": "WA",
        "region": "West Coast",
    },
    "tacoma": {
        "name": "Tacoma, WA",
        "id": "9446482",
        "state": "WA",
        "region": "West Coast",
    },
    "port_angeles": {
        "name": "Port Angeles, WA",
        "id": "9444090",
        "state": "WA",
        "region": "West Coast",
    },
    # --- Alaska ---
    "anchorage": {
        "name": "Anchorage, AK",
        "id": "9455920",
        "state": "AK",
        "region": "Alaska",
    },
    "juneau": {
        "name": "Juneau, AK",
        "id": "9452210",
        "state": "AK",
        "region": "Alaska",
    },
    "kodiak": {
        "name": "Kodiak, AK",
        "id": "9457292",
        "state": "AK",
        "region": "Alaska",
    },
    "dutch_harbor": {
        "name": "Dutch Harbor, AK",
        "id": "9463502",
        "state": "AK",
        "region": "Alaska",
    },
    # --- Hawaii ---
    "honolulu": {
        "name": "Honolulu, HI",
        "id": "1612340",
        "state": "HI",
        "region": "Hawaii",
    },
    "hilo": {"name": "Hilo, HI", "id": "1617760", "state": "HI", "region": "Hawaii"},
    "kawai_hae": {
        "name": "Kawaihae, HI",
        "id": "1615683",
        "state": "HI",
        "region": "Hawaii",
    },
    "lahaina": {
        "name": "Lahaina, HI",
        "id": "1615683",
        "state": "HI",
        "region": "Hawaii",
    },
    # --- US Territories ---
    "san_juan": {
        "name": "San Juan, PR",
        "id": "9755371",
        "state": "PR",
        "region": "Caribbean",
    },
    "charlotte_amalie": {
        "name": "Charlotte Amalie, VI",
        "id": "9751639",
        "state": "VI",
        "region": "Caribbean",
    },
    "guam": {"name": "Guam", "id": "1630000", "state": "GU", "region": "Pacific"},
}

# Index by station ID for reverse lookups
STATIONS_BY_ID = {v["id"]: (k, v) for k, v in TIDE_STATIONS.items()}

# Index by region
STATIONS_BY_REGION = {}
for key, info in TIDE_STATIONS.items():
    region = info["region"]
    if region not in STATIONS_BY_REGION:
        STATIONS_BY_REGION[region] = []
    STATIONS_BY_REGION[region].append(key)


def get_station(station_key: str) -> dict | None:
    """Look up a station by key name (case-insensitive)."""
    station_key = station_key.lower().replace(" ", "_").replace("-", "_")
    if station_key in TIDE_STATIONS:
        return {"key": station_key, **TIDE_STATIONS[station_key]}
    return None


def search_stations(query: str) -> list[dict]:
    """Search stations by name, city, or region."""
    q = query.lower()
    results = []
    for key, info in TIDE_STATIONS.items():
        if (
            q in key
            or q in info["name"].lower()
            or q in info["region"].lower()
            or q in info["state"].lower()
        ):
            results.append({"key": key, **info})
    return results


def list_regions() -> list[str]:
    """List all available regions."""
    return sorted(STATIONS_BY_REGION.keys())


def list_stations_by_region(region: str) -> list[dict]:
    """List all stations in a region."""
    region = region.title()
    if region not in STATIONS_BY_REGION:
        return []
    return [{"key": k, **TIDE_STATIONS[k]} for k in STATIONS_BY_REGION[region]]
