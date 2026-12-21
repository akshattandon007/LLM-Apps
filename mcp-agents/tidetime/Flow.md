# Flow.md — TideTime Execution Flow

## Module Dependency Graph

```
server.py  ──→  tide_api.py  ──→  httpx (NOAA API)
     │
     └──→  stations.py (local data)
```

## Function-Level Call Chains

### `get_tides(location, date_str, days, units)` → formatted string
```
get_tides()
  ├── get_station(location)  ← stations.py
  │     └── normalize key (lower, replace spaces/underscores)
  │     └── lookup in TIDE_STATIONS dict
  ├── [if not found] search_stations(query)  ← stations.py
  │     └── case-insensitive match on name, state, region
  ├── _format_date(date_str)  ← local helper
  ├── fetch_tide_predictions(station_id, begin_date, end_date, datum, units, tz, interval)  ← tide_api.py
  │     └── httpx.AsyncClient.get(BASE_URL, params=...)
  │     └── return data["predictions"]
  ├── summarize_tide_day(predictions)  ← tide_api.py
  │     └── group by H/L, compute count and range
  └── format output string with headers, tides, range
```

### `search_locations(query)` → formatted list
```
search_locations(query)
  └── search_stations(query)  ← stations.py
        └── case-insensitive substring match
        └── return matched stations with name, key, id, region
```

### `list_stations(region)` → formatted list
```
list_stations(region)
  ├── [with region] list_stations_by_region(region)  ← stations.py
  │     └── lookup in STATIONS_BY_REGION dict
  ├── [without region] list_regions()  ← stations.py
  │     └── return sorted region names
  └── format output
```

### `current_water_level(location, units)` → formatted reading
```
current_water_level(location, units)
  ├── get_station(location)  ← stations.py
  ├── fetch_current_water_level(station_id, datum, units, tz)  ← tide_api.py
  │     └── httpx.AsyncClient.get(BASE_URL, params={..., "date": "latest"})
  │     └── return last data point
  └── format output string
```

## External API Call Flow

```
User Query
    │
    ▼
FastMCP Server (server.py)
    │
    ├── Local data lookup (stations.py) — no network
    │
    └── NOAA API call (tide_api.py)
          │
          └── GET https://api.tidesandcurrents.noaa.gov/api/prod/datagetter
                params: station, product=predictions, datum=MLLW,
                        units, time_zone, format=json, interval=hilo,
                        begin_date, end_date
                │
                ▼
              JSON response → parsed predictions list
```

## Data Flow Per Request

1. User calls tool with location string + optional date
2. `stations.py` resolves location → NOAA station ID (local, fast)
3. `tide_api.py` builds NOAA API URL with correct params
4. httpx GET request to NOAA (async, ~1-2s)
5. Parse JSON response into list of tide predictions
6. `summarize_tide_day()` computes counts, range
7. Format everything into a readable Markdown string
8. Return string to user via MCP

## Test Coverage

```
tests/
├── test_stations.py    — station lookup, search, regions, data integrity
└── test_tide_api.py    — formatting, summarization, edge cases
```
