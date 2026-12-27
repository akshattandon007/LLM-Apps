# Flow.md — SirenWatch

## Module Dependency Graph

```
sirenwatch.py  (CLI entry point)
    ├── geocode.py     (ZIP → lat/lng)
    │     └── urllib.request (Nominatim API)
    └── alerts.py      (NWS API client)
          └── urllib.request (api.weather.gov)
```

No circular dependencies. Each module is independently importable.

## Function-Level Call Chains

### Command: `python sirenwatch.py 90210`

```
main()
  ├── parse_args()                         → argparse.Namespace
  ├── zip_to_coords("90210")               → (34.09, -118.36)  [geocode.py]
  │     └── _rate_limited_request(url)     → [{"lat": "34.09", "lon": "-118.36"}]
  │           └── urllib.request.urlopen() → JSON response
  ├── fetch_alerts_by_point(34.09, -118.36) → [Alert, Alert, ...]  [alerts.py]
  │     └── _nws_get("/alerts/active", {"point": "34.09,-118.36"})
  │           └── urllib.request.urlopen() → JSON GeoJSON FeatureCollection
  │                 └── Alert.from_nws_dict(feature)  → Alert dataclass
  └── format_alerts(alerts)                → str (terminal output)
```

### Command: `python sirenwatch.py --all`

```
main()
  ├── parse_args()                         → args.all=True
  ├── fetch_all_active_alerts()            → [Alert, ...]
  │     └── _nws_get("/alerts/active")     → all US alerts
  └── format_alerts(alerts)
```

### Command: `python sirenwatch.py --lat 40.71 --lng -74.01`

```
main()
  ├── parse_args()                         → args.lat=40.71, args.lng=-74.01
  ├── fetch_alerts_by_point(40.71, -74.01) → [Alert, ...]
  └── format_alerts(alerts)
```

### Polling mode: `python sirenwatch.py 90210 --poll 300`

```
main()
  ├── ... (initial fetch and display)
  ├── while True:
  │     ├── time.sleep(300)
  │     ├── zip_to_coords(zipcode)         → re-geocode
  │     ├── fetch_alerts_by_point(...)     → re-fetch
  │     └── format_alerts(fresh_alerts)    → re-display
  └── KeyboardInterrupt → exit(0)
```

## Data Flow (NWS API → User)

```
User ZIP code
    │
    ▼
Nominatim API ──→ (lat, lng)
    │
    ▼
api.weather.gov/alerts/active?point={lat},{lng}
    │
    ▼
GeoJSON FeatureCollection
    │  each "feature" has "properties" containing:
    │  event, severity, headline, description, instruction,
    │  areaDesc, expires, senderName, urgency, categories
    │
    ▼
Alert.from_nws_dict()  →  Alert dataclass (flattened, typed)
    │
    ▼
format_alerts()  →  Color-formatted terminal output
    │              or
    ▼
json.dumps()     →  Raw JSON for piping
```

## Key Design Properties

- **No global state** — every function is stateless (except the rate-limiter timestamp)
- **Single responsibility** — geocode.py does only geocoding, alerts.py does only NWS API
- **Testable** — each function takes inputs and returns outputs, no side effects
- **Graceful degradation** — NWS API errors are caught and reported; geocode failures are None-checked
