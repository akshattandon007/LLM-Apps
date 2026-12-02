# Flow — SecretScope

## Entry Point

```
$ secretscope scan /path
   │
   ▼
cli.py:main()
```

### CLI Arg Parsing

`cli.py:build_parser()` defines two subcommands:

1. **`scan`** — (default) scan files/directories or staged git diff for secrets
2. **`list-patterns`** — print all detectable secret patterns

---

## Execution Flow: `secretscope scan`

```
                      cli.py:main()
                          │
            ┌─────────────┴─────────────┐
            │                           │
      args.staged=True            args.staged=False
            │                           │
            ▼                           ▼
   scanner.py:scan_staged()    scanner.py:scan_directory()
            │                           │
            │                           ▼
            │                  scanner.py:scan_file() × N
            │                     (ThreadPoolExecutor, 8 workers)
            │                           │
            └─────────────┬─────────────┘
                          │
                          ▼
                 cli.py:main() — deduplicate & sort
                          │
                          ▼
               reporter.py:report_plain()
                          │
                          ▼
                   stdout / JSON output
                          │
                          ▼
                    sys.exit(exit_code)
```

---

## Module Dependency Graph

```
secretscope/
├── __init__.py     ← version constant
├── __main__.py     ← python -m support → cli.main()
├── cli.py          ← argparse, entry point, output
│   ├── scanner.py  ← file/dir/staged scanning
│   │   ├── patterns.py  ← 20+ regex patterns
│   │   └── entropy.py   ← Shannon entropy calculation
│   └── reporter.py ← plain-text + JSON formatting
│       └── patterns.py  ← severity labels & icons
└── tests/
    └── test_secretscope.py  ← all tests
```

---

## Function-Level Call Chains

### `secretscope scan <path>` (directory scan)

```
cli.main()
  └─ scanner.scan_directory(path, enable_entropy, workers)
       ├─ os.path.rglob("*") → file list (skip binary, skip dirs)
       └─ ThreadPoolExecutor(workers) — for each file:
            └─ scanner.scan_file(file_path, enable_entropy)
                 ├─ _should_skip(path) → bool
                 │    ├─ _is_binary(path) → bool (null-byte check)
                 │    └─ SKIP_EXTENSIONS / SKIP_DIRS / SKIP_FILE_NAMES sets
                 ├─ open(file, 'r') → lines[]
                 └─ for each line:
                      ├─ patterns.PATTERNS → for each:
                      │    └─ regex.finditer(line) → match[]
                      │         └─ Finding(file, line, text, name, severity, desc)
                      └─ entropy.high_entropy_strings(line) → (token, ent, start, end)[]
                           ├─ shannon_entropy(token) → float
                           └─ _is_obvious_false_positive() → bool
                                └─ Finding(file, line, token, "High-Entropy String", "MEDIUM", ...)
       └─ findings[] ← collected from all files
cli.main() (continued)
  ├─ deduplicate by (file, line, pattern, match[:40]) → unique[]
  ├─ sort by (severity_order, file_path, line_number)
  └─ reporter.report_plain(findings, json_out)
       ├─ (JSON) json.dumps([f.to_dict() for f in findings])
       └─ (text) build severity breakdown → pattern breakdown → detailed file listing
```

### `secretscope scan --staged`

```
cli.main()
  └─ scanner.scan_staged(enable_entropy)
       ├─ subprocess.run("git diff --staged --unified=3")
       └─ for each added line (+):
            ├─ _should_skip() check
            ├─ patterns.PATTERNS → regex match
            └─ entropy check (if enabled)
       → findings[]
```

### `secretscope list-patterns`

```
cli.main()
  └─ do_list_patterns()
       └─ iterate PATTERNS → print name, severity, description
```

---

## Data Flow

```
user input             processing                     output
───────────           ────────────                 ──────────
secretscope scan .    scan_directory()             stdout report
         │                   │                         │
         ▼                   ▼                         ▼
  Path("/home/proj")    ThreadPoolExecutor        Severity summary
         │              (8 workers)               Pattern breakdown
         ▼                   │                    Findings grouped
  os.path.rglob() ──────────┤                    by file path
  → file list               │
         │                   │
         ├── file_1.py ─────┤
         │   scan: regex + entropy → Finding[]   JSON output (--json)
         ├── file_2.py ─────┤
         │   scan: regex + entropy → Finding[]
         ├── file_3.json ───┤
         │   scan: regex + entropy → Finding[]
         └── file_N.py ─────┘
```

---

## Key Data Structures

### `Finding` (scanner.py)

| Field | Type | Description |
|-------|------|-------------|
| `file_path` | str | Absolute path to file |
| `line_number` | int | Line where secret was found (0 for --staged) |
| `match_text` | str | The matched secret (truncated to 80 in output) |
| `pattern_name` | str | Which pattern detected it |
| `severity` | str | CRITICAL / HIGH / MEDIUM / LOW |
| `description` | str | Human-readable explanation |
| `entropy` | float | Shannon entropy (only for entropy findings) |

### `PATTERNS` (patterns.py)

`list[tuple[str, re.Pattern, str, str]]` — (name, compiled_regex, severity, description)

### `CATEGORIES` (patterns.py)

`dict[str, tuple[str, str]]` — severity → (emoji_icon, label)

---

## Skip Logic

```
_should_skip(path)
  ├─ extension in SKIP_EXTENSIONS? → skip (.png, .pyc, .zip, ...)
  ├─ filename in SKIP_FILE_NAMES? → skip (package-lock.json, ...)
  ├─ any parent dir in SKIP_DIRS? → skip (.git, node_modules, ...)
  └─ _is_binary(path)? → skip (null byte in first 8KB)
       → False (scan this file)
```