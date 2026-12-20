# Flow.md — SpoilerFree Execution Trace

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                      main.py (CLI Entry)                     │
│                                                             │
│  argparse → command dispatch → agent coordination           │
└───────────────────┬─────────────────────────────────────────┘
                    │
      ┌─────────────┼─────────────┐
      ▼             ▼             ▼
┌──────────┐ ┌──────────┐ ┌──────────────┐
│ Tracker  │ │ Scanner  │ │  Guard       │
│ Agent    │ │ Agent    │ │  Agent       │
├──────────┤ ├──────────┤ ├──────────────┤
│ State    │ │ TVMaze   │ │ Classify     │
│ Mgmt     │ │ API      │ │ findings     │
│ JSON I/O │ │ Text     │ │ Redact text  │
│          │ │ Analysis │ │ Report gen   │
└──────────┘ └──────────┘ └──────────────┘
```

## Module Dependency Graph

```
main.py
  ├── agents/tracker.py    ─── (none)
  ├── agents/scanner.py    ─── agents/tracker.py, urllib, json, re
  ├── agents/guard.py      ─── re
  └── config.json          ─── (data file, read/written by tracker)
```

## CLI Command Flow

### `spoilerfree add "Show Name" [--seasons N]`

```
main() → argparse → cmd_add(args, tracker)
  │
  ├── TrackerAgent.__init__()
  │     └── _load() → reads config.json
  │
  └── tracker.add_show(name, total_seasons)
        └── _save() → writes config.json

Returns: confirmation message
```

### `spoilerfree watched "Show" S E`

```
main() → argparse → cmd_watched(args, tracker)
  │
  ├── TrackerAgent.__init__()
  │     └── _load()
  │
  └── tracker.mark_watched(name, season, episode)
        ├── Updates in-memory watched_episodes dict
        └── _save() → writes config.json

Returns: success/not-found message
```

### `spoilerfree status` / `spoilerfree list`

```
main() → argparse → cmd_status/tracker.show_summary()
  │
  ├── TrackerAgent.__init__()
  │     └── _load()
  │
  └── tracker.get_all_shows()
        └── Format into human-readable lines

Returns: formatted show list
```

### `spoilerfree remove "Show"`

```
main() → argparse → cmd_remove(args, tracker)
  │
  ├── TrackerAgent.__init__()
  │     └── _load()
  │
  └── tracker.remove_show(name)
        └── _save()

Returns: success/not-found message
```

### `spoilerfree check --text "..."` or `--url URL`

This is the MAIN execution path:

```
main() → argparse → cmd_check(args, tracker)
  │
  ├── (1) Get text from --text, --url, or stdin
  │     If --url: fetch via urllib → strip HTML tags
  │     If stdin: read() from sys.stdin
  │
  ├── (2) ScannerAgent.__init__(tracker)
  │
  ├── (3) scanner.build_spoiler_db()
  │     │
  │     ├── tracker.get_all_shows() → list of tracked shows
  │     │
  │     └── For EACH tracked show:
  │           ├── scanner.search_show(name) → TVMaze search API
  │           │     └── GET /search/shows?q={name}
  │           │
  │           ├── scanner.get_episodes(show_id) → TVMaze episodes API
  │           │     └── GET /shows/{id}/episodes
  │           │
  │           ├── scanner.get_cast(show_id) → TVMaze cast API
  │           │     └── GET /shows/{id}/cast
  │           │
  │           └── Build spoiler entry:
  │                 ├── characters ← cast names (deduplicated)
  │                 ├── unwatched_episodes ← episode titles filtered by tracker
  │                 └── unwatched_summaries ← episode summaries (HTML stripped)
  │
  ├── (4) scanner.scan(text, spoiler_db)
  │     │
  │     └── For EACH show in DB:
  │           ├── Scan for unwatched episode titles → "episode_title" + major
  │           ├── Scan for character names → "character" + severity check
  │           │     └── _assess_character_severity() checks death keywords
  │           ├── Scan for plot summary key phrases → "plot_summary" + major
  │           │     └── _extract_key_phrases() splits summaries into sentences
  │           └── _deduplicate() removes redundant findings
  │
  ├── (5) SpoilerGuardAgent.__init__(strictness)
  │
  ├── (6) guard.classify(findings)
  │     │
  │     └── For EACH finding:
  │           ├── If character + death keywords → upgrade to "major"
  │           ├── If relaxed + "mild" → skip
  │           ├── If strict + "mild" → upgrade to "major"
  │           └── Else → keep as-is
  │
  ├── (7) guard.redact(text, classified)
  │     │
  │     ├── For EACH "major" finding:
  │     │     └── Replace context sentence with [SPOILER REDACTED — Show]
  │     │
  │     └── For EACH "mild" finding:
  │           └── Prepend context with [SPOILER WARNING — Show]
  │
  └── (8) guard.generate_report_text(report)
        │
        └── Format: major count → mild count → tip

Output: Report + Redacted Text + File save
```

## Key Data Flow

```
User Input ("I can't believe Ned Stark dies!")
       │
       ▼
┌──────────────────┐
│ ScannerAgent     │
│ .scan(text, db)  │
│                  │
│ Characters found: │
│   "Ned Stark"    │
│ Severity: mild   │
│ Context: "...    │
│ Ned Stark dies.."│
└──────┬───────────┘
       │
       ▼
┌──────────────────┐
│ SpoilerGuard     │
│ .classify()      │
│                  │
│ "dies" detected  │
│ in context →     │
│ upgrade to MAJOR │
└──────┬───────────┘
       │
       ▼
┌──────────────────┐
│ SpoilerGuard     │
│ .redact()        │
│                  │
│ "Ned Stark dies  │
│ in the first     │
│ season!" →       │
│ [SPOILER REDACTED│
│ — Game of        │
│ Thrones]         │
└──────┬───────────┘
       │
       ▼
┌──────────────────┐
│ Final Output     │
│                  │
│ 🚨 1 Major      │
│ spoiler redacted │
│                  │
│ "I can't believe │
│ [SPOILER        │
│ REDACTED — GoT] │
│ The show is good"│
└──────────────────┘
```

## TVMaze API Call Chain

```
scanner.build_spoiler_db()
  │
  ├── GET /search/shows?q={show_name}       → Show ID, display name
  │     (1 API call per tracked show)
  │
  ├── GET /shows/{id}/episodes              → Episode list (season, number, name, summary)
  │     (1 API call per found show)
  │
  └── GET /shows/{id}/cast                  → Character + person names
        (1 API call per found show)
```

Total: 3 API calls per tracked show. With caching, repeated checks in the same session reuse cached responses.

## Error Handling Flow

```
Any API failure (timeout/HTTP error/JSON decode):
  → ScannerAgent._fetch_json() returns None
  → build_spoiler_db() marks show as "found": false
  → scan() skips that show
  → User sees: "No tracked shows found on TVMaze" with guidance

Any file I/O failure:
  → TrackerAgent._load() returns empty dict
  → All commands work with empty state
  → First add/show/save writes a new file

Missing config.json:
  → TrackerAgent._load() creates empty state
  → No data loss — next _save() creates the file
```
