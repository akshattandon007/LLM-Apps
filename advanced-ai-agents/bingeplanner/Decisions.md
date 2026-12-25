# Decisions.md — BingePlanner

## 1. CLI vs Web UI
**Chosen:** CLI (argparse)
**Rejected:** Web app (Flask/FastAPI), TUI (Textual/Urwid)
**Why:** The target user is tech-adjacent but not a developer — a simple `bingeplanner search "Severance"` is the fastest path to value. A web app would require hosting, OAuth, and a frontend framework — all overkill for a group coordination tool that runs locally. CLI also makes it scriptable (cron jobs, CI, sharing via copy-paste of commands).

## 2. Language: Python 3.10+
**Chosen:** Python 3.10+
**Rejected:** Node.js, Go, Rust
**Why:** Python is already available on the target VPS, has excellent stdlib support for HTTP (urllib), JSON, and filesystem operations, and the zero-dependency requirement means no npm/node_modules overhead. Python 3.10+ gives us `match` statements for future extensibility and better type hinting.

## 3. TVMaze API vs TMDB vs OMDb
**Chosen:** TVMaze API (https://api.tvmaze.com)
**Rejected:** TMDB (needs API key), OMDb (needs API key, stale data)
**Why:** TVMaze requires zero authentication, no rate limiting for reasonable use, has comprehensive episode-level data (season/episode numbers, airdates, summaries), and is updated daily. TMDB requires registering for an API key and is more movie-focused. OMDb has a 1,000-request/day free tier and doesn't expose episode structures as cleanly.

## 4. Local Storage: JSON File vs SQLite
**Chosen:** JSON file (`~/.bingeplanner/groups.json`)
**Rejected:** SQLite, YAML, TOML
**Why:** The data model is a single small document (a few groups × a few friends each). JSON is human-readable, editable by hand, trivial to debug, and requires zero schema management. SQLite adds a dependency and complexity for what amounts to a single flat list. If the project outgrows JSON (e.g., multi-user sync), migration to SQLite is straightforward.

## 5. Multi-Module vs Single-File Architecture
**Chosen:** Multi-module package (`bingeplanner/`)
**Rejected:** Single `main.py` file
**Why:** Separation of concerns matters for testability and maintainability. Each module has one responsibility: `show_service.py` for API, `tracker.py` for storage, `scheduler.py` for time math, `recap.py` for recaps, `coordinator.py` for orchestration, `cli.py` for UI. Single-file would become unmanageable beyond ~500 lines.

## 6. Coordinator Pattern vs Direct Calls
**Chosen:** Coordinator class (`BingeCoordinator`)
**Rejected:** Direct function calls from CLI, microservice architecture
**Why:** The coordinator encapsulates all cross-module orchestration in one place, making the CLI thin and the business logic testable without CLI argument parsing. A microservice architecture (separate API server per agent) is premature for a single-user local tool.

## 7. Recap Generation: Template-Based vs LLM
**Chosen:** Template-based recap using episode metadata
**Rejected:** LLM-generated summaries (OpenAI/Anthropic API)
**Why:** TVMaze already provides human-written episode summaries. Using them directly avoids API costs, latency, and dependency on external LLM providers. The template just structures the existing data (season headers, episode titles, summaries, air dates) in a readable format. LLM generation would add cost and complexity with marginal benefit for recap quality.

## 8. Spoiler Safety Model: Least-Watched Friend
**Chosen:** Group watch plans always target the episode *after* the least-watched friend's current position
**Rejected:** Majority-vote, median position, "catch up first" approach
**Why:** The hard constraint is that NO ONE gets spoiled. Picking the least-watched friend's next episode ensures everyone in the group has seen everything before that point. Majority-vote would leave the straggler behind. "Catch up first" is unfriendly and creates social pressure. The coordinator also surfaces progress gaps so the group can decide if they want a catch-up session.

## 9. Time Scheduling: Manual Availability vs Calendar API
**Chosen:** User-provided availability (CLI input or dict)
**Rejected:** Google Calendar API, CalDAV integration
**Why:** Calendar APIs require OAuth — every user would need to authenticate, and the CLI would need a web server for the OAuth callback. That's significant complexity for a tool that's meant to be zero-friction. Manual availability input (day + start/end time per friend) is simple, universal, and works offline.

## 10. Error Handling: Raise vs Return None
**Chosen:** Return `None` / empty lists for expected failures (404, no data), raise `RuntimeError` for unexpected failures (network errors, malformed JSON)
**Rejected:** Return error codes everywhere, raise on every failure
**Why:** API 404s and empty search results are expected states — they shouldn't crash the program. Network failures and parsing errors are exceptional and should propagate. The CLI catches these at the top level and shows a user-friendly message.

## 11. Test Strategy: unittest with mocks
**Chosen:** Python `unittest` with `unittest.mock` for API calls
**Rejected:** pytest, integration tests against live TVMaze
**Why:** `unittest` is stdlib — no dependencies needed. Mocking the API layer makes tests fast, deterministic, and offline. Integration tests against the live API would be flaky (network-dependent, rate-limited) and are better done manually during development.

## 12. Package Distribution: pip-installable vs Script
**Chosen:** `setup.py` with `console_scripts` entry point
**Rejected:** Single script with `__main__`, standalone binary (PyInstaller)
**Why:** `pip install -e .` gives the user a `bingeplanner` command instantly. A single script would require `python bingeplanner.py search ...` every time. A standalone binary is overkill — the tool runs on a Python-capable system.

## 13. Configuration: No Config File vs YAML Config
**Chosen:** No global config file (data directory only)
**Rejected:** `~/.bingeplanner/config.yaml`
**Why:** The tool currently has no user-configurable settings (no API keys, no defaults to override). Adding a config file that's always empty or has only defaults is noise. If configurability is needed later (default timezone, custom TVMaze mirror), a config file can be added as a non-breaking change.

## 14. CLI Subcommand Structure
**Chosen:** Nested subparsers: `bingeplanner search`, `bingeplanner show`, `bingeplanner group create|add|remove|list|delete`, `bingeplanner progress`, `bingeplanner plan`, `bingeplanner recap`, `bingeplanner spoiler`
**Rejected:** Flat commands with positional args, flags-only interface
**Why:** Nested subcommands mirror familiar CLI patterns (git, docker) and group related operations under `group`. The `--help` output is self-documenting. A flat interface would overload the main command with too many modes.
