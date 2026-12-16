# Decisions — Goldenglow

## 1. Name: "Goldenglow" over alternatives
- **Chosen**: Goldenglow — evokes golden hour's warm glow, memorable and descriptive.
- **Rejected**: SunSage (too generic), GoldenHour (too on-the-nose), HelioPlan (sounds clinical), DayLight (ambiguous).

## 2. Python MCP server over Node.js/TypeScript
- **Chosen**: Python with `mcp` SDK — repo standard, fastest path to working MCP server.
- **Rejected**: TypeScript MCP SDK (would add toolchain complexity, not consistent with repo), Go (overkill for simple API wrappers).

## 3. Sunrise Sunset API + Open-Meteo over single monolithic API
- **Chosen**: Two specialized free APIs — Sunrise Sunset API for precise twilight/solar data, Open-Meteo for weather.
- **Rejected**: OpenWeatherMap (requires API key, paid tier for some data), WeatherAPI (paid), a single API like Weather.gov (US-only).

## 4. stdio transport over SSE
- **Chosen**: stdio (standard input/output) transport — simplest MCP setup, works with any MCP host without networking.
- **Rejected**: SSE transport (requires HTTP server, adds complexity, not needed for local/CLI MCP use).

## 5. Async MCP server over synchronous wrapper
- **Chosen**: Native async with `asyncio` — MCP SDK is async-native, keeps in line with library design.
- **Rejected**: Sync wrapper around async server (would add indirection without benefit).

## 6. Separate tools (get_sun_times, get_weather, plan_outdoor_activity) over a single uber-tool
- **Chosen**: Three focused tools — lets the LLM call just what it needs, composable.
- **Rejected**: Single `plan_outing` tool (too opinionated, less flexible), per-activity tools (too many).

## 7. Golden hour defined as civil twilight ± 1h around sunrise/sunset over fixed 1-hour window
- **Chosen**: Dynamic calculation based on actual sunrise/sunset times — accounts for latitude and season.
- **Rejected**: Fixed 1-hour window (wrong near equator or poles), sun altitude calculation (requires more complex math without real accuracy gain).

## 8. `parse_time` normalization over raw time string pass-through
- **Chosen**: Normalize all times to 24h HH:MM format for clean JSON output.
- **Rejected**: Pass-through API format (AM/PM varies by locale, harder for LLM to parse), ISO 8601 datetime (too verbose for display).

## 9. Requests library over httpx/aiohttp
- **Chosen**: `requests` — simplest, most widely known, synchronous (called from async handlers via thread pool or directly in non-blocking path).
- **Rejected**: `httpx` (async-native but added dependency complexity for same result), `aiohttp` (heavier, less ergonomic for simple GET calls).

## 10. Weather code mapping (descriptive emoji strings) over raw WMO codes
- **Chosen**: Human-readable weather descriptions with emojis — LLMs and users understand "Heavy rain 🌧️" better than code 65.
- **Rejected**: Raw WMO codes (opaque), no mapping (unhelpful), icon-only (less informative for text-based MCP).

## 11. Activity advice dictionary over LLM-generated advice
- **Chosen**: Curated advice for 10 common activities — deterministic, no extra API calls, consistent quality.
- **Rejected**: LLM-generated advice per request (adds latency and cost, unpredictable quality), generic single advice (too vague).

## 12. Integration-style tests over mocked tests
- **Chosen**: Real API calls in tests — these APIs are free and zero-auth, and real calls validate actual behavior.
- **Rejected**: Mocked HTTP responses (brittle, need updating when APIs change, false confidence), no tests (unacceptable for shipped code).

## 13. `plan_outdoor_activity` returns combined result over separate lookups
- **Chosen**: Single function that merges sun + weather data with activity advice — convenience for the most common use case.
- **Rejected**: Requiring two separate tool calls and assembling manually (worse UX, more tokens).

## 14. Prompt template (`plan_outing`) over no prompts
- **Chosen**: One prompt template that helps the LLM structure a user's outing request properly.
- **Rejected**: No prompts (missed opportunity to guide LLM behavior), too many prompts (clutter).
