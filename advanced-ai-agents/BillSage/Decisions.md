# Decisions Log

## 1. CLI-first (not web app)

**Chosen:** Command-line interface via `__main__.py`
**Rejected:** Flask/FastAPI web app, Tkinter GUI
**Why:** CLI keeps the project zero-dependency (stdlib only), instant to run, and trivially extensible. A web app would add framework dependencies, deployment complexity, and UX overhead that don't serve the core value: parsing bills and returning savings analysis. The user can pipe JSON output to any frontend later.

## 2. Pure Python stdlib (no external dependencies)

**Chosen:** Python 3.10+ standard library only
**Rejected:** Requests, BeautifulSoup, Rich, Click, Pydantic
**Why:** Zero-install means the user runs `python -m billsage` immediately after cloning. Regex-based parsing and dataclasses handle all current needs. Rich would prettify terminal output but adds a dep — we use plain formatted strings instead. If web search integration is needed later, that can be a separate module with optional deps.

## 3. Dataclass models (not dicts, not ORM)

**Chosen:** Python `@dataclass` for all data models
**Rejected:** Plain dicts, SQLAlchemy ORM, Pydantic BaseModel
**Why:** Dataclasses give type safety, IDE autocomplete, and `@property` computed fields without pulling in Pydantic. Dicts are too error-prone for a multi-agent pipeline where each agent passes structured data. An ORM is overkill — there's no database.

## 4. Agent-per-file module separation

**Chosen:** One Python module per agent (`scanner.py`, `comparer.py`, `calculator.py`, `negotiator.py`)
**Rejected:** Monolithic single file, one class per file in a flat module
**Why:** Each agent has distinct responsibilities with different test suites. Module-per-agent keeps imports clean, makes tests easy to find, and lets future agents be added as new files without touching existing ones.

## 5. Orchestrator pattern (not agent-to-agent chaining)

**Chosen:** Central `BillSageOrchestrator` that calls agents in sequence
**Rejected:** Agents calling each other directly, message queue between agents
**Why:** Direct agent-to-agent calls create tight coupling and circular dependencies. A message queue (Redis/PubSub) is over-engineered for a single-threaded pipeline. The orchestrator gives a single entry point, clear failure boundaries, and easy testability — mock one agent at a time.

## 6. Regex-based bill parsing (not LLM-based)

**Chosen:** Pattern-matching and regex extraction in `BillScannerAgent`
**Rejected:** Calling an LLM API to parse each bill description
**Why:** Bill descriptions follow predictable patterns (provider, dollar amount, plan name). Regex is instant, free, and works offline. An LLM call would add latency, cost, and an API dependency for a task that doesn't need natural language understanding — just structured extraction from semi-structured text.

## 7. Static market rate data (not live API scraping)

**Chosen:** Curated rate tables embedded in `MarketComparerAgent`
**Rejected:** Web scraping provider sites, calling rate comparison APIs
**Why:** Scraping is fragile (ToS violations, DOM changes, blocking) and rate APIs are often paid or geo-restricted. Static tables give reliable, instant answers for the most common providers. The data is documented as approximate and time-sensitive — users verify before acting.

## 8. Annual savings as primary metric (not monthly)

**Chosen:** Primary output shows annual savings, monthly as secondary
**Rejected:** Monthly-only display
**Why:** Annual savings is the number that motivates action — "$240/year" sounds more significant than "$20/month". Both are shown, but the recommendation and summary emphasize annual figures.

## 9. JSON output option for piping

**Chosen:** `--json` flag and `--output` file path
**Rejected:** Always-human-readable, no structured output
**Why:** JSON output enables integration with other tools (dashboards, scripts, automation). A user can `python -m billsage --json "..." | jq '.savings.max_annual_savings'` to extract just the savings number.

## 10. Switching difficulty heuristic (not hardcoded)

**Chosen:** Rules-based switching difficulty: contract >6mo = hard, 1-6mo = medium, none = easy
**Rejected:** Always "easy", always ask user, lookup table per provider
**Why:** Contract length is the primary factor in switching difficulty. Rules cover the common cases without hardcoding per-provider policies. The heuristic is documented so users know it's approximate.

## 11. Examples via `--example` flag (not separate scripts)

**Chosen:** Built-in example data in `utils.py` with `--example internet|mobile|electricity`
**Rejected:** Separate example script files, README-only examples
**Why:** Built-in examples let users try the tool immediately without typing a full bill description. Three examples cover the most common bill types. Adding more is a one-line dict entry.

## 12. Tests use setup_method (not pytest fixtures)

**Chosen:** Class-based tests with `setup_method` (compatible with both unittest and pytest)
**Rejected:** Pytest-only fixtures, pure unittest.TestCase
**Why:** `setup_method` works with both `python -m pytest` and `python -m unittest discover`. Gives flexibility in CI without locking into a single test runner. The tests are simple enough that fixture injection adds complexity without benefit.

## 13. Negotiator builds scripts from templates (not LLM-generated)

**Chosen:** Template-based script construction with provider-specific fields
**Rejected:** Calling LLM API to generate custom scripts
**Why:** Retention scripts follow a proven structure: opener → leverage → key points → close. Templates ensure every script covers the critical elements. An LLM might produce more creative scripts but adds cost, latency, and unpredictability — the last thing you want when you're on a call with a retention agent.

## 14. No database or persistent storage

**Chosen:** In-memory pipeline, optional JSON file export
**Rejected:** SQLite database, JSON file store, cloud sync
**Why:** Bill analysis is a one-shot operation — the user runs it, gets results, and acts on them. Persisting bills adds complexity (schema management, data cleanup, privacy concerns) without clear benefit. The `--output` flag lets users save reports they want to keep.

## 15. ServiceType enum (not freeform strings)

**Chosen:** `ServiceType` enum with 9 categories
**Rejected:** Freeform string tags, single "bill" type
**Why:** The enum enables service-specific logic: mobile comparisons look different from electricity comparisons. String tags would need validation everywhere. Nine types cover the common recurring bills without being overly granular. Adding a new type is one line in the enum.
