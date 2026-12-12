# Decisions.md — ShelfLife

## Why this file exists
Every decision made during the build of ShelfLife, including alternatives considered and rejected, is recorded here for future reference.

---

### 1. Topic: Food storage lookup vs. medication tracking
**Chosen:** Food storage lookup (ShelfLife)
**Rejected:** Medication tracker (DoseClock), plant care calendar (WaterWard)
**Why:** Food waste costs the average American household $1,300/year. USDA FoodKeeper data is publicly available and authoritative. The "can I still eat this?" question is universal — much broader audience than medication tracking. ShelfLife addresses a pain point everyone on a grocery budget faces.

---

### 2. Data source: USDA FoodKeeper vs. scraping
**Chosen:** Curated static JSON database derived from USDA FoodKeeper + FDA guidelines
**Rejected:** Live API scraping, user-contributed database
**Why:** The USDA FoodKeeper API is not always available and can rate-limit. A bundled static dataset gives instant results, works fully offline, and is more reliable. Scraping adds a brittle network dependency. The public FoodKeeper dataset is license-free for reuse.

---

### 3. Storage format: JSON vs. SQLite vs. CSV
**Chosen:** JSON (embedded in a Python module)
**Rejected:** SQLite (overkill for a read-only dataset) and CSV (no native nesting for storage zones)
**Why:** JSON is human-readable, easily editable to add foods, and Python's `json` module parses it instantly. SQLite requires an extra step to query. CSV doesn't handle the nested structure (pantry/fridge/freezer per food) well.

---

### 4. CLI framework: argparse vs. click vs. typer
**Chosen:** `argparse` (stdlib)
**Rejected:** `click` (third-party dep), `typer` (third-party dep)
**Why:** ShelfLife is a zero-dependency tool by design. `argparse` is in the Python stdlib and handles subcommands natively. Adding `click` or `typer` would require `pip install` before first use, violating the "zero install friction" goal.

---

### 5. Test framework: pytest vs. unittest
**Chosen:** `pytest`
**Rejected:** `unittest` (more boilerplate)
**Why:** pytest is the de facto standard, has better fixture support (`capsys` for output capture), and the tests are more readable. Since pytest is already available in the repo's venv, adding it as a dev dependency isn't a burden.

---

### 6. Output format: Rich text with Unicode symbols vs. plain text
**Chosen:** Unicode box-drawing characters + emoji for visual sections
**Rejected:** Plain ASCII, JSON output mode, table format
**Why:** The emoji/box-drawing header makes output instantly scannable — you see "Milk" with icons for pantry/fridge/freezer sections. A JSON flag could be added later, but the primary audience is everyday people at the terminal, not programmatic consumers.

---

### 7. Search strategy: Fuzzy vs. exact vs. substring
**Chosen:** Case-insensitive substring matching with alias support
**Rejected:** Exact match only (too rigid), fuzzywuzzy/Levenshtein (adds dependencies)
**Why:** Substring matching with aliases (e.g., "cheddar" finds "cheese hard") is good enough for a 50-food database without adding dependencies. For larger databases, a more sophisticated search could be added, but this keeps the code lean.

---

### 8. Date input format: YYYY-MM-DD only
**Chosen:** Strict ISO 8601 (YYYY-MM-DD)
**Rejected:** Relative dates ("3 days ago"), multiple formats ("Dec 1", "12/01/2024")
**Why:** ISO 8601 is unambiguous, parseable by `datetime` with zero deps, and locale-agnostic. Relative dates would require date math that can become imprecise. The strict format is documented in the help text.

---

### 9. "Expired" command logic: Fridge-opened vs. total shelf life
**Chosen:** Uses `opened_fridge` days if available, otherwise falls back to total fridge storage days
**Rejected:** Always using pantry shelf life, always using fridge shelf life
**Why:** The most common question is "I opened this milk 5 days ago — is it still good?" The opened-fridge value captures the post-opening window. For foods where opened-fridge isn't defined (e.g., whole fruits), we fall back to the fridge entry. This matches real-world behavior: bananas spoil from when you bought them, not from a "first opened" event.

---

### 10. Database coverage: 50 foods vs. every food
**Chosen:** ~50 curated foods covering the most common grocery items
**Rejected:** Trying to cover every food in USDA FoodKeeper (400+ items)
**Why:** A focused, well-tested set of the 50 most-purchased foods is more useful than a bloated database with niche items. The data model supports adding more foods easily. Users can submit additions via GitHub.

---

### 11. Distribution: Standalone script vs. pip package
**Chosen:** Standalone Python script (clone and run)
**Rejected:** pip-installable package with setup.py
**Why:** ShelfLife lives in the LLM-Apps repo's extensions/ directory as a single-project folder. A setup.py would add build complexity. Running `python shelflife.py` or making it executable is the most frictionless path.

---

### 12. Error handling: Friendly messages vs. stack traces
**Chosen:** User-friendly error messages with no stack traces for expected errors
**Rejected:** Python stack traces for all errors
**Why:** The target user is an everyday person, not a developer. "No food found matching 'zzz' — try 'shelflife list'" is more helpful than a traceback. Exceptions during development are still visible.

---

### 13. Color output: Skipped vs. colorama
**Chosen:** No color — plain terminal output
**Rejected:** colorama or ANSI escape codes
**Why:** Color adds a dependency (colorama) or platform-specific ANSI code handling. The emoji and box-drawing characters provide enough visual structure. Users who want color can alias the command through `grc` or similar.

---

### 14. Tips storage: In the food entry vs. separate file
**Chosen:** Tips embedded directly in each food entry's JSON
**Rejected:** Separate tips database with foreign keys
**Why:** For 50 foods, having tips inline is simpler and keeps the data self-contained. A separate tips table would be over-engineering for this dataset size. Each food entry is a single JSON object with all its data.

---