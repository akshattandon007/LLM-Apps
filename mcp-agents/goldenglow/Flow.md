# Flow — Goldenglow

## Architecture Overview

```
┌──────────────┐     stdio      ┌──────────────────┐
│   MCP Host   │ ◄──────────► │  Goldenglow MCP   │
│  (Claude,     │              │  Server (Python)   │
│   Hermes...)  │              │                    │
└──────────────┘              └──────────────────┘
                                      │
                      ┌───────────────┼───────────────┐
                      │               │               │
               ┌──────▼──────┐ ┌──────▼──────┐ ┌──────▼──────┐
               │  Sunrise    │ │  Open-Meteo  │ │  Activity   │
               │  Sunset API │ │  Weather API │ │  Advice     │
               │ (zero-auth) │ │ (zero-auth)  │ │ (hardcoded) │
               └─────────────┘ └─────────────┘ └─────────────┘
```

## Module Dependency Graph

```
server.py (entry point)
├── main()
│   └── asyncio.run(_run())
│       └── stdio_server() → read_stream, write_stream
│           └── app.run(read_stream, write_stream, InitializationOptions)
│
├── app = Server("goldenglow")
│
├── @app.list_tools()
│   └── → [get_sun_times, get_weather, plan_outdoor_activity]
│
├── @app.call_tool()
│   ├── "get_sun_times" → get_sun_times(lat, lon, date)
│   ├── "get_weather"   → get_weather(lat, lon, days)
│   └── "plan_outdoor_activity" → get_outdoor_plan(lat, lon, date, activity)
│
├── @app.list_prompts()
│   └── → [plan_outing]
│
├── @app.get_prompt()
│   └── "plan_outing" → GetPromptResult(messages=[user prompt template])
│
├── get_sun_times(lat, lon, date)
│   ├── requests.get(SUNRISE_SUNSET_URL, params)
│   ├── parse_time() × 5 (sunrise, sunset, civil_twilight_begin/end, solar_noon)
│   ├── Golden hour calculation (morning: civil_twilight_begin → sunrise+1h)
│   │                                 (evening: sunset-1h → civil_twilight_end)
│   └── → dict with sunrise, sunset, twilight, golden_hour_morning/evening
│
├── get_weather(lat, lon, days)
│   ├── requests.get(OPEN_METEO_URL, params)
│   ├── WEATHER_CODES mapping (WMO → emoji description)
│   ├── parse_time() for sunrise/sunset per forecast day
│   └── → dict with forecasts[] (date, temp, precip, condition, UV)
│
├── get_outdoor_plan(lat, lon, date, activity)
│   ├── get_sun_times(lat, lon, date)
│   ├── get_weather(lat, lon, 1)
│   ├── ACTIVITY_ADVICE lookup
│   └── → combined plan dict
│
├── parse_time(time_str)
│   └── → "HH:MM" or "N/A"
│
└── Constants
    ├── WEATHER_CODES (dict: int → str)
    ├── ACTIVITY_ADVICE (dict: str → str)
    └── SUN_ALTITUDE_EXPLANATION (str)
```

## Call Chain for `plan_outdoor_activity("photography")`

```
user query
  └─▶ LLM calls plan_outdoor_activity(lat=51.5, lon=-0.13, activity="photography")
        └─▶ @app.call_tool("plan_outdoor_activity", args)
              └─▶ get_outdoor_plan(51.5, -0.13, "today", "photography")
                    ├─▶ get_sun_times(51.5, -0.13, "today")
                    │     └─▶ HTTP GET → api.sunrise-sunset.org
                    │     └─▶ parse_time() × 5
                    │     └─▶ golden hour calculation
                    │     └─▶ return {sunrise, sunset, golden_hour_morning, ...}
                    ├─▶ get_weather(51.5, -0.13, 1)
                    │     └─▶ HTTP GET → api.open-meteo.com
                    │     └─▶ map weather codes
                    │     └─▶ return {forecasts: [{temp, condition, UV, ...}]}
                    ├─▶ ACTIVITY_ADVICE["photography"]
                    └─▶ return {activity, advice, best_time, sun_times, weather}
              └─▶ json.dumps(result)
              └─▶ [TextContent(text=result_json)]
        └─▶ LLM formats response for user
```

## Data Flow

```
External API (Sunrise Sunset)         External API (Open-Meteo)
         │                                    │
         ▼                                    ▼
   ┌─────────────┐                    ┌──────────────┐
   │ Raw JSON    │                    │ Raw JSON     │
   │ {sunrise,   │                    │ {daily: {    │
   │  sunset,    │                    │   temp_max,  │
   │  twilight,  │                    │   precip,    │
   │  ...}       │                    │   uv_index,  │
   └──────┬──────┘                    │   ...}}      │
          │                           └──────┬───────┘
          ▼                                  ▼
   parse_time()                       WEATHER_CODES[...]
          │                                  │
          ▼                                  ▼
   Structured sun data               Structured weather data
          │                                  │
          └────────────┬─────────────────────┘
                       ▼
            get_outdoor_plan()
                       │
                       ▼
            Combined plan JSON
                       │
                       ▼
            MCP TextContent response
```
