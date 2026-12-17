# Decisions — BarcodeLookup

## 1. Python CLI (not web app, not GUI)
- **Chosen:** Single-file Python CLI tool with argparse
- **Rejected:** Flask/FastAPI web app (overkill for a lookup utility); Tkinter/PyQt GUI (adds 50MB+ dependencies, no terminal use); browser extension (requires Manifest V3, cross-browser maintenance)
- **Why:** A CLI tool is the fastest path to working software. Zero install friction (just `python3 barcodelookup.py`), composable with pipes (`--json`), and usable in scripts. Everyday people can run it in a terminal — the same place they run `pip` and `python`.

## 2. Open Food Facts API (not proprietary barcode database)
- **Chosen:** Open Food Facts — fully open data, no API key, no rate limits for reasonable use
- **Rejected:** BarcodeLookup.com API (paid, $50/mo); UPC Database (limited coverage, requires key); Scraping Amazon (ToS violation, fragile); Building a local barcode DB (1.5M+ products impossible to self-host)
- **Why:** Open Food Facts is the Wikipedia of food products — community-maintained, 1.5M+ products, completely free, no auth. It's the only option that makes this tool free to run forever.

## 3. Zero runtime dependencies (stdlib only)
- **Chosen:** `urllib.request` from Python stdlib instead of `requests`
- **Rejected:** `requests` (adds an install step, 100KB+ dependency); `httpx` (async overkill); `aiohttp` (even heavier)
- **Why:** The tool makes one simple GET request. `urllib.request` handles it fine. Zero dependencies means `python3 barcodelookup.py` just works on any machine with Python 3.6+. No pip install, no virtualenv, no dependency hell.

## 4. File-based JSON cache (not database, not in-memory)
- **Chosen:** Per-barcode JSON files in `~/.cache/barcodelookup/` with 24-hour TTL
- **Rejected:** SQLite (adds complexity, overkill for simple key-value); Redis (requires a server); In-memory dict (lost between runs); No cache (wastes API calls, slower for repeated lookups)
- **Why:** File-based caching is simple, survives between runs, and requires no external services. JSON files are human-readable for debugging. 24h TTL ensures data stays reasonably fresh without excessive API calls.

## 5. Single-file architecture (not multi-module)
- **Chosen:** All logic in `barcodelookup.py` with well-separated functions/sections
- **Rejected:** Split into `lookup.py`, `cache.py`, `models.py`, `cli.py` (over-engineered for a 400-line tool); Package with `setup.py` (adds install complexity for end users)
- **Why:** For a single-purpose utility under 500 lines, multiple files add import overhead and navigation friction. The code is organized into clear sections (Configuration, Data Model, Cache Layer, API Layer, CLI) within one file — easy to read, easy to modify.

## 6. Data classes over plain dicts
- **Chosen:** `Product` class with typed properties and computed fields
- **Rejected:** Raw dicts everywhere (no validation, no computed fields, no discoverability); `dataclass` (same benefit, but more boilerplate for computed properties); Pydantic (heavy dependency)
- **Why:** A `Product` class provides a single source of truth for the data model. Properties like `nutriscore_display` and `has_ingredients` encapsulate formatting logic. The class is testable and self-documenting.

## 7. --compare mode with side-by-side columns (not separate lookups)
- **Chosen:** Dedicated `--compare A B` command with formatted side-by-side output
- **Rejected:** User runs two separate lookups and compares manually (poor UX); JSON output piped to a diff tool (too technical); Web-based comparison (out of scope)
- **Why:** Comparing two products is the #2 use case after single lookups. A dedicated mode with aligned columns, nutrition side-by-side, and ingredient previews makes it genuinely useful in a grocery aisle.

## 8. JSON output mode for scripting
- **Chosen:** `--json` flag outputs structured JSON for single and compare modes
- **Rejected:** Always text (breaks scripting use cases); XML (over-engineered); CSV (poor for nested nutrition data)
- **Why:** JSON is the universal interchange format. Users can pipe to `jq`, feed into other tools, or build their own UI on top. It adds 3 lines of code and unlocks unlimited integration possibilities.

## 9. Normalized barcode input (no strict format validation)
- **Chosen:** Strip whitespace, pass whatever the user types to the API
- **Rejected:** Validate EAN-13 checksum (rejects valid UPCs and GTINs with different lengths); Require exactly 13 digits (Open Food Facts supports GTIN-8, GTIN-12, GTIN-13); Auto-add leading zeros (ambiguous)
- **Why:** Open Food Facts handles format normalization. If the product exists, it returns data. If not, the user gets a clear "not found" message. This keeps the tool flexible for different barcode standards worldwide.

## 10. No install script or pip packaging
- **Chosen:** The tool runs directly as `python3 barcodelookup.py`
- **Rejected:** `setup.py`/`pyproject.toml` with entry point (adds packaging overhead, requires `pip install -e .`); Shell wrapper script (another file to maintain); Homebrew formula (macOS-only)
- **Why:** The tool is a single script with zero dependencies. Making users run `pip install` before using it adds friction with zero benefit. The shebang line makes it directly executable. If users want to alias it, they can `alias barcodelookup=/path/to/barcodelookup.py`.

## 11. User-Agent header for API politeness
- **Chosen:** Custom User-Agent identifying the tool and repo
- **Rejected:** Default Python User-Agent (some APIs block it); No User-Agent (rude to the free API provider)
- **Why:** Open Food Facts is a volunteer-run project. A descriptive User-Agent helps them understand their traffic and contact us if there's an issue. It's basic API citizenship.

## 12. Error messages to stderr, data to stdout
- **Chosen:** Warnings and errors go to stderr; product data goes to stdout
- **Rejected:** Everything to stdout (breaks piping); Everything to stderr (confusing); Silent failures (bad UX)
- **Why:** This is the Unix convention. It means `barcodelookup --json 123 | jq .product_name` works even if there's a network warning. Errors don't contaminate the data stream.

## 13. 15-second API timeout
- **Chosen:** 15-second timeout for API requests
- **Rejected:** No timeout (script hangs forever on slow network); 5 seconds (too aggressive for some regions); 60 seconds (too long for a CLI tool)
- **Why:** 15 seconds balances reliability with responsiveness. Open Food Facts is usually fast (<1s), but their free infrastructure can be slow. If it takes longer than 15s, something is wrong — better to fail fast and let the user retry.

## 14. Caching disabled with `--no-cache` flag
- **Chosen:** Cache on by default, opt-out with `--no-cache`
- **Rejected:** No cache at all (wasteful for repeated lookups); Cache off by default (worse UX, slower); `--force-refresh` instead of `--no-cache` (semantically equivalent, but more keystrokes)
- **Why:** Caching is invisible when it works — the user gets instant results. The flag is there for power users who want fresh data (e.g., checking if a product was just added to the database).
