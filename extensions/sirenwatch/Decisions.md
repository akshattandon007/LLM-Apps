# Decisions.md — SirenWatch

## 1. Why the NWS API instead of a commercial weather API?
**Decision:** Use api.weather.gov (free, no auth, US official source).
**Rejected:** OpenWeatherMap (requires API key, rate-limited free tier); WeatherAPI (paid after 1000 calls/month). NWS is authoritative for US alerts and has no usage limits for non-commercial use.

## 2. Why geocode ZIP codes via Nominatim instead of shipping a DB?
**Decision:** Use OpenStreetMap Nominatim (free, no auth, 1 req/s).
**Rejected:** Ship a ZIP→lat/lng SQLite DB (large file to maintain, stale data); Google Geocoding (paid); uszipcode library (heavy dependency). Nominatim is zero-dependency and always current.

## 3. Why a CLI tool instead of a web app or GUI?
**Decision:** CLI with optional polling mode — fits the "Extensions" category (standalone utility).
**Rejected:** Flask web app (overhead, needs server); Tkinter GUI (platform-specific, heavy). CLI works everywhere Python runs, composable in scripts.

## 4. Why dataclasses instead of dicts for alerts?
**Decision:** Use Python dataclasses with a `from_nws_dict` factory.
**Rejected:** Raw dicts (no type safety, no IDE completion); Pydantic models (heavy dependency). Dataclasses are stdlib, provide clean serialization, and make the API contract explicit.

## 5. Why no OOP beyond dataclasses?
**Decision:** Keep the API client as module-level functions, not a class.
**Rejected:** An `NWSClient` class (adds ceremony without benefit since there's no state to maintain). Functions are simpler to test and import.

## 6. Why `urllib` instead of `requests`?
**Decision:** Use stdlib `urllib.request` — zero external dependencies for HTTP.
**Rejected:** `requests` (popular but an extra install). For two GET endpoints, urllib is adequate and keeps the dependency tree minimal.

## 7. Why rate-limit Nominatim calls in-process?
**Decision:** A module-level `_rate_limited_request` with a 1-second throttle.
**Rejected:** Threading/timer-based approaches (overkill for serial calls); external rate-limiter library (extra dependency). Simple `time.sleep` is reliable and transparent.

## 8. Why `--json` output option?
**Decision:** Provide raw JSON for piping into other tools (jq, scripts, UIs).
**Rejected:** JSON-only output (unfriendly for humans). Both formats are supported via a flag.

## 9. Why no caching layer?
**Decision:** No caching — alert data changes minute-to-minute and should always be fresh.
**Rejected:** File-based or in-memory cache (stale alerts could be dangerous). The NWS API is fast and the data is small.

## 10. Why polling mode (`--poll`) instead of push notifications?
**Decision:** Simple polling loop with configurable interval.
**Rejected:** WebSocket/SSE (NWS doesn't support push for alerts; would need a server); cron-based (less convenient for a single session). Polling is dead-simple and covers the use case.

## 11. Why no email/SMS notifications?
**Decision:** Keep scope narrow — display alerts in terminal, pipe via `--json` for external tooling.
**Rejected:** `smtplib` integration (scope creep, needs email credentials); Twilio (paid). Users can wrap the CLI in their own notification scripts.

## 12. Why treat the NWS API error as a fatal exception?
**Decision:** Raise `NWS_APIError` and let the CLI handle it with a clear message.
**Rejected:** Silent fallback (dangerous — missing alerts is worse than no output); retry loop (could mask a real outage). Fail fast so the user knows the system isn't working.

## 13. Why US-only (NWS limitation)?
**Decision:** Accept the NWS jurisdictional boundary. The tool explicitly targets the US.
**Rejected:** Multi-country support (would need Environment Canada, UK Met Office, etc. — each with different APIs and formats). Better to do one country well.

## 14. Why the `Alert` dataclass flattens nested NWS properties?
**Decision:** Flatten the deeply nested NWS GeoJSON into a flat dataclass.
**Rejected:** Pass through raw GeoJSON (users would need to know NWS schema); nested dataclasses (over-engineered for display). Flattened fields are self-documenting.
