# Flow.md — MeetHalf

## Execution Flow

```
main(argv)
  │
  ├─ parse_args(argv)                         → argparse.Namespace
  │   Reads CLI args: address_a, address_b, --radius, --category, --output
  │
  ├─ [if interactive or missing args]
  │   └─ input("Address A:") / input("Address B:")
  │
  ├─ run(address_a, address_b, radius_m, categories)
  │   │
  │   ├─ _make_geocoder()                     → Nominatim instance
  │   │
  │   ├─ geocode(address_a, geocoder)         → (lat_a, lon_a)
  │   │   └─ geocoder.geocode(address, exactly_one=True)
  │   │
  │   ├─ time.sleep(1)    [Nominatim rate limit]
  │   │
  │   ├─ geocode(address_b, geocoder)         → (lat_b, lon_b)
  │   │
  │   ├─ compute_midpoint(coord_a, coord_b)   → (mid_lat, mid_lon)
  │   │   │
  │   │   ├─ math.radians(lat_a, lon_a)       → Spherical coords
  │   │   ├─ math.radians(lat_b, lon_b)
  │   │   ├─ cos/sin → Cartesian (x₁,y₁,z₁), (x₂,y₂,z₂)
  │   │   ├─ Average: (x₁+x₂)/2, (y₁+y₂)/2, (z₁+z₂)/2
  │   │   ├─ Normalise → unit sphere
  │   │   └─ math.degrees(asin(z)), math.degrees(atan2(y,x))
  │   │
  │   ├─ great_circle_distance_km(coord_a, coord_b)  → float km
  │   │   └─ geodesic(coord_a, coord_b).kilometers
  │   │
  │   └─ search_places(mid_lat, mid_lon, radius_m, categories)
  │       │
  │       ├─ _build_overpass_query(lat, lon, radius, categories)
  │       │   └─ Builds Overpass QL with category filters from CATEGORY_MAP
  │       │
  │       ├─ requests.post(overpass-api.de, data={data: query})
  │       │
  │       └─ Parse JSON response → list[Place]
  │           Sort by distance from midpoint
  │
  ├─ [if --output json]
  │   └─ json.dumps(MidpointResult → dict)
  │
  └─ [else]
      └─ format_report(MidpointResult) → str
          Prints formatted report to stdout
```

## Module Dependency Graph

```
meethalf.py
  │
  ├── geopy.geocoders.Nominatim    (geocoding, reverse geocoding)
  ├── geopy.distance.geodesic       (great-circle distance)
  ├── requests                      (Overpass API HTTP calls)
  ├── math                          (trigonometry for midpoint)
  ├── argparse                      (CLI argument parsing)
  ├── dataclasses                   (Place, MidpointResult models)
  ├── json                          (--output json mode)
  ├── sys                           (stderr, exit)
  └── time                          (rate-limit sleep)
```

## Data Flow

```
User Input (addresses, options)
    │
    ▼
parse_args()
    │
    ▼
run()
    │
    ├─ Nominatim API ────────────────► (lat_a, lon_a), (lat_b, lon_b)
    │
    ├─ compute_midpoint() ───────────► (mid_lat, mid_lon)
    │
    ├─ great_circle_distance_km() ──► distance_km
    │
    └─ Overpass API ─────────────────► list[Place]
                                        │
                                        ▼
    MidpointResult(lat, lon, places, ...)
    │
    ├─ format_report() ──────────────► str (stdout)
    └─ json.dumps() ─────────────────► JSON (stdout)
```

## Error Handling

| Error | Where | Behaviour |
|-------|-------|-----------|
| Address not found | `geocode()` | Raises ValueError → program exits with error message |
| Overpass timeout/failure | `search_places()` | Returns empty list, warning to stderr |
| Antipodal points | `compute_midpoint()` | Raises ValueError (degenerate case) |
| Missing addresses (non-interactive) | `main()` | Exits with usage error |
| Network error (geocoding) | `geocode()` → geopy | Propagates as geopy exception |