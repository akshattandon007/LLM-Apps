# Decisions.md — wanderplan

## 1. CLI vs Web Interface
**Chosen:** CLI (terminal-based)
**Rejected:** Web UI (Flask/Streamlit), GUI
**Why:** The project must ship in a single day. A CLI avoids frontend complexity, works headlessly on the VPS, and makes testing trivial. A web UI would double the scope (routes, templates, state management, styling) with no benefit for the core multi-agent logic.

## 2. Language: Python
**Chosen:** Python 3.11+
**Rejected:** Node.js, Go, Rust
**Why:** The entire LLM-Apps repo is Python. Python's stdlib has `urllib.request` for HTTP (no external deps for the core), and the project structure mirrors every other project in the repo. Go would be faster but adds build tooling and cross-compilation overhead.

## 3. Package Structure: Flat Package vs Namespace Package
**Chosen:** Single `wanderplan/` package with `agents/` subpackage
**Rejected:** Monolithic single file, flat modules per agent
**Why:** Each agent is a distinct logical unit with its own concerns (parsing, API calls, scheduling). Keeping them in `agents/` mirrors the multi-agent architecture visually in the filesystem. A single file would be 800+ lines and unmaintainable.

## 4. Data Passing: Shared Dataclass Models vs JSON Blobs
**Chosen:** Typed `@dataclass` models in `models.py`
**Rejected:** Raw dicts/JSON, Pydantic models, protobuf
**Why:** Dataclasses are zero-dep, give type hints for IDE support, and make data flow explicit between agents. Pydantic adds a dependency for validation we don't need. Raw dicts lose type safety.

## 5. Agent Orchestration: Sequential Pipeline vs Message Bus
**Chosen:** Sequential pipeline (Coordinator calls each agent in order)
**Rejected:** Message queue (Redis/ZeroMQ), event bus, async pub/sub
**Why:** A sequential pipeline is simple to reason about, easy to debug, and requires no infrastructure. The trip planning workflow is naturally sequential (preferences → weather → POI → itinerary → packing). A message bus would add latency and complexity for zero architectural benefit at this scale.

## 6. Weather API: Open-Meteo vs OpenWeatherMap vs WeatherAPI
**Chosen:** Open-Meteo
**Rejected:** OpenWeatherMap (requires API key, rate limits), WeatherAPI (requires key), Visual Crossing (requires key)
**Why:** Open-Meteo is completely free, requires no API key or signup, has global coverage, and supports hourly forecasts up to 16 days. All alternatives need registration and API keys, which adds friction for a zero-auth project.

## 7. POI Search: Overpass API vs Nominatim vs Google Places
**Chosen:** Overpass API (primary) + Nominatim (fallback)
**Rejected:** Google Places (requires API key + billing), Foursquare (requires key), Yelp (requires key)
**Why:** Overpass queries OpenStreetMap data directly — free, no key, no rate limits beyond fair use. Nominatim fallback handles cases where Overpass returns sparse results. Google Places would be ideal but requires billing setup that kills the "zero-auth" constraint.

## 8. Itinerary Algorithm: Greedy Scheduling vs Full TSP Optimization
**Chosen:** Greedy time-slot filling with weather-aware re-prioritization
**Rejected:** Traveling Salesman optimization, genetic algorithm, constraint solver
**Why:** For a single-day trip with 5-8 POIs, a full TSP solver is overengineered. The greedy approach places indoor POIs in wet hours, outdoor in dry, and fills time slots by proximity. It runs in O(n) and produces a realistic schedule. A constraint solver (OR-Tools) would be a dependency we don't need.

## 9. Pace Model: Simple Multiplier on Slot Count
**Chosen:** `{relaxed: 0.5, moderate: 1.0, packed: 1.5}` multiplier on max afternoon slots
**Rejected:** Dynamic slot duration adjustment, fixed slot count regardless of pace
**Why:** A multiplier directly translates user expectation to itinerary density. Relaxed = 1-2 afternoon stops, packed = 4-5. Dynamic durations (shortening slots for packed pace) would distort the POI experience time.

## 10. Transport Mode: Simplified Distance Model
**Chosen:** Walking (5 km/h) and transit (20 km/h) speed constants
**Rejected:** Real-time transit API integration, Google Maps routing
**Why:** We don't need turn-by-turn directions to build a realistic itinerary — just travel-time estimates between clusters. Real transit APIs add API key requirements and complexity. The simplified model is good enough for a day-plan sketch.

## 11. Packing List: Rule-Based Generation vs LLM-Generated
**Chosen:** Rule-based (if-else on weather + activities)
**Rejected:** LLM-generated packing list (calls to external AI)
**Why:** Packing lists follow deterministic rules (cold → jacket, rain → umbrella, hot → sunscreen). An LLM call would add latency, cost, and nondeterminism for a task a simple rule engine handles perfectly.

## 12. Testing: pytest with Mock Data vs Live API Calls
**Chosen:** pytest with mock data for unit tests + optional live integration tests
**Rejected:** Live API-only testing, unittest framework
**Why:** pytest is the repo standard. Mock data tests are fast, deterministic, and don't depend on network. A few live tests (tagged `@pytest.mark.integration`) validate real API behavior when needed.

## 13. Configuration: Hardcoded Constants vs .env File
**Chosen:** Hardcoded constants with module-level overridable variables
**Rejected:** .env file, YAML config, CLI flags for API endpoints
**Why:** There are no secrets (no API keys). The API endpoints (Open-Meteo, Nominatim, Overpass) are stable public URLs. Hardcoding them eliminates config file boilerplate. If an endpoint changes, it's a one-line edit in the source.

## 14. User Input: Free-form Natural Language vs Structured Form
**Chosen:** Free-form natural language with heuristic parsing
**Rejected:** Structured form (prompt for destination, date, interests separately), JSON input
**Why:** Natural language is more user-friendly for a CLI tool — "Paris tomorrow, sightseeing and food" is faster than filling out 5 fields. The Preference Agent's heuristic parser (keyword matching + regex) handles 90% of inputs without requiring an LLM call.

## 15. Output Format: Rich Text with Emoji vs JSON vs Markdown
**Chosen:** Rich terminal output with emoji + weather symbols
**Rejected:** JSON-only, Markdown file, silent machine-readable
**Why:** The user is a person reading output in a terminal/Telegram, not a program. Emoji and formatting make the plan scannable and delightful. JSON output is available by piping (the coordinator already returns a `TripPlan` dataclass that can be serialized).
