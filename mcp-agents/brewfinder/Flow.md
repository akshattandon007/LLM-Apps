# Flow.md — brewfinder

## Architecture Overview

```
User/AI Agent
    │
    ▼
MCP Protocol (stdio transport)
    │
    ▼
┌───────────────────────────────────────┐
│           server.py                   │
│                                       │
│  server = Server("brewfinder")        │
│                                       │
│  list_tools()                         │
│    └─ returns 5 Tool definitions      │
│                                       │
│  call_tool(name, arguments)           │
│    ├─ find_breweries_by_city()        │
│    ├─ find_breweries_by_zip()         │
│    ├─ search_breweries()              │
│    ├─ get_brewery_by_id()             │
│    └─ find_breweries_near_coordinates │
│         └─ _filter_by_distance()      │
│              └─ _haversine()          │
│                                       │
│  All paths → _fetch(path, params)     │
│              └─ httpx.AsyncClient     │
│                                       │
│  _brewery_dicts_to_text()             │
│    └─ Brewery.from_dict()             │
│    └─ Brewery.summary()               │
└───────────────────────────────────────┘
                    │
                    ▼
    Open Brewery DB REST API
    api.openbrewerydb.org/v1
```

## Call Chains

### `find_breweries_by_city("Portland", "Oregon")`
```
call_tool("find_breweries_by_city", {city, state, limit})
  └─ _fetch("/breweries", {by_city: "Portland", by_state: "Oregon", per_page: 10})
  │     └─ GET https://api.openbrewerydb.org/v1/breweries?by_city=Portland&by_state=Oregon&per_page=10
  │     └─ httpx.AsyncClient.get() → JSON list
  └─ _brewery_dicts_to_text(breweries)
       └─ for each dict → Brewery.from_dict(d)
       └─ Brewery.summary() for each
       └─ formatted Markdown string
  └─ [TextContent(text=markdown)]
```

### `find_breweries_by_zip("10001")`
```
call_tool("find_breweries_by_zip", {postal_code, limit})
  └─ _fetch("/breweries", {by_postal: "10001", per_page: 10})
  └─ _brewery_dicts_to_text(breweries)
  └─ [TextContent(...)]
```

### `search_breweries("Stone Brewing")`
```
call_tool("search_breweries", {query, limit})
  └─ _fetch("/breweries", {by_name: "Stone Brewing", per_page: 10})
  └─ _brewery_dicts_to_text(breweries)
  └─ [TextContent(...)]
```

### `get_brewery_by_id("ef970757-...")`
```
call_tool("get_brewery_by_id", {brewery_id})
  └─ _fetch("/breweries/ef970757-...")  ← no params, single object
  └─ wraps in list → _brewery_dicts_to_text([data])
  └─ [TextContent(...)]
```

### `find_breweries_near_coordinates(32.71, -117.16, 25)`
```
call_tool("find_breweries_near_coordinates", {lat, lon, radius, limit})
  └─ _fetch("/breweries", {per_page: 200})  ← get a large batch
  └─ _filter_by_distance(breweries, lat, lon, radius)
  │    └─ for each brewery with valid coords:
  │         └─ _haversine(lat1, lon1, lat2, lon2) → miles
  │         └─ keep if distance ≤ radius
  └─ sort by distance (ascending)
  └─ _brewery_dicts_to_text(filtered[:limit])
  └─ [TextContent(...)]
```

## Data Flow

```
Open Brewery DB (JSON)
    │
    ▼
Brewery.from_dict(raw_dict)
    │  extracts: id, name, type, address, city, state,
    │            zip, country, phone, website, lat, lon
    │  type conversion: string → float for lat/lon
    ▼
Brewery dataclass instance
    │
    ▼
Brewery.summary()
    │  formats: name (bold), type, address, phone,
    │           website, OpenStreetMap link
    ▼
Markdown string
    │
    ▼
TextContent(type="text")
    │
    ▼
MCP response → AI Agent → User
```

## Module Dependency Graph

```
server.py (main)
  │
  ├── mcp (external) — Server, Tool, TextContent, stdio_server
  ├── httpx (external) — AsyncClient for HTTP
  ├── json (stdlib) — JSON parsing
  ├── re (stdlib) — unused (future-proofing)
  ├── dataclasses (stdlib) — Brewery dataclass
  ├── math (stdlib) — Haversine formula
  └── asyncio (stdlib) — async entrypoint
```

## Error Handling

```
API error (HTTP 4xx/5xx):
  call_tool → httpx.HTTPStatusError caught
  → [TextContent(text="API error: {status} — {body snippet}")]
  → User sees friendly error message

Network error (timeout, DNS):
  call_tool → httpx.RequestError caught by generic Exception
  → [TextContent(text="Error: {message}")]
  → User sees error description

No results:
  _brewery_dicts_to_text([])
  → "No breweries found matching your criteria."
```