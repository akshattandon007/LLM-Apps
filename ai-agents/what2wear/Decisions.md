# Decisions.md — What2Wear

## What is What2Wear?
A CLI tool that tells you exactly what to wear today based on live weather data — specific garment suggestions for top, bottom, footwear, outerwear, and accessories.

---

## Decision 1: CLI vs Web App
**Chosen:** CLI (Python argparse)
**Rejected:** Flask web app, Streamlit dashboard
**Why:** CLI is faster to build, requires no hosting, works headless on a VPS, and can be easily extended with a web UI later. The target user (daily morning routine) works perfectly with a one-line terminal command.

## Decision 2: Python vs Go/Rust
**Chosen:** Python 3
**Rejected:** Go (faster, single binary), Rust (memory-safe, fast)
**Why:** Python has best-in-class HTTP client libraries (httpx), fastest development cycle, and zero compilation step. The app is I/O-bound (API calls) not CPU-bound, so Python's speed is adequate. No dependency on system packages.

## Decision 3: Pure Rule Engine vs LLM-Powered
**Chosen:** Pure rule engine (deterministic temperature bands + weather modifiers)
**Rejected:** GPT/Claude to generate outfit text, heuristic ML model
**Why:** Deterministic rules are auditable, testable, and predictable. No API costs. No latency from LLM calls. The outfit logic is straightforward (temperature ranges × precipitation × wind × UV) — no need for AI. A rule engine also works offline after weather data is fetched.

## Decision 4: Open-Meteo vs WeatherAPI / OpenWeatherMap
**Chosen:** Open-Meteo
**Rejected:** WeatherAPI (requires API key, rate limits), OpenWeatherMap (requires API key, paid tiers)
**Why:** Open-Meteo is completely free with no API key required, has excellent accuracy (uses national weather service data), covers the entire globe, and has a simple REST API. The geocoding endpoint is also free and no-auth.

## Decision 5: Apparent Temperature vs Actual Temperature for Band Selection
**Chosen:** Apparent (feels-like) temperature
**Rejected:** Actual air temperature
**Why:** Apparent temperature accounts for wind chill and heat index — it tells you what it *actually feels like* outside, which is what matters for clothing. A 15°C day with 40 km/h wind feels like 10°C and you'll want a jacket.

## Decision 6: Temperature Bands (Discrete) vs Continuous Function
**Chosen:** 8 discrete temperature bands with specific ranges
**Rejected:** Continuous linear interpolation of clothing weight/thickness
**Why:** Discrete bands map naturally to real clothing choices — there's no meaningful difference between 19°C and 20°C, but a big difference between 10°C and 15°C (need vs don't-need a jacket). Bands are easier to maintain, test, and tune. Each band has curated garment suggestions rather than algorithmic generation.

## Decision 7: Weather Modifier Stacking Order
**Chosen:** Rain → Snow → Wind → UV → Humidity (last wins for outerwear)
**Rejected:** Alphabetical, priority-based scoring
**Why:** Safety-critical modifiers (rain/snow) should take precedence over comfort modifiers (UV/humidity). The stacking order ensures that if it's both raining and windy, the rain jacket also gets a windproof recommendation. Outerwear is overridden by rain first, then wind if stronger.

## Decision 8: `set_client()` Injection Pattern for Testability
**Chosen:** Module-level `_client` variable with `set_client()` setter
**Rejected:** Dependency injection via constructor, global mock patching
**Why:** httpx doesn't have a test mode — you'd need to mock at the `httpx.Client` level which is brittle. The `set_client()` pattern allows injecting a mock `httpx.Client` that returns canned responses, making tests deterministic, fast, and network-independent. Matches the proven pattern from earlier projects (SunGuard, safehome).

## Decision 9: Package Structure (flat vs nested)
**Chosen:** Nested package: `what2wear/` with `cli.py`, `weather.py`, `rules.py`, `outfit.py`, `models.py`
**Rejected:** Single monolithic `main.py`, flat `lib/` directory
**Why:** Separation of concerns — weather API client, outfit rules engine, CLI presentation, data models, and orchestration are all independently testable and maintainable. The `__main__.py` entry point allows `python -m what2wear` invocation.

## Decision 10: Geocoding Error Handling
**Chosen:** Return `None` for not-found locations, raise `RuntimeError` for API errors
**Rejected:** Return default location (London), raise custom exceptions
**Why:** A `None` return is unambiguous — the caller knows the city wasn't found and can show a helpful error. Using `RuntimeError` for API failures (timeout, HTTP error) is simple and doesn't require defining custom exception hierarchies for a small project.

## Decision 11: Output Format — Rich Terminal vs Plain Text
**Chosen:** ANSI-coloured terminal output with `--no-colour` fallback
**Rejected:** JSON-only output, HTML, plain text without colour
**Why:** Colour makes the output scannable and pleasant in a terminal (headers in cyan, labels in white, sub-headers in yellow). The `--no-colour` flag ensures it works in CI, cron, or non-TTY environments. JSON can be added as `--json` later if needed.

## Decision 12: Accessory Deduplication Strategy
**Chosen:** Ordered set (first-occurrence wins, case-insensitive)
**Rejected:** `set()` with sorted output, post-hoc manual dedup
**Why:** Preserving insertion order means base-band accessories come first (e.g., "sunglasses" from the Warm band), then weather-modifier accessories are appended. Deduplicating case-insensitively prevents "Sunglasses" and "sunglasses" from appearing twice. This keeps output clean and readable.

## Decision 13: Weather Data Freshness
**Chosen:** Live fetch every invocation (no caching)
**Rejected:** Cache weather for N minutes, store in SQLite
**Why:** The tool is invoked once per day per user — caching adds complexity with minimal benefit. Open-Meteo has generous rate limits and responds in <500ms. If the tool gains popularity, a simple TTL cache (e.g., `~/.what2wear/cache.json`) can be added later.

## Decision 14: Dependency Strategy
**Chosen:** Minimal deps — only `httpx` for HTTP + `pytest` for testing
**Rejected:** `requests` (older, blocking), `rich` (pretty output but heavy dep), `click` (argparse is stdlib)
**Why:** Fewer dependencies means fewer breakages. `httpx` is the modern HTTP client with timeout support and easy mocking. `argparse` is stdlib — no extra dep for CLI parsing. `rich` is nice but adds 10+ sub-dependencies for what is essentially colour codes and formatting.
