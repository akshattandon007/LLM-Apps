# 🌍 Wanderplan — Multi-Agent Day Trip Planner

Plan your perfect day out with five AI agents working together. Tell it where you're going and what you like — it handles the rest.

## How it works

Wanderplan uses **5 coordinated agents** to build a complete day trip:

| # | Agent | Job |
|---|-------|-----|
| 1 | 🧠 **Preference Agent** | Parses your natural-language request into structured preferences |
| 2 | 🌤️ **Weather Agent** | Fetches hourly forecast from Open-Meteo (free, no key) |
| 3 | 📍 **POI Agent** | Finds points of interest via OpenStreetMap (Overpass + Nominatim) |
| 4 | 📋 **Itinerary Agent** | Schedules activities — indoor during rain, outdoor in sunshine |
| 5 | 🎒 **Packing Agent** | Generates a weather- and activity-aware packing checklist |

### Coordination Pattern

**Sequential pipeline with weather-aware re-prioritization.** The Preference Agent starts, then Weather + POI agents run (geocode first, then parallel weather + POI fetch), then the Itinerary Agent builds the schedule (moving indoor activities to wet hours), and finally the Packing Agent generates a checklist.

## Quick Start

```bash
# Install
pip install -e .

# Plan a trip
wanderplan "Paris tomorrow, sightseeing and food, moderate pace"
wanderplan "Tokyo next week, culture and nature, packed pace, public transit"

# Interactive mode (just run with no args)
wanderplan
```

## Examples

```
$ wanderplan "Barcelona this weekend, food and shopping, relaxed pace, 10am to 9pm"
🌍  BARCELONA — 2026-01-04

🌤️  WEATHER
   12°C – 18°C
   ⚠  No weather concerns — good day for exploring!

📋  ITINERARY (5 stops)
──────────────────────────────────────────────────────────
  10:00 – 12:00  🌳  Park Güell
  12:30 – 13:30  🏠  La Boqueria Market  — Lunch break
  14:00 – 15:30  🏠  Picasso Museum
  16:00 – 17:00  🌳  Las Ramblas
  18:00 – 19:30  🏠  Casa Batlló  — Evening activity
──────────────────────────────────────────────────────────

🎒  PACKING LIST (6 items)
   □ Comfortable walking shoes
   □ Light clothing / t-shirts
   □ Sunscreen (SPF 30+)
   □ Sunglasses
   □ Water bottle
   □ Phone charger / power bank
```

## APIs Used

- **Open-Meteo** — Free weather forecasts, no API key required
- **Nominatim** — Geocoding (OpenStreetMap), free with fair-use limits
- **Overpass API** — POI search (OpenStreetMap), free, no key

## Project Structure

```
wanderplan/
├── cli.py              ← Entry point
├── coordinator.py      ← Agent orchestrator
├── models.py           ← Shared data structures
├── agents/
│   ├── preference.py   ← NL parsing
│   ├── weather.py      ← Open-Meteo client
│   ├── poi.py          ← POI search (Overpass + Nominatim)
│   ├── itinerary.py    ← Schedule builder
│   └── packing.py      ← Packing list generator
├── tests/
│   ├── test_preference_agent.py
│   ├── test_weather_agent.py
│   ├── test_poi_agent.py
│   ├── test_itinerary_agent.py
│   └── test_packing_agent.py
├── Decisions.md        ← Architectural decisions
├── Flow.md             ← Execution flow
└── README.md
```

## Tests

```bash
pip install -e ".[test]"
pytest tests/ -v
```
