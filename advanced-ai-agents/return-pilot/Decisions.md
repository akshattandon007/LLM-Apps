# Decisions — Return Pilot

## 1. Architecture: Multi-agent orchestration over monolithic design
**Decision**: 5 specialized agents coordinated by a central orchestrator (`main.py`).
**Rejected**: Single monolithic script that does everything.
**Why**: Each agent has a distinct responsibility (parse, lookup, remind, label, track). The orchestrated pipeline makes it easy to test, replace, or extend individual agents without touching the whole system. When Gmail API is connected later, only the email parser agent changes.

## 2. Agent communication: In-memory purchase dict + action list
**Decision**: Agents mutate a shared `dict[str, Purchase]` and return `list[ReturnAction]`.
**Rejected**: Message queue (too heavy for a CLI tool) or database (overhead for single-user).
**Why**: Simple, debuggable, directly testable. Each agent reads/writes the same Purchase objects and returns lightweight action records. The orchestrator collects and displays all actions. File persistence via JSON store provides durability between sessions.

## 3. Persistence: Local JSON files over SQLite
**Decision**: `~/.return-pilot/purchases.json` and `policies.json`.
**Rejected**: SQLite (adds dependency, overhead for simple key-value data) or cloud sync (premature).
**Why**: The data volume is tiny (<100 purchases per user). JSON is human-readable, debuggable, and easily backed up. The `store.py` module provides a simple CRUD abstraction that could be swapped for a database later.

## 4. CLI-first interface over GUI or web
**Decision**: Python argparse CLI as primary interface.
**Rejected**: Web UI (Flask/FastAPI — overkill for a daily-use tool), GUI framework (adds deps, harder to script).
**Why**: A CLI tool integrates naturally with the terminal workflow. Commands like `add`, `list`, `scan`, `initiate`, `track` make the full lifecycle accessible in one-liners. Easy to wrap in a shell alias or cron job.

## 5. Return policy data: Curated JSON over API lookup
**Decision**: Ship a `return_policies.json` with 15 major retailers.
**Rejected**: Scraping retailer websites per-item (fragile, slow, may violate ToS) or third-party API (needs API key, paid tier).
**Why**: The top 15 retailers cover >80% of online purchases. A curated file is instant, offline, and fully controllable. Users can add retailers by editing the JSON — much simpler than maintaining live scrapers.

## 6. QR labels over printable PDFs
**Decision**: Generate QR-code PNG labels for QR-supported retailers; fall back to text instructions.
**Rejected**: Full PDF generation (heavy dependency stack) or no labels at all.
**Why**: QR codes are scannable at drop-off, increasingly supported by Amazon/Walmart/Target. The `qrcode` library is lightweight. For in-store/print retailers, plaintext instructions work perfectly.

## 7. Holiday window detection built into policy lookup
**Decision**: Automatically extend return windows for purchases made Nov 1–Dec 31.
**Rejected**: Ignoring holiday policies (user loses money) or requiring manual input (defeats automation).
**Why**: Most major retailers extend holiday returns by 30+ days. Automatically detecting this based on order date saves users from missing extended windows — the whole point of the tool.

## 8. Status lifecycle with 10 states over simple binary
**Decision**: 10-state `ReturnStatus` enum from `PENDING` → ... → `REFUNDED`/`FAILED`.
**Rejected**: Simple `open`/`closed` binary (loses nuance needed for actionable alerts) or flat text (not filterable).
**Why**: The return process spans weeks with multiple handoffs. Tracking exact state lets the user know *what to do next* at each stage (package, drop off, track, wait for refund, escalate). Each state maps to a specific user action.

## 9. No Gmail/AfterShip API integration in v1
**Decision**: Ship with CLI-manual input; connector layer ready for Gmail/AfterShip.
**Rejected**: Blocking launch until OAuth integration is complete (delays the working tool).
**Why**: The core value (deadline tracking, labels, orchestration) works standalone. The email parser agent accepts raw text input that mirrors what Gmail would provide. When connected, nothing in the other agents changes — only the agent that feeds purchases in.

## 10. Separate test files per agent over single test suite
**Decision**: `tests/test_<agent>.py` for each agent + one integration test.
**Rejected**: One monolithic `test_all.py` (hard to find relevant failures) or no tests (would ship broken).
**Why**: Each agent has distinct edge cases. Isolated tests make it obvious which agent broke. The integration test (`test_orchestrator.py`) validates the full pipeline end-to-end.

## 11. `orchestrator_scan()` as single entry point over per-command scans
**Decision**: One function runs ALL agents on ALL purchases; CLI commands delegate to it.
**Rejected**: Per-command agent selection (complex CLI branching, risk of missing agent runs).
**Why**: The orchestrator is stateless and idempotent — running it multiple times is safe. Every CLI command that touches purchases runs a full scan afterward, ensuring deadlines, reminders, labels are always up to date.

## 12. Pydantic-free data classes over Pydantic models
**Decision**: Python `dataclasses` for `Purchase`, `ReturnPolicy`, `ReturnAction`.
**Rejected**: Pydantic v2 models (heavier dependency, serialization friction with dataclasses).
**Why**: We don't need Pydantic's validation features here — inputs come from controlled CLI args or the user's own JSON. Dataclasses are simpler, faster, zero-dependency for the core model layer. We keep Pydantic out of the critical path (only used in `requirements.txt` comment as optional).

## 13. `requirements.txt` lists direct deps only, not pinned
**Decision**: Pin package names, not versions (except qrcode which needs PIL extra).
**Rejected**: Full lockfile (adds maintenance burden, not a library) or no requirements at all.
**Why**: The tool has two real dependencies (qrcode, Pillow) and one optional (pydantic). Widely compatible versions work. Pinning exact versions would break on fresh installs.

## 14. Purchase ID: UUID hex short form
**Decision**: 12-char hex UUID for each purchase.
**Rejected**: Auto-increment integers (conflicts across sessions) or full UUID (too long for CLI typing).
**Why**: Short enough to type in CLI commands (`initiate abc123def456`), unique enough to avoid collisions even if multiple users share a store file.

## 15. Policy data bundled in `/data/` not hardcoded
**Decision**: `data/return_policies.json` read at runtime; first run copies to user's store.
**Rejected**: Hardcoded Python dict (can't be updated without code changes) or fetched from URL (needs network).
**Why**: Users can edit their local copy without touching source code. The tool ships with a fresh copy and lazily copies it to `~/.return-pilot/` on first use, so updates to the bundled file (via git pull) don't overwrite user modifications.
