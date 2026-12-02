# Decisions — SecretScope

## 1. Python over Rust/Go

**Chosen:** Python 3.10+
**Rejected:** Rust, Go, shell script
**Why:** The target audience is Python developers who already have a Python interpreter; zero-install scanning (just `python -m secretscope`) is frictionless. A compiled language would need cross-platform binaries and a CI matrix. Shell scripts can't do clean entropy calculations or concurrent directory walks.

---

## 2. CLI-only (no web UI, no daemon)

**Chosen:** Pure CLI, single-command execution
**Rejected:** Web dashboard, background daemon, VS Code extension
**Why:** Secret scanning is a pre-commit / CI check — it runs, exits, and reports. A web UI or daemon adds complexity, attack surface, and dependencies for no gain. CLI fits the `pre-commit` and CI pipeline model perfectly.

---

## 3. Regex patterns over machine learning

**Chosen:** Curated regex patterns for known secret formats
**Rejected:** ML classifier, NLP model, ML-based anomaly detection
**Why:** Secret formats (AWS `AKIA...`, GitHub `ghp_...`, `-----BEGIN PRIVATE KEY-----`) are syntactically rigid — regex catches them with zero false negatives within the pattern. ML needs a training corpus, has unpredictable false-positive rates, and requires heavy dependencies (`torch`, `transformers`). Regex is deterministic, auditable, and zero-dependency.

---

## 4. Shannon entropy as a secondary detector

**Chosen:** Shannon entropy ≥ 4.5 bits/char on tokens ≥ 14 chars
**Rejected:** No entropy detection, higher threshold, entropy-only approach
**Why:** Pure regex misses novel secret formats or base64-encoded tokens. Entropy catches these but has false positives (UUIDs, version strings, hashes). Set at 4.5 bits with minimum 14 chars to balance coverage vs noise. UUIDs and hex strings are explicitly filtered.

---

## 5. Single-module package over flat script

**Chosen:** `secretscope/` package with `pyproject.toml` entry point
**Rejected:** Single `secretscope.py` file, multi-repo
**Why:** A module package (`cli.py`, `scanner.py`, `patterns.py`, etc.) keeps each concern testable in isolation. `pyproject.toml` gives a standard `secretscope` console script, `pip install -e .` discoverability, and a path to PyPI if needed. A single-file script would be harder to maintain as pattern count grows.

---

## 6. ThreadPoolExecutor over asyncio / multiprocessing

**Chosen:** `concurrent.futures.ThreadPoolExecutor` with 8 workers
**Rejected:** `asyncio`, `multiprocessing.ProcessPoolExecutor`, sequential scan
**Why:** File scanning is I/O-bound (reading from disk) but each file read is fast enough that process overhead isn't justified. Async would add `asyncio.to_thread()` complexity with no speed benefit for the file-per-task model. Sequential scanning of a 10K-file repo would take too long. 8 threads balances parallelism with filesystem contention.

---

## 7. Exit code = finding count for CI integration

**Chosen:** Exit 0 = clean, exit N = number of CRITICAL+HIGH findings (N ≥ 1)
**Rejected:** Exit 1 for any finding, separate exit codes per severity
**Why:** CI pipelines (`git push` hooks, GitHub Actions) need a simple pass/fail with severity differentiation. Exit 1 for a MEDIUM/LOW finding is too aggressive (those can be informational). Exit = count gives immediate severity-aware reporting. Non-zero for MEDIUM/LOW-only scans gives informational warnings.

---

## 8. JSON output separate from stdout

**Chosen:** `--json` flag replaces text output with JSON
**Rejected:** Always JSON, text+JSON combined, YAML
**Why:** Humans read text output. CI systems parse JSON. `--json` flips between them cleanly. Always-JSON would be unreadable. YAML is less standard for CI pipelines than JSON.

---

## 9. --staged mode over pre-commit framework dependency

**Chosen:** Built-in `--staged` flag that reads `git diff --staged`
**Rejected:** Pre-commit hook framework, git hooks template
**Why:** A `--staged` flag works everywhere (CI, manual use, editor terminals) without `.pre-commit-config.yaml` setup. A pre-commit hook plugin would be a nice addition but adds a dependency on a framework not all repos use. The `--staged` flag is universal.

---

## 10. No config file / no .secretscopeignore

**Chosen:** Skip lists hard-coded for common build artifacts; no user config
**Rejected:** `.secretscopeignore` file, `secretscope.yaml` config
**Why:** The project should work with zero configuration. Hard-coded skip lists (`.git`, `node_modules`, `.venv`, images, archives) cover 95%+ of cases. A custom ignore file is a future feature — adding it later is backward-compatible; starting with it would need design decisions for every edge case upfront.

---

## 11. Color severity labels over numeric scores

**Chosen:** Text labels (CRITICAL / HIGH / MEDIUM / LOW) with emoji icons
**Rejected:** Numeric scores (1-10), CVSS-like scoring
**Why:** Secret severity isn't a numeric continuum — an SSH private key is always critical, a `sk_test_*` key is low. Named levels are immediately actionable. CVSS is designed for vulnerabilities, not credentials.

---

## 12. HTTP/connection-string password detection over broad key-value regex

**Chosen:** Targeted patterns for connection strings (`mysql://user:pass@`) and assignments (`password = '...'`)
**Rejected:** Catch-all `key=value` or `secret = "..."` heuristics
**Why:** A catch-all regex on `= '...'` or `"..."` would flag every string assignment in a codebase (useless). Connection strings have a well-defined format. `password =` assignments are explicitly targeted. The entropy detector catches any remaining suspicious tokens without the noise floor.

---

## 13. Deduplication at scan-end, not during scan

**Chosen:** Collect all findings, then deduplicate by (file, line, pattern, match[:40])
**Rejected:** Inline dedup during scan, no dedup
**Why:** A single line can match multiple patterns (e.g., a connection string matches both "Password in connection string" and "Generic API Key"). Inline dedup would need shared state across threads. Post-scan dedup with a set is simple, correct, and thread-safe.

---

## 14. Binary detection by null-byte check over mimetype

**Chosen:** Read first 8 KB, check for `\x00`
**Rejected:** `file --mime-type`, `magic` library, extension-only filtering
**Why:** Extensions miss extensionless files. `file` and `magic` require external binaries or the `python-magic` package (extra dependency). A null-byte check is fast, correct for text vs binary, and zero-dependency. Combined with extension filtering it covers all cases.