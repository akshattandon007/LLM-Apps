# Decisions.md — recipetwist

## 1. Why Flask over Streamlit/Gradio?
**Decision:** Flask + vanilla HTML/CSS/JS.
**Alternatives rejected:** Streamlit (heavy dependency, harder to deploy), Gradio (designed for ML demos, less flexible UI).
**Rationale:** Flask is lightweight, universally deployable (VPS, Docker, Railway), and gives full control over the UI. The JS frontend is minimal and self-contained.

## 2. Why TheMealDB over Spoonacular/Edamam?
**Decision:** TheMealDB (free, no API key required).
**Alternatives rejected:** Spoonacular (150 calls/day free tier, requires API key), Edamam (rate-limited, requires key).
**Rationale:** Zero-auth access means the app works out of the box. TheMealDB has 250+ recipes with structured ingredient/instruction data, which is enough for meaningful remixing.

## 3. Why OpenAI-compatible API over a local model?
**Decision:** OpenAI API (configurable via env vars).
**Alternatives rejected:** Local models via Ollama (too slow on VPS, limited creativity), Claude API (also good but fewer users have keys).
**Rationale:** gpt-4o-mini is cheap, fast, and creative enough for recipe remixing. The client is swappable via OPENAI_BASE_URL — users can point to any OpenAI-compatible endpoint (Together, Groq, etc.).

## 4. Why a fallback remix mode without LLM?
**Decision:** Built-in fallback that does ingredient substitution without any API.
**Rationale:** The app works even without an API key. Users see a demo immediately and can add a key later for the full experience. This also enables automated testing without network calls.

## 5. Why JSON-only LLM response format?
**Decision:** Instruct the LLM to return only JSON, with no markdown fences.
**Alternatives rejected:** Free-form text with regex parsing (brittle), function calling (over-engineered for this scope).
**Rationale:** Strict JSON parsing with a regex fallback for markdown fences keeps the parsing simple and reliable. The `_extract_json` helper handles edge cases (preamble, fences).

## 6. Why a monorepo-style single-directory project?
**Decision:** All source files in one flat directory with a `tests/` subdir.
**Alternatives rejected:** Multi-package structure (overkill for a single-purpose app), Lambda-style serverless (adds deployment complexity).
**Rationale:** A single Flask app with one core module is easy to understand, deploy, and extend. The `twister.py` module encapsulates all business logic.

## 7. Why no database?
**Decision:** Stateless — no database, no persistence.
**Alternatives rejected:** SQLite (adds setup overhead for no benefit), Redis cache (premature optimization).
**Rationale:** The app fetches recipes live from TheMealDB and generates remixes on demand. There's nothing to persist. If caching is needed later, a simple in-memory dict or Flask-Caching can be added.

## 8. Why include cuisine list as a constant rather than always fetching from API?
**Decision:** Hardcoded `CUISINE_LIST` in `twister.py`.
**Alternatives rejected:** Always calling `list.php?a=list` (extra network call on every page load), dynamically building from meal data (incomplete coverage).
**Rationale:** The MealDB cuisine list is static. Hardcoding avoids a startup network call and guarantees consistency. The API's own list is still available via `GET /api/cuisines`.

## 9. Why a dedicated `Twister` orchestrator class?
**Decision:** Single orchestrator class that wraps MealDBAPI + LLMClient.
**Alternatives rejected:** Direct calls from Flask routes (tight coupling), separate service layer (unnecessary abstraction).
**Rationale:** The orchestrator provides a clean API surface for both the Flask app and future CLI usage. Routes stay thin and testable.

## 10. Why `POST /api/remix-random` as a separate endpoint?
**Decision:** Separate endpoint rather than a query param on `/api/remix`.
**Rationale:** Cleaner routing, easier to test, and the two operations have different error semantics (random can fail if the API is down).

## 11. Why ingredient count limited to 8 in fallback mode?
**Decision:** Fallback mode copies up to 8 original ingredients + 3 flavor ingredients.
**Rationale:** TheMealDB recipes often have 10-15 ingredients. Limiting to 8 keeps the output readable and avoids overwhelming the user, while 3 new flavor ingredients give enough "twist" character.

## 12. Why no user accounts or favorites?
**Decision:** Pure anonymous usage.
**Alternatives rejected:** User accounts (adds auth complexity, GDPR requirements), saved favorites (scope creep).
**Rationale:** This is a single-purpose, shareable app. Adding auth would triple the build time and distract from the core value. Users can bookmark or screenshot results.

## 13. Why a gradient orange/red theme?
**Decision:** Warm, food-appeal color palette.
**Alternatives rejected:** Material Design blue (too cold for food), dark mode first (harder to make ingredients pop).
**Rationale:** Warm tones (orange, red, cream) evoke cooking, appetite, and comfort. The gradient header gives a modern feel without heavy CSS frameworks.

## 14. Why separate test for real API calls?
**Decision:** Tests include both mock-based and real-API tests (skipped if API unreachable).
**Rationale:** Mock tests run fast in CI; real API tests validate integration with TheMealDB. The real tests use `pytest.skip()` on network failure so they never block a build.
