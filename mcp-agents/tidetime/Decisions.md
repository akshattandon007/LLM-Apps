# Decisions.md — TideTime

## 1. **API Choice: NOAA Tides & Currents over WorldTides or Stormglass**
- **Problem:** Needed a tide data source with broad US coverage.
- **Options:** NOAA (free, no key), WorldTides (free tier, 500/day), Stormglass (paid after 100/day).
- **Decision:** NOAA — completely free, no API key, no rate limit on reasonable use, authoritative source.
- **Rejected alternatives:** WorldTides requires registration; Stormglass requires payment for useful volume.

## 2. **MCP Framework: FastMCP over raw stdio MCP or Express-like**
- **Problem:** Need to expose tide data as MCP tools.
- **Options:** FastMCP (decorator-based), raw stdio protocol, or build from scratch.
- **Decision:** FastMCP — clean decorator API, handles protocol, typing, and transport. Fast to develop.
- **Rejected alternatives:** Raw protocol is too verbose; building from scratch duplicates effort.

## 3. **Station Database: Curated dict over dynamic OSM queries**
- **Problem:** Need to map city names to NOAA station IDs.
- **Options:** Curated lookup table, Overpass API queries, NOAA's station web service.
- **Decision:** Curated dict of ~60 key US coastal locations — fast, zero-network, no rate limits.
- **Rejected alternatives:** Dynamic queries add latency and failure points; NOAA's station list API returns 300+ stations with inconsistent naming.

## 4. **Async HTTP over sync requests**
- **Problem:** MCP server may handle concurrent requests.
- **Options:** httpx.AsyncClient, requests (sync), aiohttp.
- **Decision:** httpx.AsyncClient — async-native, familiar API, well-tested.
- **Rejected alternatives:** requests blocks the event loop; aiohttp is heavier for this use case.

## 5. **Datum default: MLLW over MSL**
- **Problem:** Which vertical datum for tide heights?
- **Options:** MLLW (standard for tide tables), MSL (mean sea level).
- **Decision:** MLLW — used by NOAA for published tide predictions, matches every tide table app.
- **Rejected alternatives:** MSL is less common in consumer tide information.

## 6. **Units: English default over metric**
- **Problem:** Default unit system.
- **Options:** English (feet), metric (meters).
- **Decision:** English (feet) default — US coastal audience expects feet for tides. Metric available as option.
- **Rejected alternatives:** Metric-only would confuse primary US audience.

## 7. **Prediction interval: hilo over 6-minute**
- **Problem:** Which data granularity to fetch.
- **Options:** hilo (high/low times/levels), 6-minute (full curve).
- **Decision:** hilo — what most people want (when's high tide, how high). 6-minute data is too verbose.
- **Rejected alternatives:** 6-minute data is useful for graphing but overwhelming in text output.

## 8. **Single-file server vs modular**
- **Problem:** Project organization.
- **Options:** Single server.py with everything, or separated modules.
- **Decision:** Three modules — stations.py (data), tide_api.py (API client), server.py (MCP tools). Clear separation of concerns.
- **Rejected alternatives:** Single file gets too large; more files add complexity without benefit.

## 9. **Date handling: python-dateutil over manual parsing**
- **Problem:** Need robust date parsing for user input.
- **Options:** python-dateutil, datetime.strptime, arrow.
- **Decision:** datetime.strptime for known formats + python-dateutil for fuzzy parsing — minimal deps.
- **Rejected alternatives:** Arrow adds a dependency for little benefit; manual parsing is fragile.

## 10. **Error handling: Graceful messages over exceptions**
- **Problem:** What happens when NOAA API fails or location not found.
- **Options:** Return descriptive error strings, raise exceptions, return None.
- **Decision:** Return descriptive strings from tools — MCP tools should always return useful text.
- **Rejected alternatives:** Exceptions crash the tool call; None requires caller to check.

## 11. **Location key format: lowercase_snake over mixed case**
- **Problem:** How users reference locations.
- **Options:** lowercase with underscores (boston, san_francisco), mixed case (Boston, San Francisco).
- **Decision:** Accept any case/space/underscore variant and normalize — user-friendly.
- **Rejected alternatives:** Requiring exact keys is frustrating; we normalize input.

## 12. **Single-day default over multi-day**
- **Problem:** Default prediction window.
- **Options:** 1 day, 3 days, 7 days.
- **Decision:** 1 day (today) by default, with `days` parameter for longer windows.
- **Rejected alternatives:** Multi-day default uses more API calls and overwhelms users with data.

## 13. **No caching layer**
- **Problem:** Should we cache NOAA responses?
- **Options:** In-memory cache with TTL, no cache, disk cache.
- **Decision:** No cache — NOAA responses are small and fast; caching adds complexity. Revisit if rate issues arise.
- **Rejected alternatives:** Cache invalidation is hard; NOAA data updates infrequently but unpredictably.

## 14. **README first over docstrings only**
- **Problem:** How users discover functionality.
- **Options:** Comprehensive README, only code docstrings, wiki.
- **Decision:** README with examples + docstrings on every tool function — both serve different audiences.
- **Rejected alternatives:** Only docstrings hides info from non-developers; wiki is overkill for a single-agent project.
