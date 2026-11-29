# Errorbreak — Decisions Log

## Decision 1: CLI-first vs Web-first
- **Chosen:** CLI tool with pip-installable package
- **Rejected:** FastAPI web app with browser interface
- **Why:** A CLI tool has zero hosting cost, works offline, and integrates naturally into developer workflows (pipelines, scripts, CI). A web app would need a server, domain, and ongoing maintenance.

## Decision 2: OpenRouter API vs direct provider SDKs
- **Chosen:** OpenRouter as the single API backend
- **Rejected:** Google Gemini Python SDK, OpenAI Python SDK, Anthropic SDK
- **Why:** OpenRouter provides one API key and one endpoint for dozens of vision-capable models. The free-tier models (Gemini 2.0 Flash via OpenRouter) work immediately with no provider-specific SDK. This keeps requirements minimal (just httpx) and lets users swap models without code changes.

## Decision 3: httpx vs requests vs urllib
- **Chosen:** httpx
- **Rejected:** requests (no native async support), urllib (verbose), aiohttp (overkill for CLI)
- **Why:** httpx has a clean sync API, built-in timeout handling, and excellent response streaming. It's modern, maintained, and the de facto standard alongside requests.

## Decision 4: Single-module vs package structure
- **Chosen:** Package with cli.py, analyzer.py, config.py
- **Rejected:** Monolithic single file, or deep hierarchy with >10 modules
- **Why:** A flat 3-module package separates concerns (entry point, core logic, config) without over-engineering. A single file would be hard to test; 10+ modules would be absurd for a tool with ~300 lines of logic.

## Decision 5: Argparse vs Click vs Typer
- **Chosen:** argparse (stdlib)
- **Rejected:** Click (third-party dep), Typer (third-party dep)
- **Why:** The CLI has 5 flags — argparse handles this trivially. Adding Click or Typer as a dependency for such a small interface is unnecessary weight. Argparse is always available.

## Decision 6: Simulated fallback mode
- **Chosen:** Built-in simulated analysis when no API key is configured
- **Rejected:** Requiring API key always, or providing no fallback
- **Why:** Users should be able to run, test, and demo errorbreak without signing up for an API key. The `--simulate` flag returns realistic-looking output immediately. When the user eventually sets ERRORBREAK_API_KEY, the live mode kicks in automatically.

## Decision 7: JSON output option
- **Chosen:** `--json` flag for programmatic consumption
- **Rejected:** Always text-only, or always JSON
- **Why:** Text is the best default (human-readable), but JSON enables piping into jq, dashboards, or CI tooling. Both modes share the same AnalysisResult model — the CLI just formats differently.

## Decision 8: Text-input support alongside image-input
- **Chosen:** Support `--text` flag for pasted error messages
- **Rejected:** Screenshot-only tool
- **Why:** Many error messages are copy-pasted from terminals or logs — no screenshot needed. Supporting both inputs doubles the tool's usefulness with minimal code. The text path uses the same analysis pipeline, just with a text-only prompt.

## Decision 9: Base64 image encoding vs file upload URLs
- **Chosen:** Base64 data URLs in the LLM request
- **Rejected:** Uploading to a temporary hosting service and passing the URL
- **Why:** Base64 encoding keeps everything local and private. No third-party image host, no upload latency, no link expiry. The only cost is ~33% larger request payload, which is negligible for typical screenshots (<5 MB).

## Decision 10: Error severity classification
- **Chosen:** 4 tiers: info, warning, error, critical
- **Rejected:** Binary (error/not-error), 10-tier scale
- **Why:** 4 tiers are intuitive and map well to real-world errors. Binary is too coarse (a lint warning vs a crash are different). A 10-tier scale adds cognitive overhead with no practical benefit. Critical errors also trigger a non-zero exit code (2) so CI pipelines can react.

## Decision 11: Exit code for critical errors
- **Chosen:** Return exit code 2 for critical severity
- **Rejected:** Always exit 0, or always exit 1
- **Why:** Piping errorbreak into a CI pipeline means critical errors should stop the build. Exit code 2 (custom error) distinguishes "analysis ran fine but found a critical error" from "analysis itself failed" (exit code 1).

## Decision 12: Config file support alongside env vars
- **Chosen:** ~/.config/errorbreak/config.json as an alternative to env vars
- **Rejected:** Env vars only, or .env file only
- **Why:** Environment variables are great for CI/CD but annoying for daily use (must re-export on every shell). A config file persists settings. The tool checks env vars first (can override config), then falls back to config file. No runtime dependency on python-dotenv.

## Decision 13: Dependency strategy
- **Chosen:** httpx >=0.27.0 as the sole runtime dependency
- **Rejected:** Including openai/anthropic SDKs, or pinning exact versions
- **Why:** The tool only needs an HTTP client. All LLM communication goes through OpenRouter's REST API, so no provider SDK is needed. The `>=` pin accepts any forward-compatible httpx version without causing resolution conflicts.

## Decision 14: Test strategy
- **Chosen:** pytest with unit tests for all pure functions + mock for network calls
- **Rejected:** End-to-end tests that call live APIs during every test run
- **Why:** Unit tests run instantly and don't require API keys. The simulate mode is tested comprehensively. Live integration tests exist but are skipped unless ERRORBREAK_API_KEY is set. This gives fast feedback during development while still allowing verified-through-testing builds.