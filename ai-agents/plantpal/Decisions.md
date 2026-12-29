# Decisions.md — Plant Pal

## Architecture & Design Decisions

### 1. CLI-first vs Web/API-first
**Chosen:** CLI-first  
**Rejected:** Web app (Flask/Streamlit), mobile app  
**Why:** This is an AI agent tool designed to be pip-installable and runnable from a terminal. CLI keeps dependencies minimal (stdlib only for core logic), makes it composable in scripts/pipelines, and matches the existing pattern in the LLM-Apps repo. A web UI would add complexity (server management, frontend code) without improving the core diagnostic value.

### 2. Zero external runtime dependencies
**Chosen:** stdlib only (urllib, json, argparse)  
**Rejected:** requests, httpx, click, rich  
**Why:** The tool does exactly two external things: geocoding and LLM API calls. urllib.request handles both with zero pip installs. This means `plantpal` works immediately after `git clone` without a requirements.txt install step — a major UX win for casual users. The tradeoff is slightly more verbose HTTP handling code, but it's contained in two small modules.

### 3. OpenRouter as the LLM provider
**Chosen:** OpenRouter API  
**Rejected:** Direct OpenAI API, Anthropic API, local LLM (Ollama), Hermes SDK  
**Why:** OpenRouter provides a unified API across many models with a single API key. Users can switch models via `--model` without changing code. The repo already has an OpenRouter API key configured. A local LLM would require significant GPU resources and setup. Direct provider APIs would lock users into a single model family. The Hermes SDK adds an unnecessary dependency for a standalone tool.

### 4. Geocoding via Open-Meteo vs Google Maps / Nominatim
**Chosen:** Open-Meteo Geocoding API  
**Rejected:** Google Maps Geocoding API (requires API key + billing), Nominatim (rate-limited, requires User-Agent header), ip-api.com (less accurate for plant care)  
**Why:** Open-Meteo's geocoding is completely free with no API key, returns lat/lon/timezone/country, and is maintained by the same team as the weather API. This keeps the tool truly zero-cost. The rate limit (10000 requests/day) is generous for a personal CLI tool.

### 5. Weather via Open-Meteo vs WeatherAPI / OpenWeatherMap
**Chosen:** Open-Meteo  
**Rejected:** WeatherAPI (requires key, 1M calls/month free tier), OpenWeatherMap (requires key, 60 calls/min free), Visual Crossing (requires key)  
**Why:** Open-Meteo is the only major weather API that requires zero API key for non-commercial use. It provides temperature, humidity, UV index, and weather codes — exactly the data relevant to plant health. The API is fast (<200ms response) and has excellent global coverage.

### 6. Plant knowledge via LLM vs hardcoded database
**Chosen:** LLM-based knowledge  
**Rejected:** Hardcoded plant care database, external plant API (Trefle, PlantNet)  
**Why:** An LLM can handle arbitrary plant species and symptom combinations with nuanced reasoning. A hardcoded database would be thousands of entries and still miss edge cases. External plant APIs either require API keys (PlantNet) or are defunct (Trefle shut down). The LLM approach scales to any plant the user asks about and provides context-aware advice.

### 7. System prompt design — structured output vs freeform
**Chosen:** Structured markdown template in the system prompt  
**Rejected:** JSON schema output, completely freeform generation  
**Why:** A structured prompt with labeled sections (Diagnosis, Symptoms Analysis, Root Causes, Treatment Plan, etc.) produces consistent, scannable output without requiring output parsing. JSON output would need post-processing and feel less human-friendly. Freeform generation would produce inconsistent formatting across queries.

### 8. Temperature setting — 0.7
**Chosen:** 0.7 temperature  
**Rejected:** 0.0 (deterministic), 1.0+ (creative)  
**Why:** Plant diagnosis benefits from some creativity in connecting symptoms to causes (a 0.0 temperature might miss nuanced connections), but too much creativity risks hallucinating treatments. 0.7 is the standard "balanced" setting for factual-but-creative tasks.

### 9. Max tokens — 2048
**Chosen:** 2048 output tokens  
**Rejected:** 1024 (too short for detailed plan), 4096 (too long, expensive)  
**Why:** A good plant diagnosis needs about 1500 tokens for a thorough assessment. 2048 provides comfortable headroom without wasting tokens. The system prompt and user input combined are well under 1024 tokens.

### 10. Module separation — cli / diagnostic / weather / geocode
**Chosen:** Four separate modules  
**Rejected:** Monolithic single file, two-file (cli + everything)  
**Why:** Each module has a single responsibility: CLI handles I/O, diagnostic handles LLM interaction, weather fetches conditions, geocode resolves locations. This makes testing straightforward (mock only the module under test) and allows each piece to evolve independently. A user could import `plantpal.weather` standalone for other projects.

### 11. Error handling — graceful degradation with warnings
**Chosen:** Print warnings to stderr, continue with available data  
**Rejected:** Hard fail on any error, silent ignore  
**Why:** Plant diagnosis is still useful without weather data or geocoding. If Open-Meteo is down, the user still gets an LLM-based diagnosis based on their symptom description. Warnings on stderr inform without interrupting the main output. Hard-failing would be frustrating ("I just want to know why my plant is sad").

### 12. Configuration — CLI args only, no config file
**Chosen:** CLI arguments for all parameters  
**Rejected:** YAML/JSON config file, environment variables (except API key)  
**Why:** The tool has a small number of parameters (plant name, symptoms, light, location). A config file adds complexity for marginal benefit. The API key is the one truly sensitive value, so it lives in an environment variable (OPENROUTER_API_KEY) following the standard practice.

### 13. Test approach — unittest with mocked HTTP
**Chosen:** Python unittest with MagicMock for HTTP calls  
**Rejected:** pytest fixtures, vcr.py (record/replay), integration tests against real APIs  
**Why:** unittest is stdlib — no additional dependency. Mocking HTTP avoids network calls in tests (essential for CI/offline). The test coverage focuses on: WMO code mapping, argument parsing, error handling, and the API call structure. Integration tests against real APIs would be unreliable (rate limits, network flakiness) and require valid API keys in CI.

### 14. Default model — deepseek/deepseek-v4-flash
**Chosen:** deepseek/deepseek-v4-flash as default  
**Rejected:** GPT-4o-mini, Claude Haiku, Llama 3.1 70B  
**Why:** This repo already uses deepseek/deepseek-v4-flash as its primary model (confirmed in config.yaml). It's fast, cost-effective (~$0.14/M input tokens), and capable of detailed plant diagnosis. Users can override with any OpenRouter model via `--model`.

### 15. Package name — plantpal (single word, lowercase)
**Chosen:** `plantpal`  
**Rejected:** `plant-pal` (hyphen not valid in Python package names), `PlantPal` (capital letters), `houseplant_diagnostic` (too verbose)  
**Why:** Single-word lowercase names are standard for PyPI packages, easy to type (`pip install plantpal`), and match the CLI command name. The import is `from plantpal import ...` which reads naturally.
