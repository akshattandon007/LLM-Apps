# Flow.md — What2Wear Execution Trace

## Overview
What2Wear is a CLI tool that takes a city name, fetches live weather data from Open-Meteo, runs a rule-based outfit engine, and prints a clothing recommendation to the terminal.

---

## Entry Points

### Primary: `python -m what2wear <city>`
```
__main__.py  ──>  cli.main(argv)
```

### Secondary: `python -m what2wear` (interactive prompt)
```
__main__.py  ──>  cli.main()  ──>  input("📍 Enter your city: ")
```

---

## Execution Flow

### 1. CLI Parsing (`cli.py:main()`)
```
main(argv)
  ├── build_parser()                         # Create ArgumentParser
  │     ├── positional: location (optional)
  │     ├── --version
  │     └── --no-colour
  ├── args = parser.parse_args(argv)
  ├── [if no location] input() from user
  └── get_outfit_for_location(location)      # → outfit.py
        └── format_outfit_suggestion(result) # Format for terminal
              └── print()                    # Output
```

### 2. Orchestration (`outfit.py:get_outfit_for_location()`)
```
get_outfit_for_location(location_name)
  │
  ├── 1. geocode(location_name)              # → weather.py
  │     └── Returns GeocodingResult | None
  │
  ├── 2. [if None] raise RuntimeError("Could not find location...")
  │
  ├── 3. fetch_weather(geo.latitude, geo.longitude)  # → weather.py
  │     └── Returns WeatherData
  │
  ├── 4. generate_outfit(weather)            # → rules.py
  │     └── Returns OutfitSuggestion
  │
  └── 5. Build result dict
        └── Returns {
              "location", "temperature_c", "feels_like_c",
              "conditions", "weather_summary",
              "top", "bottom", "footwear", "outerwear",
              "accessories": [...], "notes": [...],
              "source": "live"
            }
```

### 3. Geocoding (`weather.py:geocode()`)
```
geocode(city_name)
  │
  ├── _get_client()                          # Get httpx.Client (mockable)
  ├── GET https://geocoding-api.open-meteo.com/v1/search
  │     params: { name, count:1, language:en, format:json }
  │
  ├── [HTTP error] raise RuntimeError
  ├── [no results] return None
  └── return GeocodingResult(name, lat, lon, country, admin1)
```

### 4. Weather Fetch (`weather.py:fetch_weather()`)
```
fetch_weather(lat, lon)
  │
  ├── _get_client()
  ├── GET https://api.open-meteo.com/v1/forecast
  │     params: {
  │       latitude, longitude,
  │       current: "temperature_2m,apparent_temperature,...",
  │       timezone: "auto"
  │     }
  │
  ├── [HTTP/parse error] raise RuntimeError
  ├── [no current data] raise RuntimeError
  ├── Parse WMO weather_code → precip type
  └── return WeatherData(
        temp, feels_like, humidity, precip,
        weather_code, cloud_cover, wind, uv,
        is_rain, is_snow, is_precipitation
      )
```

### 5. Outfit Rules Engine (`rules.py:generate_outfit()`)
```
generate_outfit(weather)
  │
  ├── feels_like = weather.apparent_temperature_c
  ├── find_band(feels_like)                  # Find TemperatureBand
  │     └── Iterate TEMPERATURE_BANDS
  │           └── Return first: min_c <= temp < max_c
  │
  ├── Create OutfitSuggestion from band defaults
  │     (top, bottom, footwear, outerwear, accessories, notes)
  │
  ├── _adjust_for_rain(suggestion, weather, band)
  │     └── [if rain/precip > 0.5mm]
  │           ├── Override outerwear → waterproof
  │           ├── Override footwear → waterproof
  │           └── Add "umbrella" + rain note
  │
  ├── _adjust_for_snow(suggestion, weather)
  │     └── [if snow]
  │           ├── Override footwear → insulated+traction
  │           └── Add snow/ice note
  │
  ├── _adjust_for_wind(suggestion, weather)
  │     └── [if wind >= 25 km/h]
  │           ├── [25-40] Add wind note, suggest windbreaker
  │           └── [40+] Override outerwear → windproof, add secure hat
  │
  ├── _adjust_for_uv(suggestion, weather)
  │     └── [if UV >= 3]
  │           ├── [3-6] Add sunglasses + sunscreen note
  │           ├── [6-8] Add SPF30+ note + sun hat
  │           └── [8+] Add SPF50+ note + wide-brim hat
  │
  ├── _adjust_for_humidity(suggestion, weather)
  │     └── [if humidity >= 70% AND temp > 22°C]
  │           └── Add moisture-wicking note
  │
  └── _dedupe_ordered(accessories) + _dedupe_ordered(notes)
        └── return OutfitSuggestion
```

### 6. Output Formatting (`cli.py:format_outfit_suggestion()`)
```
format_outfit_suggestion(suggestion_dict, no_colour=False)
  │
  ├── Weather summary line
  ├── OUTFIT RECOMMENDATION header
  ├── Top / Bottom / Footwear / Outerwear
  ├── [if accessories] • item per line
  ├── [if notes] • item per line
  └── Version footer
```

---

## Module Dependency Graph

```
__main__.py
    │
    └── cli.py
          │
          ├── argparse (stdlib)
          └── outfit.py
                │
                ├── weather.py
                │     ├── httpx
                │     └── models.py
                │
                └── rules.py
                      ├── models.py
                      └── (pure Python — no external deps)
```

## Data Flow (Input → Output)

```
User Input: "London"
    │
    ▼
cli.py: main(["London"])
    │
    ▼
outfit.py: get_outfit_for_location("London")
    │
    ├─── weather.py: geocode("London")
    │     │
    │     ▼
    │   GeocodingResult(name="London", lat=51.51, lon=-0.13, country="UK")
    │
    ├─── weather.py: fetch_weather(51.51, -0.13)
    │     │
    │     ▼
    │   WeatherData(temp=12°C, feels_like=10°C, humidity=78%,
    │              precip=0.2mm, code=61(rain), wind=22km/h, UV=0.5)
    │
    ├─── rules.py: generate_outfit(weather)
    │     │
    │     ├── find_band(10°C) → "Cool" band
    │     │     top="Long-sleeve + cardigan", bottom="Jeans",
    │     │     footwear="Sneakers", outerwear="Light jacket"
    │     │
    │     ├── _adjust_for_rain → outerwear="Waterproof rain jacket"
    │     │                     → accessories += ["umbrella"]
    │     │                     → notes += ["Rain expected"]
    │     │
    │     ├── _adjust_for_wind → notes += ["Windy (22 km/h)"]
    │     │
    │     └── _dedupe_ordered → accessories=["umbrella"]
    │                           notes=["Rain expected", "Windy (22 km/h)"]
    │
    ▼
  Result dict (structured)
    │
    ▼
cli.py: format_outfit_suggestion()
    │
    ▼
Terminal Output (coloured text):
  Weather   London — Slight rain, 12°C (feels like 10°C), ...
  
  👔 OUTFIT RECOMMENDATION
  Top        Long-sleeve shirt + cardigan
  Bottom     Jeans
  Footwear   Sneakers
  Outerwear  Waterproof rain jacket
  
  Accessories
    • umbrella
  
  Notes
    • 🌧 Rain expected — bring an umbrella
    • 💨 Windy (22 km/h)
```

---

## Test Coverage Map

| Test File | What It Tests | Mocks Needed |
|-----------|--------------|--------------|
| `test_weather.py` | Geocoding (found/not-found), weather fetch (success/precip/empty), WMO code descriptions | `set_client(mock_httpx_client)` |
| `test_rules.py` | Temperature band selection, rain/snow/wind/UV/humidity modifiers, deduplication | None (pure functions) |
| `test_cli.py` | Argument parsing, `--no-colour`, `--version`, main with mocked outfit service | `patch("what2wear.outfit.get_outfit_for_location")` |
| `test_outfit.py` | End-to-end pipeline (geocode→weather→outfit), location-not-found error | `set_client(mock_httpx_client)` |
