# Decisions — AirCheck MCP Server

## 1. Air Quality API: Open-Meteo vs EPA AirNow vs IQAir
**Decision:** Open-Meteo Air Quality API (free, no auth, no rate limit for non-commercial)
**Rejected:**
- **EPA AirNow** — Requires US-only data and an API key. No global coverage.
- **IQAir** — Requires API key with limited free tier (500 calls/day). Paid beyond that.
- **WAQI (World Air Quality Index)** — Free tier is limited, requires API key, documentation is sparse.
**Rationale:** Open-Meteo is fully free, requires no API key, covers the entire globe, and returns both US AQI and European AQI in a single call.

## 2. Project placement: Standalone repo vs MCP category
**Decision:** Place under `/data/LLM-Apps/mcp-agents/aircheck/` as an MCP server
**Rejected:**
- **Standalone GitHub repo** — The user's PAT may lack create-repo scope.
- **AI Agents category** — This is an MCP tool, not an agent.
**Rationale:** AirCheck is an MCP server connecting to a real-world service, which fits the mcp-agents category definition.

## 3. MCP Framework: FastMCP vs low-level server vs custom stdio
**Decision:** FastMCP (from `mcp.server.fastmcp`)
**Rejected:**
- **Low-level `mcp.server.Server`** — More boilerplate, manual tool registration, request/response handling.
- **Custom stdio server** — Would need to implement the full MCP protocol from scratch.
**Rationale:** FastMCP provides the simplest development experience with async tool decorators, type validation, and stdio transport out of the box.

## 4. Python HTTP client: httpx vs aiohttp vs requests
**Decision:** httpx (async)
**Rejected:**
- **aiohttp** — Requires separate installation, more complex session management.
- **requests** — Synchronous only; would block the async MCP event loop.
**Rationale:** httpx is already listed as a dependency in the FastMCP install, is async-native, and has a clean API for HTTP GET requests.

## 5. Health advisory: US AQI vs European AQI as primary
**Decision:** US AQI as primary health advisory, EU AQI as secondary
**Rejected:**
- **European AQI only** — Less granular (bucketed 0-100 not 0-500); fewer people know it.
- **Both equally** — Confusing; one should be the default recommendation basis.
**Rationale:** US AQI has a 0-500 scale that's widely referenced globally. European AQI is shown alongside for familiarity in EU regions.

## 6. Tool structure: Monolithic vs decomposed tools
**Decision:** Three focused tools (`get_current_air_quality`, `get_air_quality_forecast`, `check_activity_safety`)
**Rejected:**
- **Single combined tool** — Too many parameters; forces forecast fetches when only current data is needed.
- **Four+ tools** — Unnecessary granularity; `check_activity_safety` reuses the current AQ data call.
**Rationale:** Three tools cover the main use cases (current check, planning ahead, activity guidance) without over-fragmentation.

## 7. Activity safety: Fixed categories vs free-form activity input
**Decision:** Fixed activity categories with descriptive labels
**Rejected:**
- **Free-form text** — Hard to map to safety levels; risk of meaningless recommendations.
- **Single "outdoor activity" tool** — Doesn't account for exertion level differences.
**Rationale:** Pre-defined categories (running vs walking vs sensitive groups) allow calibrated recommendations based on exertion and sensitivity.

## 8. Pollutant thresholds: WHO guidelines vs EPA breakpoints
**Decision:** WHO air quality guideline thresholds for PM2.5 and PM10 descriptions
**Rejected:**
- **EPA breakpoints** — More complex (vary by averaging period). Overkill for consumer-facing tool.
- **No description** — Returning raw µg/m³ numbers without context is less useful.
**Rationale:** WHO guidelines are internationally recognized and simple enough for a general audience.

## 9. Forecast window: 5-day vs 7-day vs 3-day
**Decision:** 5-day forecast (Open-Meteo default)
**Rejected:**
- **7-day** — Not available from Open-Meteo AQ model; longer forecasts are unreliable.
- **3-day** — Too short for trip/activity planning.
**Rationale:** 5 days is the native forecast horizon of the Open-Meteo atmospheric composition model.

## 10. AQI categories: Emoji vs numeric only vs color codes
**Decision:** Emoji prefixes + descriptive text (not color codes)
**Rejected:**
- **Numeric only** — Not intuitive; users don't know what AQI 85 means.
- **Color codes** — MCP returns text, not UI; color is meaningless in plain text or terminal.
**Rationale:** Emoji + category name (e.g. "⚠️ Moderate") provides instant readability in any MCP client.

## 11. Error handling: Graceful message vs silent failure vs retry
**Decision:** Return formatted error message with context
**Rejected:**
- **Silent failure** — Returns nothing; user doesn't know if the location is wrong or the API is down.
- **Automatic retry** — Adds complexity; API unavailability is usually transient but retries don't help with wrong coordinates.
**Rationale:** A clear error message allows the user to correct coordinates or try again later.

## 12. Package structure: src-layout vs flat layout
**Decision:** src-layout (`src/aircheck/`)
**Rejected:**
- **Flat layout** (`aircheck/`) — Works for simple packages but conflicts when running tests with `pytest tests/`.
**Rationale:** src-layout is the modern Python packaging standard; avoids import confusion during testing. We'll restructure to flat layout after testing for local dev convenience.

## 13. Dependency management: pyproject.toml vs requirements.txt
**Decision:** Both (pyproject.toml for pytest config, requirements.txt for pip install)
**Rejected:**
- **pyproject.toml only** — Requires `pip install -e .` for development; not always convenient.
- **requirements.txt only** — No pytest config without setup.cfg.
**Rationale:** Alembic pattern: pyproject.toml handles test configuration; requirements.txt is for runtime deps.

## 14. Debug logging: Enable vs disable
**Decision:** No debug logging in production code
**Rejected:**
- **Enabled with flag** — Adds code complexity; debug info isn't useful in MCP tool output.
- **Python logging module** — Overkill for a single-file tool; would add noise without MCP client support.
**Rationale:** Keep the code clean. Failed requests return clear error messages directly to the user.