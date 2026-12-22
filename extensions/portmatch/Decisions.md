# Decisions.md — PortMatch

## 1. CLI tool vs Web app

**Chosen:** CLI tool (Python argparse)
**Rejected:** Web app (Flask/Streamlit), mobile app
**Why:** The target audience is everyday travelers who can run a one-liner. A CLI is buildable in a day, has zero deployment cost, and works offline. A web app would need hosting, a domain, and ongoing maintenance — overkill for a focused utility.

## 2. Language: Python vs Go vs Node

**Chosen:** Python 3.10+
**Rejected:** Go (binary distribution), Node.js (npm install required)
**Why:** Python is already in the Hermes runtime. Zero additional dependencies needed (stdlib only). Go would produce a single binary but adds build complexity. Node adds a dependency manager step. Python's `argparse` and `json` modules handle everything we need.

## 3. Local database vs API calls

**Chosen:** Bundled JSON file (~23KB, 200+ countries)
**Rejected:** External API (OpenChargeMap, REST Countries), web scraping
**Why:** A local database works entirely offline — critical for travelers who may not have internet abroad. No API keys, no rate limits, no service downtime. The data changes rarely (countries change plug standards once a decade), so a bundled file is practical.

## 4. Country key format: slug vs ISO code vs full name

**Chosen:** Slug keys (e.g. `united-kingdom`) with fuzzy name matching
**Rejected:** ISO 3166-1 alpha-2 codes (`GB`, `TH`), full English names only
**Why:** Slugs are readable in code and URLs. The fuzzy matcher handles case-insensitive and partial name searches ("america" → "United States"), so users don't need to know exact ISO codes. ISO codes would add a second lookup layer without benefit.

## 5. Plug type representation

**Chosen:** Single-letter codes (A, B, C, ... O) with lookup table
**Rejected:** Full descriptions, numeric codes
**Why:** Plug types are universally identified by their letter code (IEC 60906 standard). The letter is compact in JSON and unambiguous. Human descriptions are generated on-the-fly via `get_plug_description()`.

## 6. Voltage handling: range vs single value

**Chosen:** Voltage as a single nominal value per country with min/max range per device
**Rejected:** Both as ranges, both as single values
**Why:** Countries have a nominal voltage (e.g., 230V), but devices have a rated range (e.g., 100-240V). The match check is: `device_min ≤ country_voltage ≤ device_max`. This matches how manufacturers label devices and how travelers think about it.

## 7. Device presets vs fully custom devices

**Chosen:** 12 common device presets + custom device support
**Rejected:** Only presets, only custom input
**Why:** Most travelers carry the same 3-5 devices (phone, laptop, hair dryer). Presets with known voltage ranges give instant answers. Custom device flags (`--plug`, `--vmin`, `--vmax`) handle edge cases without needing to edit code.

## 8. Module separation: database vs matcher vs CLI

**Chosen:** Three modules with single responsibility
- `database.py` — data loading, country lookup, device presets
- `matcher.py` — matching logic, result types
- `cli.py` — argument parsing, output formatting
**Rejected:** Monolithic single file
**Why:** Separation lets us test each layer independently. `matcher.py` has no I/O — it's pure logic with dataclasses. `database.py` is the only module that reads from disk. `cli.py` is the only module that touches `sys.stdout`. This makes testing trivial (mock the database, test the matcher in isolation).

## 9. Test framework: unittest vs pytest

**Chosen:** unittest (stdlib)
**Rejected:** pytest (external dep)
**Why:** unittest comes with Python — zero install, zero config. The test suite is straightforward (no fixtures, no parametrization needed at scale). If the project grows, pytest can be added later.

## 10. Output format: colored vs plain text

**Chosen:** Plain UTF-8 text with emoji indicators (✅, ⚠️, ❌, 💡)
**Rejected:** ANSI color codes, HTML, JSON
**Why:** Emoji renders in virtually every terminal and messaging app (including Telegram where the cron delivers reports). ANSI colors may not render in all environments. JSON is machine-readable but not user-friendly. The emoji system gives clear visual status without any library dependencies.

## 11. `--list-countries` vs separate `portmatch countries` subcommand

**Chosen:** `--list-countries` flag
**Rejected:** Subcommand (`portmatch countries`)
**Why:** The tool has a single primary action (check a country). A flag is simpler to discover (`--help` shows it) and avoids building a subcommand parser for what's essentially a data browser.

## 12. Frequency field: included but not checked

**Chosen:** Store frequency in the database, display it, but don't check it in matching
**Rejected:** Omit frequency entirely, or check it for motor compatibility
**Why:** Frequency (50Hz vs 60Hz) only matters for devices with AC motors (clocks, fans, some kitchen appliances). Most modern electronics (phone chargers, laptops) are frequency-agnostic. Storing it for reference without enforcing a match avoids false positives while keeping the data complete. A future `--strict` flag could enable frequency checking.

## 13. Package structure: flat vs namespace

**Chosen:** Flat package (`portmatch/` with `__init__.py`)
**Rejected:** Namespace package, src-layout
**Why:** A flat package works with `pip install -e .` and `python -m portmatch.cli`. src-layout adds complexity for a single-module tool. The package includes data files via `package_data` in `setup.py`.

## 14. Error handling for unknown countries

**Chosen:** Friendly error message with suggestions
**Rejected:** Silent failure, stack trace, empty output
**Why:** A user who types `portmatch thialand` (typo) should get guidance, not a crash. The `--search` and `--list-countries` options are surfaced in the error message so the user can self-correct without reading docs.
