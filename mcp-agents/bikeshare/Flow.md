# Flow — BikeShare MCP Server

## Module Dependency Graph

```
__main__.py         # Entry point: python3 -m bikeshare
    └─ main()
        └─ bikeshare/__init__.py  # FastMCP server, tool definitions
            ├─ bikeshare/systems.py  # Curated city list (CITIES dict)
            ├─ bikeshare/gbfs.py     # GBFS API client
            │   ├─ fetch_city_stations()    # Main: discover -> fetch -> merge
            │   ├─ _fetch_json()            # HTTP GET helper
            │   ├─ _extract_feeds()         # Parse gbfs.json discovery response
            │   └─ _extract_stations()      # Parse station data (v1/v2 compat)
            └─ httpx (external)             # Async HTTP client
```

## Function-Level Call Chains

### Tool: `list_cities`
```
list_cities()
  └─ Iterates systems.CITIES (dict constant)
  └─ Returns formatted Markdown string
```
**No network calls.** Pure formatting from static data.

### Tool: `get_city_stations(city_name)`
```
get_city_stations("New York City")
  ├─ _resolve_city("New York City")
  │   └─ systems.CITIES["new_york_city"] -> {"name","country","system_name","gbfs_url"}
  ├─ gbfs.fetch_city_stations(gbfs_url)
  │   ├─ httpx.AsyncClient()           # Create HTTP session
  │   ├─ _fetch_json(gbfs_url)         # GET https://gbfs.citibikenyc.com/gbfs/gbfs.json
  │   │   └─ Returns gbfs.json payload
  │   ├─ _extract_feeds(gbfs_data)     # Parse to: {"station_information": url, "station_status": url, ...}
  │   ├─ _fetch_json(station_info_url) # GET station_information.json (parallel)
  │   ├─ _fetch_json(station_status_url) # GET station_status.json (parallel)
  │   ├─ _extract_stations(info_data)  # Parse station list from station_information
  │   ├─ _extract_stations(status_data) # Parse from station_status
  │   └─ Merge by station_id           # Combine static + dynamic fields
  └─ Format results into Markdown (emoji status, counts per station)
```

### Tool: `find_nearby(city_name, lat, lon, radius_km)`
```
find_nearby("Chicago", 41.8827, -87.6233, 1.0)
  ├─ _resolve_city("Chicago")
  ├─ gbfs.fetch_city_stations(gbfs_url)  # Same as above
  ├─ _haversine_km(lat, lon, station.lat, station.lon) per station
  │   └─ Pure math: sin/cos/atan2 -> km distance
  ├─ Filter stations where distance <= radius_km
  ├─ Sort by distance ascending
  └─ Format results with distances and availability
```

### Tool: `get_station_details(city_name, station_id)`
```
get_station_details("London", "london-station-42")
  ├─ _resolve_city("London")
  ├─ gbfs.fetch_city_stations(gbfs_url)  # Same as above
  ├─ Find station by ID in merged list
  └─ Format detailed view (capacity, renting status, address, e-bikes)
```

### Helper: `_resolve_city(query)`
```
_resolve_city("new york")
  └─ Exact match on key/name failed?
  └─ Partial match: "new york" in "new_york_city" or "New York City"? Yes.
  └─ Return systems.CITIES["new_york_city"]
```

### GBFS: `_extract_feeds(gbfs_data)`
```
_extract_feeds(gbfs_json)
  ├─ Check data.feeds exists?          # GBFS v1.0 format
  │   └─ Yes: iterate feeds list -> {name: url}
  └─ Check data.{lang}.feeds?          # GBFS v2.0+ format
      └─ Yes: iterate first found lang
```

### GBFS: `_extract_stations(data)`
```
_extract_stations(station_data)
  ├─ Check data.stations exists?       # Traditional format
  │   └─ Yes: return stations list
  └─ Check data.{lang}.stations?       # v2.0+ format
      └─ Yes: return that list
```

## Data Flow

```
User query
    │
    ▼
MCP Tool (FastMCP decorator)
    │
    ├─ _resolve_city() ───► systems.CITIES
    │                              │
    │                              ▼
    │                     GBFS URL (e.g., https://gbfs.citibikenyc.com/gbfs/gbfs.json)
    │
    ▼
gbfs.fetch_city_stations(url)
    │
    ├─ GET /gbfs.json ─────► GBFS Feed Discovery
    │                              │
    │                              ▼
    │                     {"feeds": [{"name":"station_information","url":"..."}, ...]}
    │
    ├─ GET /station_information.json ──► Station static data (name, lat, lon, capacity)
    │
    ├─ GET /station_status.json ───────► Real-time data (bikes, e-bikes, docks)
    │
    ▼
Merge by station_id
    │
    ▼
List[{
    station_id, name, lat, lon, capacity,
    num_bikes_available, num_ebikes_available,
    num_docks_available, is_renting, ...
}]
    │
    ▼
Format Markdown with emoji indicators
    │
    ▼
Return to MCP client (the AI agent)
    │
    ▼
User sees natural language response
```

## Edge Cases Handled

| Case | Where | Behavior |
|------|-------|----------|
| City not found | `_resolve_city()` | Returns None → `_city_not_found()` suggests alternatives + `list_cities` |
| GBFS server down | `_fetch_json()` | httpx raises -> caught in tool -> returns user-friendly error |
| Missing station status feeds | `fetch_city_stations()` | ValueError with available feed names listed |
| Station missing lat/lon | `find_nearby()` | Skipped in distance calculation, not reported |
| Station with no availability data | All tools | Shows "No real-time data" instead of zeros |
| Radius out of range (0.1-10 km) | `find_nearby()` | Clamped with min/max |
| Partial city name match | `_resolve_city()` | Returns first partial match (substring) |
| No stations within radius | `find_nearby()` | Reports "No stations within X km" with coordinates