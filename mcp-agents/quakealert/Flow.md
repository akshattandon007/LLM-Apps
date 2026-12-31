# Flow Document — QuakeAlert MCP

## Execution Overview

QuakeAlert is an MCP server that runs via stdio transport. An LLM host (e.g. Claude Desktop, Hermes) spawns the server process and communicates via JSON-RPC messages over stdin/stdout. The server registers 7 tools, each of which queries the USGS Earthquake API and returns formatted Markdown.

---

## Entry Point

```
server.py (if __name__ == "__main__")
  └─ mcp.run(transport="stdio")
       └─ FastMCP stdio transport loop
            ├─ Receives JSON-RPC "tools/list" → returns tool schemas
            ├─ Receives JSON-RPC "tools/call" → dispatches to the matching @mcp.tool() function
            └─ Sends JSON-RPC "tools/call" result → formatted Markdown text
```

---

## Tool Call Chains

### 1. `nearby_quakes(location, radius_km, min_magnitude, days, limit)`

```
nearby_quakes()
  ├─ _resolve_location(location)
  │    ├─ Try parse as "lat,lon" float pair
  │    ├─ Lookup in FALLBACK_COORDS dict (known cities)
  │    ├─ Open-Meteo Geocoding API (HTTP GET) → lat/lon
  │    └─ Return default (34.05, -118.25) if all fail
  │
  └─ get_client().recent_quakes(lat, lon, radius, min_mag, days, limit)
       └─ USGSClient.recent_quakes()
            ├─ Calculate start_time = now - days
            └─ USGSClient.query(lat, lon, radius, min_mag, start, limit, order_by="magnitude")
                 └─ httpx.Client.get("https://earthquake.usgs.gov/fdsnws/event/1/query", params={...})
                      ├─ 200 OK → parse GeoJSON FeatureCollection
                      │    └─ EarthquakeEvent.from_geojson(feature) for each feature
                      │         ├─ Extract properties: mag, place, time, felt, tsunami, alert, etc.
                      │         ├─ Extract geometry: coordinates[0]=lon, [1]=lat, [2]=depth
                      │         └─ Return EarthquakeEvent dataclass
                      └─ Error → raise for caller to handle
```

**Output:** Formatted list with emoji magnitude indicators, location, depth, time.

---

### 2. `quake_details(event_id)`

```
quake_details()
  └─ get_client().get_event(event_id)
       └─ httpx.Client.get(".../query?eventid=...&format=geojson")
            ├─ 200 with features → EarthquakeEvent.from_geojson()
            ├─ 404 → return None
            └─ Other error → raise
```

**Output:** Detailed event info including alert level, felt reports, CDI/MMI intensity, significance, timeline, and "Did You Feel It?" link.

---

### 3. `significant_quakes(days, limit)`

```
significant_quakes()
  └─ get_client().significant_quakes(days)
       └─ USGSClient.recent_quakes(min_magnitude=4.5, days, limit=50)
            └─ (same chain as nearby_quakes, but global — no lat/lon filter)
```

**Output:** List of M4.5+ events worldwide, sorted by magnitude.

---

### 4. `quake_stats(location, radius_km, days, min_magnitude)`

```
quake_stats()
  ├─ _resolve_location(location) — only if location provided
  └─ get_client().recent_quakes(...)
       └─ (same API chain, limit=20000 for comprehensive stats)
  └─ _format_stats(events, region_desc)
       ├─ Compute min/max/avg magnitude
       ├─ Count tsunami warnings
       └─ Find largest event → _event_to_text(largest, detailed=True)
```

**Output:** Summary block with total events, magnitude range, average, tsunami count, largest event details.

---

### 5. `quake_safety_tips(topic)`

```
quake_safety_tips()
  └─ get_tips(topic)  [from safety.py]
       ├─ topic=None → All sections (before, during_indoors, during_outdoors, after, mythbusters)
       └─ topic="before" → Section only
            └─ Return SAFETY_TIPS[topic] as formatted Markdown
```

**Output:** Curated safety guidance with emoji headers. **No API calls** — content is bundled in `safety.py`.

---

### 6. `tsunami_risk(days, min_magnitude)`

```
tsunami_risk()
  └─ get_client().recent_quakes(min_magnitude=6.0, days, limit=200)
       └─ (same API chain)
  └─ Filter events where event.tsunami_warning == True
  └─ If found → list events with tsunami warnings + safety message
  └─ If not found → "No tsunami warnings" message
```

**Output:** Tsunami risk assessment with specific events or all-clear.

---

### 7. `list_supported_locations(query)`

```
list_supported_locations()
  └─ Filter FALLBACK_COORDS dict by query string (case-insensitive)
  └─ Return formatted table of matching cities with coordinates
```

**Output:** City list. **No API calls.**

---

## Module Dependency Graph

```
server.py
  ├── safety.py              (static safety content — no dependencies)
  │     └── (no imports beyond stdlib)
  │
  ├── usgs_client.py         (USGS API client)
  │     ├── httpx             (HTTP client)
  │     └── dataclasses       (data models)
  │
  └── mcp.server.fastmcp     (MCP framework)
        ├── mcp.types         (Tool, TextContent schemas)
        └── mcp.server.stdio  (stdio transport)
```

```
tests/test_server.py
  ├── usgs_client.py          (client tests)
  ├── server.py               (tool function tests)
  │     └── (patches get_client to return MagicMock)
  └── safety.py               (safety content tests)
```

---

## Data Flow Diagram

```
User (via LLM)
  │
  ▼
LLM Host (Claude Desktop / Hermes)
  │  JSON-RPC over stdin/stdout
  ▼
┌─────────────────────────────────────┐
│        QuakeAlert MCP Server         │
│                                      │
│  FastMCP stdio loop                  │
│    │                                 │
│    ├── tools/list → returns schemas  │
│    │                                 │
│    └── tools/call                    │
│         │                            │
│         ▼                            │
│    @mcp.tool() function              │
│         │                            │
│         ├── _resolve_location()      │
│         │    ├── Lat/Lon parse       │
│         │    ├── City dict lookup    │
│         │    └── Open-Meteo API      │
│         │                            │
│         ├── get_client().query()     │
│         │    └── httpx GET           │
│         │         └── USGS API       │
│         │              └── GeoJSON   │
│         │                   └── Parse│
│         │                        └──│
│         ├── _event_to_text()         │
│         │    └── Markdown formatting │
│         │                            │
│         └── Return TextContent       │
│              │                       │
└──────────────┼───────────────────────┘
               ▼
        User sees formatted response
```

---

## Key Execution Paths

| Path | API Calls | Description |
|------|-----------|-------------|
| `nearby_quakes` | 1 USGS + optional 1 geocoding | Find quakes near a location |
| `quake_details` | 1 USGS | Detailed info on specific event |
| `significant_quakes` | 1 USGS | Global significant events |
| `quake_stats` | 1 USGS (+ optional 1 geocoding) | Statistical summary |
| `quake_safety_tips` | 0 | Bundled safety content |
| `tsunami_risk` | 1 USGS | Tsunami warning check |
| `list_supported_locations` | 0 | Built-in city list |

All USGS queries go through: `USGSClient.query()` → `httpx.Client.get()` → `EarthquakeEvent.from_geojson()`.
