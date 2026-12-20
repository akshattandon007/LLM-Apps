# Decisions.md — SpoilerFree

## 1. CLI-first over web UI
**Chosen:** CLI with argparse  
**Rejected:** Flask/FastAPI web app, Streamlit dashboard  
**Why:** This is a daily-use utility that integrates into a text-reading workflow. A CLI can be piped (`curl article | spoilerfree check`), run in a terminal alongside a browser, and requires zero infrastructure. A web app would need a server, port management, and adds latency for what should be instant.

## 2. Three-agent architecture over monolithic
**Chosen:** Three specialized agents (TrackerAgent, ScannerAgent, SpoilerGuardAgent)  
**Rejected:** Single monolithic script, two-agent split (analysis + redaction only)  
**Why:** The three-agent design cleanly separates concerns: state management (Tracker), data gathering + analysis (Scanner), and editorial judgment (Guard). Each can be tested independently. A monolithic script would tangle API calls with text processing and redaction logic. A two-agent system would overload the analysis agent with both fetching and judgment.

## 3. Rules-based spoiler detection over LLM-based
**Chosen:** Pattern matching with TVMaze data + keyword heuristics  
**Rejected:** OpenAI/Anthropic API call per check  
**Why:** Rules-based detection is instant, free, deterministic, and works offline after the TVMaze fetch. An LLM-based approach would cost per-check, add 2-5s latency, introduce hallucination risk (false positives/negatives), and require API keys. The deterministic approach is more trustworthy for a "did it catch everything?" use case.

## 4. TVMaze API over Trakt/IMDb/OMDb
**Chosen:** TVMaze (free, no API key required)  
**Rejected:** Trakt (requires OAuth), IMDb (no public API), OMDb (API key required, 1000/day limit)  
**Why:** TVMaze is the only major TV database with a free, unlimited, no-key-required API. It has rich episode data, cast lists, and summaries. Trakt needs OAuth setup. OMDb has rate limits and lacks per-episode cast data.

## 5. JSON file persistence over SQLite
**Chosen:** Local JSON config file  
**Rejected:** SQLite, CSV, YAML  
**Why:** A single `config.json` is human-readable, easy to edit manually, and requires zero schema management. The data model is simple (shows → seasons → episodes), not relational. SQLite adds a dependency and complexity for a data set that will never exceed a few hundred episodes.

## 6. Episode-level tracking over season-level
**Chosen:** Per-episode watched tracking  
**Rejected:** Season-level "watched/unwatched"  
**Why:** Most people are partway through a season. Season-level tracking would either over-flag (all episodes marked unwatched when you've seen 4/10) or under-flag (mark whole season watched when you haven't finished). Episode-level gives precise spoiler protection.

## 7. Context extraction over simple keyword match
**Chosen:** Sentence-level context extraction with sentence boundary detection  
**Rejected:** Whole-text search, regex-only matching  
**Why:** When redacting a spoiler, showing the surrounding sentence gives the user useful context without the spoiler. Sentence boundary detection (using `.` and `\n`) avoids cutting mid-sentence. Simple keyword match would either grab too little (just the word) or too much (whole paragraph).

## 8. Character death escalation over flat severity
**Chosen:** Death keyword detection escalates character mentions to "major"  
**Rejected:** All character mentions = mild, all plot content = major  
**Why:** Not every character mention is a spoiler — fans discuss characters constantly. But a character name near "dies" or "killed" is the highest-severity spoiler. The death-keyword heuristic catches this while keeping routine discussion safe.

## 9. Three strictness levels over one-size-fits-all
**Chosen:** relaxed / normal / strict modes  
**Rejected:** Single strictness, configurable via config file only  
**Why:** Users have different spoiler sensitivity. Some want to know about any character mention (strict), others only want plot twists hidden (relaxed). Making it a CLI flag rather than config-only lets users decide per-check: "This is a deep-dive article → strict. This is casual Reddit → normal."

## 10. Deduplication at scanner level over guard level
**Chosen:** Deduplicate findings in ScannerAgent._deduplicate()  
**Rejected:** Let GuardAgent handle dedup, no dedup at all  
**Why:** The scanner can produce duplicates when the same character appears in multiple contexts. Deduplicating early reduces noise in the guard's classification and prevents the same spoiler being redacted twice. Doing it in the guard would require the guard to know about scanner internals, breaking the separation of concerns.

## 11. URL fetch with HTML stripping over browser rendering
**Chosen:** urllib fetch + regex HTML tag stripping  
**Rejected:** BeautifulSoup, Playwright, readability-lxml  
**Why:** For a CLI tool, a simple HTTP fetch + regex tag removal is dependency-light and fast. BeautifulSoup would add a dependency for marginal gain. Playwright is overkill — we're reading text articles, not SPAs. The HTML stripping handles 90%+ of article content.

## 12. In-memory API cache over persistent cache
**Chosen:** Simple dict-based cache in ScannerAgent  
**Rejected:** SQLite/Redis/file-based cache, no cache  
**Why:** TVMaze data for a show doesn't change within a session. An in-memory cache avoids redundant API calls without the complexity of file-based caching. In a CLI session, the user checks 1-3 texts, so persistence between runs isn't needed. No cache would mean fetching the same show data every check.

## 13. Case-insensitive matching over case-sensitive
**Chosen:** Lowercase comparison for all spoiler matching  
**Rejected:** Case-sensitive exact match  
**Why:** Spoilers appear in all cases: "WALTER WHITE", "walter white", "Walter White". Case-insensitive matching catches all variations. Case-sensitive would miss all-caps headlines and lowercase casual mentions.

## 14. Manual config over auto-discovery
**Chosen:** User explicitly adds shows with CLI commands  
**Rejected:** Auto-scanning media libraries, Plex/Trakt integration  
**Why:** Auto-discovery is fragile (needs filesystem access, Plex API tokens, Trakt OAuth) and adds setup complexity. Manual `add`/`watched` commands are simple, transparent, and the user stays in control. The trade-off is a small manual step, but it takes seconds.

## 15. Exit on no shows over silent passthrough
**Chosen:** Show warning message when no shows tracked  
**Rejected:** Pass text through silently as if nothing happened  
**Why:** If a user runs `check` without adding any shows, they might think the tool isn't working. A clear message explaining they need to add shows first prevents confusion and guides them to the next step.
