# Decisions.md — PricePer

## 1. Language: Python over Node.js / Go
**Chosen:** Python 3 (stdlib only)
**Rejected:** Node.js (npm dependency overhead), Go (compile step, heavier dev loop)
**Why:** The problem is pure string parsing + arithmetic — zero I/O, zero concurrency. Python's stdlib regex module and dataclasses are sufficient. No virtual environment needed beyond what the repo already provides.

## 2. CLI over Web UI / GUI
**Chosen:** Terminal CLI (argparse)
**Rejected:** Web form (requires server or browser), GUI (tkinter/PyQt — overkill)
**Why:** Shopping comparisons happen ad-hoc — the user types a command or pipes in data. A CLI is pipeable, scriptable, and instantly available. No browser tab management needed.

## 3. Package structure over monolithic script
**Chosen:** `priceper/` package with submodules (parser, units, compare, display, __main__)
**Rejected:** Single `priceper.py` script with all logic inline
**Why:** Each module has a single responsibility — parser handles input, units handles conversion, compare handles ranking, display handles output. Testable in isolation, readable at a glance, and easy to extend (e.g. adding a new unit or output format doesn't touch the parser).

## 4. Regex-based parsing over NLP / ML
**Chosen:** Ordered regex patterns with named capture groups
**Rejected:** spaCy / LLM-based extraction, or hand-written character-by-character parser
**Why:** Price strings follow a small, predictable set of patterns (e.g. "$X for Y unit", "Y unit at $X", "$X/Y unit"). Regex is deterministic, zero-dependency, and fast. An LLM would be massive overkill and introduce latency and cost. The ordered pattern list with fallthrough handles real-world variation without ambiguity.

## 5. Price-per-reference-unit over price-per-original-unit
**Chosen:** Normalise to price per 100g, per 100ml, per item
**Rejected:** Price per 1g / 1ml (tiny decimals), price per kg / L (large numbers for small packages)
**Why:** Per-100g is the standard used on EU/nutrition labels — familiar to most shoppers. It avoids both `$0.0004/g` (hard to read) and `$40/kg` (less intuitive for a 200g jar). For volume, per-100ml mirrors the same logic. For count, per-item is natural.

## 6. No external dependencies (pure stdlib)
**Chosen:** Python stdlib only: `re`, `argparse`, `unittest`, `dataclasses`, `sys`
**Rejected:** `pint` (unit conversion library), `quantulum3` (quantity parser), `click` (CLI framework), `tabulate` (table output)
**Why:** The conversion tables for mass/volume are small (10-15 entries each). Adding Pint would be a 200KB dependency for what amounts to 3 multiplication tables. Argparse is sufficient for the simple CLI. Stdlib unittest works fine. Zero-dependency means the tool works in any Python 3.9+ environment with no setup step.

## 7. Interactive mode as convenience, not primary interface
**Chosen:** `-i` flag for line-by-line entry; primary mode is positional args
**Rejected:** Interactive-only design, or TUI (textual/tcod)
**Why:** The primary use case is quick ad-hoc comparisons — you type `priceper "$4.99/12oz" "3/$12"` and get the answer. Interactive mode exists for when you have multiple items in front of you and want to enter them one by one without crafting a command line. A full TUI would be visual overkill for a tool that outputs 5 lines of text.

## 8. ANSI color as optional enhancement
**Chosen:** Green for best value, red for worst, dim for metadata; auto-disabled when stdout is not a TTY; `--no-color` flag
**Rejected:** Always-color (breaks piped output), no color at all (less scannable)
**Why:** The best-value row should be instantly visible. Colors auto-disable when piping to a file or another command, so machine parsing is unaffected.

## 9. Currency-agnostic (display only)
**Chosen:** Parse `$`, `£`, `€` as display symbols attached to the entry; no conversion
**Rejected:** Real-time FX conversion (needs API), assuming all prices are in USD
**Why:** A unit-price comparison only makes sense within the same currency. If you're shopping in the UK you see £ prices; in the US you see $. Cross-currency comparison is an entirely different use case with compliance and rate-fetching complexity. Keep it simple: the currency symbol is preserved and displayed but never used in arithmetic.

## 10. Graceful error handling over silent skip
**Chosen:** `ValueError` with descriptive message for unparseable strings; printed to stderr; non-zero exit code
**Rejected:** Silently skipping bad entries, or crashing with a traceback
**Why:** A typo in a price string shouldn't produce silently wrong results. The error tells the user exactly which string failed and why, and the tool still processes valid entries (if run from a pipe).

## 11. unittest over pytest
**Chosen:** `unittest.TestCase` with stdlib test runner
**Rejected:** pytest (external dependency), doctest (too limited)
**Why:** Stdlib unittest is available everywhere Python is installed. The test suite is small (3 test files, ~20 test cases) — pytest fixtures and plugins would be unused overhead.

## 12. `python3 -m priceper` entry point over pip-installable package
**Chosen:** `__main__.py` so `python3 -m priceper` works from the directory; no `setup.py`/`pyproject.toml`
**Rejected:** Full pip packaging with `pyproject.toml`, entry_points console_scripts
**Why:** The tool lives inside the LLM-Apps monorepo under `extensions/`. It doesn't need to be pip-installable — the user runs it via path or `python3 -m`. If standalone distribution is needed later, adding `pyproject.toml` is a 5-minute job.

## 13. No configuration file
**Chosen:** Stateless design — all input is on the command line
**Rejected:** JSON config for default currency, preferred unit, color preferences
**Why:** There's nothing to configure. Currency is detected per-input. Color is auto-detected. Unit preferences don't apply — the tool normalises everything to standard references. A config file would add complexity with zero benefit.

## 14. Ordered pattern matching with fallthrough
**Chosen:** A list of regex patterns tried in order; first match wins
**Rejected:** Single monolithic regex, or ML-based classification
**Why:** Price formats are finite and predictable. Ordering patterns from most-specific ("$2.50/100g") to most-general ("$1.99") ensures correct parsing. The fallthrough design means adding a new format is as simple as inserting a new pattern at the right position in the list.

## 15. Per-100g reference for mass, per-100ml for volume
**Chosen:** 100-unit reference for both mass and volume
**Rejected:** Per-oz reference (US-centric), per-lb reference, per-kg reference
**Why:** Per-100g/ml is the ISO standard for nutritional labelling worldwide (EU, Australia, NZ, parts of Asia). It works equally well for small quantities (a 50g snack bar → price per 100g = 2× the package price) and large ones (a 2kg bag of rice → price per 100g = price/20). It's the most universally understood reference.
