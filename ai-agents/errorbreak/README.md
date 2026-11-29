# 🐞 errorbreak

**Screenshot your error, get plain-English fix steps.**

Ever stared at a cryptic error message and wished someone would just *tell you what it means in plain English*? That's errorbreak.

Take a screenshot of any error — terminal crash, app dialog, browser error, CI failure — and errorbreak explains what went wrong and exactly how to fix it.

## Features

- 📸 **Screenshot analysis** — snap any error screen and get an instant breakdown
- 📝 **Text input** — paste error messages directly (no screenshot needed)
- 🎯 **Plain English** — no jargon, no stack trace vomit, just "what happened" and "how to fix it"
- 🚦 **Severity rating** — info, warning, error, or critical
- 🔧 **Actionable steps** — numbered fix steps you can follow immediately
- 🧪 **Simulated mode** — try before you configure any API keys
- 📦 **JSON output** — pipe into dashboards, CI tools, or `jq`

## Install

```bash
pip install errorbreak/
```

## Setup

Get a free API key from [OpenRouter](https://openrouter.ai/) and set it:

```bash
export ERRORBREAK_API_KEY="sk-or-v1-your-key-here"
```

Or save it permanently:

```bash
mkdir -p ~/.config/errorbreak
echo '{"api_key": "sk-or-v1-your-key-here"}' > ~/.config/errorbreak/config.json
```

No API key? No problem — use `--simulate` to see it in action immediately.

## Usage

### Analyze an error screenshot

```bash
errorbreak ~/Desktop/crash-screenshot.png
```

### Paste an error message directly

```bash
errorbreak --text "ModuleNotFoundError: No module named 'openai'"
```

### Try it without an API key

```bash
errorbreak --simulate
```

### Get JSON output (for scripting)

```bash
errorbreak --simulate --json | jq .severity
# "error"
```

### Use a different model

```bash
errorbreak --model "openai/gpt-4o" screenshot.png
```

### In your CI pipeline

```bash
errorbreak ci-failure.png || echo "Fixed: $?"
# Exit code 2 for critical errors — stops the build
```

## Output Example

```
╔══════════════════════════════════════╗
║  ERRORBREAK  ANALYSIS  [   ERROR]  ║
╚══════════════════════════════════════╝

  Type:        ModuleNotFoundError
  Plain English: Python can't find a package you're trying to import.
  Severity:    error

  Root Cause:
    The 'openai' module is not installed in your current Python environment.
    This happens when you try to import a package that pip hasn't installed,
    or when you're running a different Python interpreter than where you
    installed the package.

  Fix Steps:
    1. Install the package: pip install openai
    2. Check which Python you're running: which python
    3. If using a virtual environment, activate it first: source .venv/bin/activate
    4. Verify the install: python -c "import openai"
```

## Tests

```bash
cd errorbreak/
pip install pytest
python -m pytest tests/ -v
```

Tests cover:
- Image loading (local, remote, missing, unsupported format)
- JSON extraction (plain, fenced)
- Response parsing (full, partial, missing fields)
- Simulated analysis output
- CLI argument parsing, help, version, simulate mode
- JSON output format

Integration tests (require `ERRORBREAK_API_KEY`):
```bash
export ERRORBREAK_API_KEY="sk-or-v1-..."
python -m pytest tests/ -v -k "Integration"
```

## Configuration

| Env var | Config file key | Default | Description |
|---------|-----------------|---------|-------------|
| `ERRORBREAK_API_KEY` | `api_key` | — | OpenRouter API key |
| `ERRORBREAK_MODEL` | `model` | `google/gemini-2.0-flash-exp:free` | Model to use |
| `ERRORBREAK_PROVIDER` | `provider` | `openrouter` | API provider |
| `ERRORBREAK_MAX_TOKENS` | `max_tokens` | `1024` | Max response tokens |
| `ERRORBREAK_TEMPERATURE` | `temperature` | `0.3` | LLM temperature (0-1) |
| `ERRORBREAK_CONFIG_DIR` | — | `~/.config/errorbreak/` | Config file directory |

## Architecture

See [Flow.md](./Flow.md) for execution paths and module dependency graph.
See [Decisions.md](./Decisions.md) for architectural trade-offs and rationale.