# Decisions.md — PetMinder

## 1. Multi-agent architecture over monolithic single-agent
**Chosen:** Modular architecture with 4 specialized agents + orchestrator (main.py)
**Rejected:** Single large agent handling all tasks — harder to test, maintain, and extend. Also rejected: microservices per agent over HTTP (overkill for a CLI tool, adds network overhead).

## 2. CLI-first with argparse over web UI or API server
**Chosen:** Command-line interface via Python's argparse, with interactive mode
**Rejected:** Flask/FastAPI web app — adds deployment complexity, requires a running server, not needed for a daily-use CLI tool. Rejected: GUI (tkinter/PyQt) — heavy dependency, limited portability.

## 3. Built-in toxic food database over live API-only
**Chosen:** Static JSON database with curated toxic foods (dog + cat), plus optional Wikipedia enrichment
**Rejected:** Relying solely on Wikipedia API — inconsistent coverage, rate limits, and network dependency. The built-in DB ensures the most critical checks (chocolate, xylitol, grapes) work offline.

## 4. urllib (stdlib) for HTTP over requests library
**Chosen:** urllib.request from Python stdlib for all API calls
**Rejected:** 'requests' library — cleaner API but adds an external dependency. urllib keeps the project dependency-light. (We keep requests in requirements.txt as a lightweight fallback if needed.)

## 5. Nominatim + Overpass API over Google Maps API
**Chosen:** OpenStreetMap's Nominatim (geocoding) and Overpass API (vet search)
**Rejected:** Google Maps Places API — requires API key and billing. Google Civic Information API — only govt info, not vet data. OpenStreetMap is free, no-auth, and worldwide.

## 6. Separate agent classes over functions-only
**Chosen:** Each agent is a Python class with `__init__`, state, and methods
**Rejected:** Module-level functions — harder to mock in tests, no state management, awkward dependency injection. Classes enable clean unittest mocking.

## 7. JSON data files over hardcoded dictionaries
**Chosen:** toxic_foods.json and medication_template.json as external data files
**Rejected:** Inline Python dicts in the code — mixing data and logic makes updates harder and clutters the codebase. JSON files can be updated independently.

## 8. Interactive mode as primary UX over individual commands
**Chosen:** Both — full interactive menu AND individual CLI subcommands
**Rejected:** Interactive-only (no scriptability). Rejected: CLI-only (less user-friendly for casual use). Both modes serve different users: interactive for daily use, CLI for automation.

## 9. Text-based sitter brief over PDF generation
**Chosen:** Plain text formatted output for the sitter brief
**Rejected:** PDF generation (ReportLab, fpdf) — adds heavy deps, more complex, overkill. Users can print or copy the text. Also rejected: HTML — needs a browser to view.

## 10. Duration-based scheduling over calendar-date scheduling
**Chosen:** Users specify a duration (default 30 days) and optional start date
**Rejected:** Full calendar integration (e.g., iCal export, Google Calendar API) — adds auth complexity and API key requirements. Duration-based is simpler and works offline.

## 11. Emergency checklist as a static generation method over database
**Chosen:** EmergencyChecklist class with static method returning structured list
**Rejected:** Loading from JSON file — the checklist is a fixed reference, not variable data. Static generation keeps it simple and always accessible.

## 12. Case-insensitive partial matching for food/med lookup over exact match
**Chosen:** Lower-cased partial substring matching (e.g., "choc" matches "chocolate")
**Rejected:** Exact string match only — users won't type the exact database name. Also rejected: fuzzy matching (fuzzywuzzy) — adds dependency, overkill for a curated DB.

## 13. Wikipedia enrichment as optional method over hard requirement
**Chosen:** `fetch_wikipedia_context()` is a separate method, not called in the main flow
**Rejected:** Inlining Wikipedia lookup into every food check — slow (requires network), noisy (often no result), and adds failure points. Optional enrichment keeps the core fast.

## 14. Pet species limited to dog + cat over all pets
**Chosen:** Dog and cat only (most common household pets)
**Rejected:** Birds, rabbits, hamsters, reptiles — toxicity profiles are far less documented, data quality is poor, and 90%+ of pet-owning households have dogs or cats. Expandable architecture for future species.

## 15. test_ prefix file naming over pytest convention
**Chosen:** tests/test_petminder.py with unittest.TestCase
**Rejected:** pytest-style test functions — unittest offers more structured setup/teardown for agent classes, better IDE support, and no extra dependencies.