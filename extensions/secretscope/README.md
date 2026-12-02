# 🕵️ SecretScope — Lightweight Secret Scanner

**Scan files for accidentally committed API keys, tokens, private keys, and high-entropy secrets — before they hit your repo.**

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue)]()
[![No Dependencies](https://img.shields.io/badge/dependencies-0-green)]()
[![CLI](https://img.shields.io/badge/type-CLI-purple)]()

SecretScope is a zero-dependency, pure-Python CLI that scans your codebase for hard-coded secrets. It detects **20+ secret patterns** (AWS keys, GitHub tokens, SSH private keys, JWTs, connection strings, etc.) plus **high-entropy strings** that look like encoded secrets — all without installing any dependencies.

---

## Features

- 🔍 **20+ regex patterns** — AWS, GitHub, GitLab, Google, Stripe, Slack, SSH keys, JWTs, DB connection strings, and more
- 📊 **Shannon entropy detection** — catches random-looking tokens that aren't caught by exact patterns
- ⚡ **Fast parallel scanning** — uses thread pool for directory scans
- 🎨 **Color-coded severity** — CRITICAL 🔴 / HIGH 🔶 / MEDIUM 🟡 / LOW 🟢
- 📦 **Zero dependencies** — pure Python stdlib, works offline
- 🔄 **JSON output** — CI integration ready
- 🚦 **Exit codes** — `exit 0` only when clean, `exit N` for N findings
- 🔎 **Staged diff scanning** — check only what's about to be committed
- 🧪 **18+ tests** — every pattern validated

## Installation

```bash
# From the project directory
pip install -e .

# Or run directly
python -m secretscope scan .
```

## Usage

```bash
# Scan current directory
secretscope scan .

# Scan a specific path
secretscope scan /path/to/project

# Scan staged git changes only
secretscope scan --staged

# JSON output for CI
secretscope scan . --json

# Skip entropy detection (faster, fewer false positives)
secretscope scan . --no-entropy

# Exit with count of critical/high findings
secretscope scan . --exit-code

# List all detectable patterns
secretscope list-patterns
```

### Examples

```bash
# Quick check before commit
$ secretscope scan --staged
✅ No secrets detected. ✨

# Scan config files
$ secretscope scan ~/configs/
╔══════════════════════════════════════════╗
║   🔒  secretscope — scan results         ║
╚══════════════════════════════════════════╝

  Severity breakdown:
    🔶 HIGH: 1

  📁 Files affected: 1

  🔶 /home/user/configs/.env
    🔶 AWS Client ID  L3
       Match: AKIA1234567890123456
       Amazon AWS Access Key ID — grants programmatic API access.
```

## Exit Codes

| Exit Code | Meaning |
|-----------|---------|
| 0 | No secrets detected |
| 1+ | Number of CRITICAL + HIGH findings (non-zero) |

## Supported Patterns

| Pattern | Severity |
|---------|----------|
| AWS Client ID | 🔴 HIGH |
| AWS Secret Key | 🔴 HIGH |
| Google API Key | 🔴 HIGH |
| GitHub PAT (fine-grained) | 🔴 HIGH |
| GitHub PAT (classic) | 🔴 HIGH |
| GitHub OAuth Token | 🔴 HIGH |
| GitLab PAT | 🔴 HIGH |
| Slack Token | 🔴 HIGH |
| Stripe Live Key | 🔴 HIGH |
| SendGrid / Mailgun Key | 🔴 HIGH |
| SSH Private Key | 🔴 CRITICAL |
| JWT Token | 🟡 MEDIUM |
| High-Entropy String | 🟡 MEDIUM |
| Password in connection string | 🔴 HIGH |
| Hard-coded password assignment | 🟡 MEDIUM |

Run `secretscope list-patterns` for the complete list.

## Tests

```bash
cd extensions/secretscope
python -m pytest tests/ -v
```

## Project Structure

```
secretscope/
├── pyproject.toml          # Package config
├── README.md               # This file
├── Decisions.md            # Architecture decisions
├── Flow.md                 # Execution flow
├── secretscope/
│   ├── __init__.py         # Version
│   ├── __main__.py         # python -m support
│   ├── cli.py              # CLI entry point
│   ├── patterns.py         # 20+ secret regex patterns
│   ├── scanner.py          # File/directory scanning logic
│   ├── entropy.py          # Shannon entropy detection
│   └── reporter.py         # Output formatting (text + JSON)
└── tests/
    └── test_secretscope.py # 25 tests
```

## License

MIT