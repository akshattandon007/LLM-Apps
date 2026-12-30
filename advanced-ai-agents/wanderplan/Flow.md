# Flow.md — wanderplan

## Execution Trace

```
User Input (CLI string)
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│  cli.py::main()                                             │
│  - Parses sys.argv or input()                               │
│  - Instantiates TripCoordinator                             │
│  - Calls coordinator.plan(user_input)                       │
│  - Calls format_plan(plan) to render output                 │
└─────────────────────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────────────────────┐
│  coordinator.py::TripCoordinator.plan()                     │
│  Sequential pipeline:                                       │
│                                                             │
│  Step 1: PreferenceAgent.parse(user_input)                  │
│  Step 2: POIAgent.geocode(destination) → (lat, lon)         │
│  Step 3: WeatherAgent.fetch(lat, lon, date)                 │
│  Step 4: POIAgent.find_pois(lat, lon, interests)            │
│  Step 5: ItineraryAgent.build(prefs, weather, pois)         │
│  Step 6: PackingAgent.generate(prefs, weather, itinerary)   │
│                                                             │
│  Returns TripPlan dataclass                                  │
└─────────────────────────────────────────────────────────────┘
```

## Module Dependency Graph

```
wanderplan/
├── cli.py              ← entry point (depends on coordinator)
├── coordinator.py      ← orchestrator (depends on all agents + models)
├── models.py           ← dataclasses (no deps — leaf module)
└── agents/
    ├── preference.py   ← PreferenceAgent (depends on models)
    ├── weather.py      ← WeatherAgent (depends on models, urllib)
    ├── poi.py          ← POIAgent (depends on models, urllib, time)
    ├── itinerary.py    ← ItineraryAgent (depends on models)
    └── packing.py      ← PackingAgent (depends on models)
```

### Data Flow (Agent → Agent)

```
User Input
    │
    ▼
┌─────────────┐     ┌──────────┐     ┌──────────┐
│ Preference  │────▶│ Weather  │◀────│ POI      │
│ Agent       │     │ Agent    │     │ Agent    │
│             │     │          │     │ (geocode)│
└─────────────┘     └──────────┘     └──────────┘
    │                                    │
    │  Preferences                        │ (lat, lon)
    ▼                                    ▼
┌─────────────────────────────────────────────┐
│  POI Agent (find_pois)                       │
│  Uses lat, lon + interests → POI list       │
└─────────────────────────────────────────────┘
    │
    │  Preferences + Weather + POIs
    ▼
┌─────────────────────────────────────────────┐
│  Itinerary Agent                            │
│  Builds time-slotted schedule               │
│  Weather-aware: indoor in wet, outdoor dry  │
│  Pace-aware: relaxed/moderate/packed        │
└─────────────────────────────────────────────┘
    │
    │  Preferences + Weather + Itinerary
    ▼
┌─────────────────────────────────────────────┐
│  Packing Agent                              │
│  Rule-based: temp → clothes, rain → gear   │
│  Activity-based: beach → swimwear, etc.     │
└─────────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────────┐
│  TripPlan (aggregate dataclass)             │
│  → cli.py::format_plan() → terminal output  │
└─────────────────────────────────────────────┘
```

## Function-Level Call Chains

### Main Path (plan command)

```
cli.main()
  └─ TripCoordinator.plan(user_input)
       ├─ PreferenceAgent.parse(text)
       │    ├─ _extract_destination()
       │    ├─ _extract_date()
       │    ├─ _extract_interests()
       │    ├─ _extract_pace()
       │    ├─ _extract_transport()
       │    ├─ _extract_budget()
       │    └─ _extract_time_range()
       │
       ├─ POIAgent.geocode(place_name)
       │    └─ urllib.request.urlopen(Nominatim API)
       │
       ├─ WeatherAgent.fetch(lat, lon, date)
       │    ├─ urllib.request.urlopen(Open-Meteo API)
       │    └─ _parse_forecast(data, date)
       │
       ├─ POIAgent.find_pois(lat, lon, interests)
       │    ├─ _build_overpass_query()
       │    ├─ urllib.request.urlopen(Overpass API)
       │    ├─ _categorize_elem(tags)
       │    └─ _nominatim_poi_fallback() [on Overpass failure]
       │
       ├─ ItineraryAgent.build(prefs, weather, pois)
       │    ├─ _pick_next(outdoor, indoor, time, wet_hours)
       │    ├─ _find_restaurant(pois)
       │    ├─ _find_dinner(pois)
       │    ├─ _make_slot(start, end, poi)
       │    └─ _min_to_time(minutes)
       │
       └─ PackingAgent.generate(prefs, weather, itinerary)
            └─ Rule-based item generation
```

### Interactive Path (no args — prompts user)

```
cli.main()
  └─ print examples
  └─ input()  ← waits for user to type description
  └─ TripCoordinator.plan(user_input)
       (same as above)
```

## Key Data Structures

```
TripPlan
 ├── preferences: Preferences
 │    ├── destination: str
 │    ├── date: str (YYYY-MM-DD)
 │    ├── interests: list[str]
 │    ├── pace: str
 │    ├── transport: str
 │    ├── start_time: str (HH:MM)
 │    └── end_time: str (HH:MM)
 │
 ├── weather: WeatherForecast
 │    ├── date: str
 │    ├── hourly: list[dict]  ← {hour, temp_c, condition, precip_pct, wind_kmh, is_wet}
 │    ├── summary: str
 │    └── warnings: list[str]
 │
 ├── itinerary: Itinerary
 │    ├── destination: str
 │    ├── date: str
 │    ├── slots: list[TimeSlot]
 │    │    └── TimeSlot {start_time, end_time, poi: PointOfInterest, note}
 │    └── weather_notes: list[str]
 │
 └── packing_list: list[PackingItem]
      └── PackingItem {item, category, quantity, note}
```

## Error Handling

```
POIAgent.geocode() fails (Nominatim down)
  → returns None
  → WeatherAgent uses fallback coordinates (Paris)
  → POIAgent.find_pois() uses fallback coordinates
  → Warnings printed at each stage

WeatherAgent.fetch() fails (Open-Meteo down)
  → Returns WeatherForecast with error in summary
  → ItineraryAgent proceeds without weather data
  → PackingAgent uses generic items

Overpass API fails
  → POIAgent falls back to Nominatim POI search
  → If Nominatim also fails, returns empty list
  → ItineraryAgent handles empty POIs gracefully

All failures are non-fatal — the trip plan always
produces *something*, even if simplified.
```
