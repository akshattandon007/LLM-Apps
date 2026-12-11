# Flow — AirCheck MCP Server Execution Flow

## Module Dependency Graph

```
__main__.py
   └── main() ──→ __init__.py::main()
                        │
                        ├── mcp.run("stdio")  ←── FastMCP entry point
                        │
                        ├── @mcp.tool("get_current_air_quality")
                        │       └── client.fetch_air_quality(lat, lon)
                        │               └── httpx.AsyncClient.get(BASE_URL + params)
                        │                   └── Open-Meteo API → JSON
                        │                           │
                        │                           └── _aqi_category(us_aqi)
                        │                           └── _eu_aqi_category(eu_aqi)
                        │                           └── _pm25_level(pm25)
                        │                           └── _pm10_level(pm10)
                        │                           └── _health_advisory(us_aqi)
                        │
                        ├── @mcp.tool("get_air_quality_forecast")
                        │       └── client.fetch_air_quality_forecast(lat, lon)
                        │               └── httpx.AsyncClient.get(BASE_URL + daily params)
                        │                   └── Open-Meteo API → JSON
                        │                           │
                        │                           └── _format_day(iso_date)
                        │                           └── _aqi_category(us_aqi)
                        │
                        └── @mcp.tool("check_activity_safety")
                                └── client.fetch_air_quality(lat, lon)
                                        └── httpx.AsyncClient.get(BASE_URL + params)
                                            └── Open-Meteo API → JSON
                                                    │
                                                    └── _activity_recommendation(us_aqi, activity)
                                                    └── _aqi_category(us_aqi)
```

## Function-Level Call Chains

### 1. Current Air Quality Check (`get_current_air_quality`)

```
user: latitude, longitude, [location_name]
  │
  ▼
get_current_air_quality(lat, lon, name)
  │
  ├── client.fetch_air_quality(lat, lon)
  │     │
  │     ├── httpx.AsyncClient(timeout=15)
  │     │   .get("https://air-quality-api.open-meteo.com/v1/air-quality",
  │     │        params={"latitude": lat, "longitude": lon,
  │     │                "current": "european_aqi,us_aqi,pm2_5,pm10,..."})
  │     │
  │     └── returns {"current": {"us_aqi": 42, "pm2_5": 8.5, ...}}
  │
  ├── Extract: us_aqi, eu_aqi, pm25, pm10, ozone, no2, co, so2
  │
  ├── _aqi_category(us_aqi)    → "✅ Good" / "⚠️ Moderate" / ...
  ├── _eu_aqi_category(eu_aqi) → "Very Low" / "Low" / ...
  ├── _pm25_level(pm25)        → "✅ Excellent" / "⚠️ Fair" / ...
  ├── _pm10_level(pm10)        → "✅ Excellent" / "⚠️ Fair" / ...
  │
  └── _health_advisory(us_aqi) → plain-English health advice
        │
        └── Returns formatted report string
```

### 2. Air Quality Forecast (`get_air_quality_forecast`)

```
user: latitude, longitude, [location_name]
  │
  ▼
get_air_quality_forecast(lat, lon, name)
  │
  ├── client.fetch_air_quality_forecast(lat, lon)
  │     │
  │     ├── httpx.AsyncClient(timeout=15)
  │     │   .get("https://air-quality-api.open-meteo.com/v1/air-quality",
  │     │        params={"latitude": lat, "longitude": lon,
  │     │                "daily": "us_aqi,european_aqi,pm2_5,pm10"})
  │     │
  │     └── returns {"daily": {"time": [...], "us_aqi": [...], ...}}
  │
  ├── For each day index:
  │     ├── _format_day(iso_date)  → "Today" / "Tomorrow" / "Thursday, Dec 14"
  │     ├── _aqi_category(us_aqi)  → category label
  │     └── Format: US AQI, EU AQI, PM2.5 max, PM10 max
  │
  └── Returns formatted multi-day forecast
```

### 3. Activity Safety Check (`check_activity_safety`)

```
user: latitude, longitude, activity_type
  │
  ▼
check_activity_safety(lat, lon, activity)
  │
  ├── client.fetch_air_quality(lat, lon)  (same as #1)
  │
  ├── Extract us_aqi from current data
  │
  ├── Map activity string to display label
  │   (walking→🚶, running→🏃, cycling→🚴, etc.)
  │
  ├── _aqi_category(us_aqi)         → category label
  │
  └── _activity_recommendation(us_aqi, activity)
        │
        ├── Check activity type & AQI range
        ├── → verdict: "✅ Safe" | "⚠️ Avoid" | "🔴 Avoid" | "☠️ Do Not Go Out"
        └── → detail: context-specific safety guidance
```

### 4. MCP Server Lifecycle

```
python -m aircheck
  │
  ▼
__main__.py::main()
  │
  ▼
__init__.py::main()
  │
  ├── FastMCP(name="AirCheck MCP Server", ...)
  │     ├── Decorates 3 async functions as @mcp.tool()
  │     └── Registers tools with MCP protocol
  │
  └── mcp.run(transport="stdio")
        │
        ├── Reads JSON-RPC requests from stdin
        ├── Routes to tool handlers
        ├── Returns JSON-RPC responses on stdout
        └── Supports: tools/list, tools/call, initialize
```

## Data Flow Diagram

```
User/MCP Client                    AirCheck Server                    Open-Meteo API
     │                                    │                                │
     │── tools/list ─────────────────────►│                                │
     │◄── [3 tools listed] ───────────────│                                │
     │                                    │                                │
     │── tools/call(get_current_air_quality, {lat, lon}) ──►│             │
     │                                    │── GET /v1/air-quality ────────►│
     │                                    │    ?current=us_aqi,...         │
     │                                    │◄── JSON response ─────────────│
     │                                    │                                │
     │                                    ├── _health_advisory(us_aqi)    │
     │                                    │                                │
     │◄── formatted report ───────────────│                                │
     │                                    │                                │
     │── tools/call(get_air_quality_forecast, {lat, lon}) ──►│             │
     │                                    │── GET /v1/air-quality ────────►│
     │                                    │    ?daily=us_aqi,...           │
     │                                    │◄── JSON response ─────────────│
     │                                    │                                │
     │                                    ├── _format_day() per entry     │
     │                                    │                                │
     │◄── forecast report ────────────────│                                │
     │                                    │                                │
     │── tools/call(check_activity_safety, {lat, lon, activity}) ──►│     │
     │                                    │── GET /v1/air-quality ────────►│
     │                                    │◄── JSON response ─────────────│
     │                                    │                                │
     │                                    ├── _activity_recommendation()  │
     │                                    │                                │
     │◄── safety recommendation ──────────│                                │
```

## Key Design Points

1. **No API key needed** — Open-Meteo AQ API is free and open, no registration required.
2. **Async throughout** — All HTTP calls use `httpx.AsyncClient`; FastMCP runs the event loop.
3. **Stateless** — No persistent state; each call fetches fresh data from the API.
4. **Single API dependency** — Everything hinges on `air-quality-api.open-meteo.com`. If it's down, all three tools return error messages.
5. **All formatting happens server-side** — The MCP returns fully formatted markdown; the client just renders it.