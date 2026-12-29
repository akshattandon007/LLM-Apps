# Flow.md — Plant Pal

## Execution Trace

### Primary Path: CLI Diagnosis (default)

```
User runs: plantpal --plant "Monstera" --symptoms "yellow leaves" --location "London"
    │
    ├─ [CLI] cli.py:main()
    │   └─ build_parser() → argparse.Namespace
    │       args = {plant, symptoms, light, location, soil, watering, model, verbose}
    │
    ├─ [GEOCODE] geocode.py:resolve_location("London")
    │   │  Open-Meteo Geocoding API → GET https://geocoding-api.open-meteo.com/v1/search?name=London&count=3
    │   │  Returns: {lat: 51.5074, lon: -0.1278, name: "London", country: "United Kingdom", timezone: "Europe/London"}
    │   │
    │   └─ On failure → prints warning to stderr, sets lat_lon = None
    │
    ├─ [WEATHER] weather.py:get_weather(51.5074, -0.1278)
    │   │  Open-Meteo Forecast API → GET https://api.open-meteo.com/v1/forecast?latitude=51.51&longitude=-0.13&current=temperature_2m,...
    │   │  Returns: {temperature_c: 15.2, humidity_pct: 72, uv_index: 2.1, condition: "Overcast"}
    │   │
    │   └─ On failure → prints warning to stderr, weather = {}
    │
    ├─ [DIAGNOSE] diagnostic.py:diagnose(
    │   │   plant_name="Monstera",
    │   │   symptoms="yellow leaves",
    │   │   light_conditions="unknown",
    │   │   weather={temperature_c: 15.2, humidity_pct: 72, ...},
    │   │   soil="unknown",
    │   │   watering="unknown",
    │   │   model="deepseek/deepseek-v4-flash"
    │   │ )
    │   │
    │   │  diagnostic.py builds system_prompt (expert botanist role)
    │   │           + user_prompt (plant profile + weather context)
    │   │
    │   │  POST https://openrouter.ai/api/v1/chat/completions
    │   │  Headers: Authorization: Bearer ${OPENROUTER_API_KEY}
    │   │  Body: {model, messages: [system, user], temperature: 0.7, max_tokens: 2048}
    │   │
    │   │  Returns structured markdown:
    │   │    ## Diagnosis
    │   │    **Likely issue:** ...
    │   │    ## Symptoms Analysis
    │   │    ## Root Causes
    │   │    ## Treatment Plan
    │   │    ## Watering & Soil Advice
    │   │    ## Light & Environment
    │   │    ## Prognosis
    │   │
    │   └─ On failure → raises ValueError (printed by CLI, exits with code 1)
    │
    └─ [OUTPUT] print(result) → user sees full formatted diagnosis
        exit(0)
```

### Secondary Path: Quick Diagnosis (no location)

```
plantpal --plant "Snake Plant" --symptoms "brown tips"
    │
    ├─ lat_lon = None (no --location)
    ├─ weather = {} (no coordinates)
    └─ diagnose(..., weather={})
       │ LLM still generates diagnosis based on symptoms alone
       └─ Output includes general advice without local conditions
```

### Secondary Path: With All Details

```
plantpal -p "Fiddle Leaf Fig" -s "dropping leaves" -l "east window" \
         -c "New York" --soil "well-draining" --watering "once a week" -v
    │
    ├─ [VERBOSE] prints geocoding and weather debug info to stderr
    ├─ [GEOCODE] resolves "New York" → 40.7128, -74.0060
    ├─ [WEATHER] fetches NYC conditions
    └─ [DIAGNOSE] uses all context for precise diagnosis
```

## Module Dependency Graph

```
plantpal/
│
├── __init__.py          # Package marker, __version__
├── __main__.py          # python -m plantpal shim → cli.main()
├── cli.py               # Entry point
│   ├── uses geocode.resolve_location()     # [GEOCODE]
│   ├── uses weather.get_weather()          # [WEATHER]
│   └── uses diagnostic.diagnose()          # [DIAGNOSE]
│
├── geocode.py           # Location resolution
│   └── uses urllib.request (stdlib)
│
├── weather.py           # Weather data
│   ├── uses urllib.request (stdlib)
│   └── _wmo_condition() — internal helper
│
└── diagnostic.py        # LLM diagnosis
    └── uses urllib.request (stdlib)
         └── OPENROUTER_API_KEY from env
```

## Data Flow

```
User Input
    │
    ▼
┌─────────────┐     ┌─────────────────┐
│  cli.py     │────▶│ geocode.py      │──▶ Open-Meteo Geocoding API
│  argparse   │     │ resolve_location │◀── JSON {lat, lon, name, ...}
└──────┬──────┘     └─────────────────┘
       │
       │          ┌─────────────────┐
       ├─────────▶│ weather.py      │──▶ Open-Meteo Forecast API
       │          │ get_weather     │◀── JSON {temp, humidity, uv, ...}
       │          └─────────────────┘
       │
       │          ┌─────────────────────┐
       ├─────────▶│ diagnostic.py       │──▶ OpenRouter API
       │          │ diagnose            │◀── Markdown diagnosis
       │          └─────────────────────┘
       │
       ▼
┌─────────────┐
│  stdout     │  Formatted markdown diagnosis
└─────────────┘

External APIs (all free, no auth):
  ├─ Open-Meteo Geocoding  → geocode.py
  ├─ Open-Meteo Forecast   → weather.py
  └─ OpenRouter (LLM)      → diagnostic.py (needs OPENROUTER_API_KEY env var)
```

## Key Design Properties

1. **Graceful degradation**: Every external API call is wrapped in try/except. If geocoding fails, weather is skipped. If weather fails, diagnosis proceeds without it.
2. **Zero pip dependencies**: The entire tool uses only Python stdlib modules. Install with `pip install plantpal` or just copy the directory.
3. **Single responsibility**: Each module does exactly one thing. The CLI orchestrates, never transforms data. The diagnostic module is the only one that talks to the LLM.
4. **Testable**: All external APIs are mocked in tests via `unittest.mock`. No network access required for test suite.
5. **Composable**: Import `plantpal.weather.get_weather(lat, lon)` in any other project for free weather data.
