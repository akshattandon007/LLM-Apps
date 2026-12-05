# Flow.md — PetMinder Execution Flow

## Architecture Overview

```mermaid
graph TD
    USER[User] --> CLI[main.py - CLI/Argparse]
    CLI --> INTERACTIVE[cmd_interactive]
    CLI --> DIET[cmd_diet_check]
    CLI --> MED[cmd_med_schedule]
    CLI --> EMERG[cmd_emergency]
    CLI --> BRIEF[cmd_sitter_brief]
    
    subgraph "Agent Layer"
        DIET --> DCA[DietCheckAgent]
        MED --> MTA[MedTrackerAgent]
        EMERG --> EPA[EmergencyPrepAgent]
        BRIEF --> SBA[SitterBriefAgent]
        BRIEF --> DCA
        BRIEF --> MTA
        BRIEF --> EPA
    end
    
    subgraph "Data Layer"
        DCA --> TF[(toxic_foods.json)]
        MTA --> MT[(medication_template.json)]
    end
    
    subgraph "External APIs"
        DCA -.-> WIKI[Wikipedia API]
        EPA --> NOM[Nominatim - Geocoding]
        EPA --> OS[M[OpenStreetMap Overpass API]]
    end
    
    subgraph "Utilities"
        DCA -.-> APIS[utils/apis.py]
        EPA --> APIS
        APIS --> WIKI
        APIS --> NOM
        APIS --> OSM
    end
```

## Function-Level Call Chains

### 1. Diet-Check Flow
```
main.py:cmd_diet_check(args)
  └── DietCheckAgent.__init__()
  │     └── _load_toxic_data() → reads toxic_foods.json into self.toxic_db
  └── DietCheckAgent.check_food(food, species)
  │     ├── Normalize inputs (lower case)
  │     ├── Validate species exists in self.toxic_db
  │     ├── Check highly_toxic list (partial substring match)
  │     │     └── Returns status="highly_toxic" + symptoms + action
  │     ├── Check moderate_risk list
  │     │     └── Returns status="moderate_risk" + symptoms + action
  │     ├── Check safe list
  │     │     └── Returns status="safe"
  │     └── Default: status="unlisted" + caution message
  └── Print result to stdout
```

### 2. Medication Schedule Flow
```
main.py:cmd_med_schedule(args)
  └── MedTrackerAgent.__init__()
  │     └── _load_template_data() → reads medication_template.json
  └── MedTrackerAgent.suggest_medication_info(medication_name)
  │     └── Partial match against template entries
  │           └── Returns matching entry dict or None
  └── MedTrackerAgent.build_schedule(medication, frequency, start_date, duration_days)
        ├── Parse start_date (default: now)
        ├── Map frequency string to timedelta
        ├── Generate dose timestamps in a loop
        │     └── Cap at 120 doses (safety)
        ├── Handle "twice daily" → AM + PM schedules
        ├── Handle "as needed" → single "track manually" entry
        └── Return dict with medication, frequency, schedule[], dose_count
```

### 3. Emergency Vet Locator Flow
```
main.py:cmd_emergency(args)
  └── EmergencyPrepAgent.find_nearest_vet(location)
        └── utils/apis.py:geocode_location(location)
        │     ├── HTTP GET to nominatim.openstreetmap.org/search
        │     ├── Parse JSON response
        │     ├── Respect 1 req/sec rate limit (time.sleep(1))
        │     └── Return {lat, lon, display_name} or None
        ├── utils/apis.py:find_nearby_vets(lat, lon)
        │     ├── HTTP POST to overpass-api.de/api/interpreter
        │     ├── OQL query: node["amenity"="veterinary"](10km radius)
        │     └── Return list of vet dicts (name, address, phone)
        ├── utils/apis.py:find_24hour_emergency_vet(lat, lon)
        │     ├── HTTP POST to overpass-api.de/api/interpreter
        │     ├── OQL: 24/7 hours OR emergency=veterinary (20km radius)
        │     └── Return list of emergency vet dicts
        └── Compose summary string with location + vets + emergency vets
```

### 4. Sitter Brief Generation Flow
```
main.py:cmd_sitter_brief(args)
  ├── SitterBriefAgent.generate_brief(pet_name, species, breed, diet_info, medication_info, emergency_info, notes)
  │     ├── Build header section (name, species, breed)
  │     ├── Build FEEDING section from diet_info dict
  │     ├── Build MEDICATION section from medication_info schedule
  │     ├── Build EMERGENCY section from emergency_info (vet names, addresses, phones)
  │     ├── Include ASPCA Poison Control numbers
  │     ├── Add additional notes if provided
  │     └── Return formatted string
  └── SitterBriefAgent.generate_checklist()
        └── Build 18-item sitter handoff checklist
              └── Return formatted string
```

### 5. Interactive Mode Flow
```
main.py:cmd_interactive()
  └── Loop until user chooses exit
        ├── Display menu (1-6)
        ├── Choice 1: Diet Check → collect food + species → call diet-check logic
        ├── Choice 2: Med Schedule → collect med + freq + duration → call med logic
        ├── Choice 3: Emergency → collect location → call emergency logic
        ├── Choice 4: Sitter Brief → collect all fields → call sitter-brief logic
        ├── Choice 5: Emergency Checklist → call EmergencyChecklist.generate_checklist()
        └── Choice 6: Exit
```

## Module Dependency Graph

```
main.py
  ├── agents/__init__.py
  ├── agents/dietcheck.py
  │     └── data/toxic_foods.json
  │     └── utils/apis.py (optional: wikipedia_summary)
  ├── agents/medtracker.py
  │     └── data/medication_template.json
  ├── agents/emergencyprep.py
  │     └── utils/apis.py (geocode_location, find_nearby_vets, find_24hour_emergency_vet)
  └── agents/sitterbrief.py
        └── (no file dependencies; accepts structured dicts)

utils/__init__.py
utils/apis.py
  └── urllib.request (stdlib, no pip dependency)
  └── json (stdlib)

data/
  ├── toxic_foods.json
  └── medication_template.json

tests/test_petminder.py
  ├── agents/dietcheck.py
  ├── agents/medtracker.py
  ├── agents/emergencyprep.py
  └── agents/sitterbrief.py
```

## Test Execution Flow
```
python -m pytest tests/test_petminder.py -v
  ├── TestDietCheckAgent (7 tests: highly toxic, safe, unknown, species, species list)
  ├── TestMedTrackerAgent (7 tests: suggest, build schedule, refill levels)
  ├── TestEmergencyPrepAgent (2 tests: checklist, invalid location)
  └── TestSitterBriefAgent (4 tests: brief content, sections, all data, checklist)
  Total: 20 tests
```