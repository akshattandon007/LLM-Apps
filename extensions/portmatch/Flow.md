# Flow.md — PortMatch

## Execution Flow

```
User runs: portmatch thailand --devices phone-charger hair-dryer
```

### Call Chain

```
main()
  └─ cli.run(args)
       ├─ create_parser()                          # Build argparse parser
       ├─ parsed = parser.parse_args(args)         # Parse CLI args
       │
       ├─ lookup_country(parsed.country)           # → database.py
       │    ├─ _load_countries()                   # Read JSON from disk
       │    │    └─ open(COUNTRIES_FILE)           # portmatch/data/countries.json
       │    └─ Fuzzy match: slug → name → partial
       │
       ├─ CountryInfo(...)                         # → matcher.py (dataclass)
       │
       ├─ show_country_info(country)               # Format country header
       │
       ├─ For each device_ref in parsed.devices:
       │    ├─ resolve_device(ref, plug, vmin, vmax)  # → matcher.py
       │    │    ├─ Check DEVICE_PRESETS dict          # → database.py
       │    │    └─ Return Device dataclass
       │    │
       │    └─ match_device(device, country)          # → matcher.py
       │         ├─ Check plug_type in country.plug_types → adapter_needed
       │         ├─ Check voltage range               → converter_needed
       │         └─ Return MatchResult dataclass
       │
       ├─ format_result(name, country, result)     # Format per-device output
       │
       └─ Summary: all compatible or warnings
```

### Module Dependency Graph

```
┌─────────────┐
│   cli.py    │  Entry point: argparse, formatting, stdout
│             │  Depends on: database, matcher
└──────┬──────┘
       │
       │  lookup_country(), DEVICE_PRESETS
       ▼
┌─────────────┐
│ database.py │  Data layer: JSON loading, country search, device presets
│             │  Reads: portmatch/data/countries.json
│             │  Depends on: json, os (stdlib)
└──────┬──────┘
       │
       │  CountryInfo, Device, resolve_device(), match_device()
       ▼
┌─────────────┐
│ matcher.py  │  Logic layer: plug/voltage matching rules
│             │  Pure functions, no I/O
│             │  Depends on: database (for DEVICE_PRESETS lookup)
└─────────────┘
```

### Data Flow

```
User Input                    Processing                      Output
───────────                  ──────────                      ──────
"thailand"      ──→  lookup_country()          ──→  CountryInfo(name="Thailand",
                    _load_countries()                          plug_types=[A,B,C,F,O],
                    (23KB JSON → dict)                         voltage=230, freq=50)

"phone-charger" ──→  resolve_device()          ──→  Device(name="Phone Charger (USB)",
                    DEVICE_PRESETS lookup                    plug_type="A",
                                                             vmin=100, vmax=240)

Device + Country ──→  match_device()           ──→  MatchResult(
                                                          compatible=True,
                                                          needs_adapter=False,
                                                          needs_converter=False,
                                                          warning="Just a plug adapter")
```

### Alternative Execution Paths

#### Path 1: List all countries
```
portmatch --list-countries
  → run()
    → list_countries()        # database.py
    → print() formatted table
  → exit 0
```

#### Path 2: Search countries
```
portmatch --search kingdom
  → run()
    → search_countries("kingdom")  # database.py — partial name match
    → print() matching countries
  → exit 0 or 1
```

#### Path 3: Unknown country
```
portmatch atlantis
  → lookup_country("atlantis") → None
  → Print error + suggest --search/--list-countries
  → exit 1
```

#### Path 4: No devices specified
```
portmatch thailand
  → Show country info only
  → Print "No devices specified" + list presets
  → exit 0
```

### Key Data Structures

```
CountryInfo (dataclass):
  name: str              # "Thailand"
  plug_types: list[str]  # ["A", "B", "C", "F", "O"]
  voltage: int           # 230
  frequency: int         # 50

Device (dataclass):
  name: str              # "Phone Charger (USB)"
  plug_type: str         # "A"
  voltage_min: int       # 100
  voltage_max: int       # 240
  note: str              # "Universal voltage..."

MatchResult (dataclass):
  device_name: str
  needs_adapter: bool
  adapter_description: str
  needs_converter: bool
  converter_description: str
  compatible: bool
  warning: str
```
