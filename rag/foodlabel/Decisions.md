# Decisions — foodlabel

## 1. Project scope: RAG over USDA FoodData Central
- **Chosen:** Nutrition/food ingredient RAG system for everyday consumers
- **Rejected:** Recipe recommendation system (too close to recipebox in repo), restaurant menu analyzer (no free API), barcode scanner app (needs hardware)
- **Why:** Solves a daily problem for millions of people with dietary restrictions, allergies, or health goals. USDA FDC is authoritative, free, and well-documented.

## 2. Data source: USDA FoodData Central API
- **Chosen:** USDA FDC API (api.nal.usda.gov) with DEMO_KEY for development
- **Rejected:** OpenFoodFacts API (community-curated, less authoritative), Edamam (requires paid tier), Nutritionix (paid API)
- **Why:** USDA data is government-sourced, comprehensive (SR Legacy, Branded, Foundation, FNDDS), and the DEMO_KEY gives functional access for development.

## 3. Architecture: Local vector store + API hybrid
- **Chosen:** Pre-load common foods into a local sentence-transformers vector store, fall back to live API queries
- **Rejected:** Pure API-only (no semantic search), full database download (too large for a day-build), pure vector-only (misses fresh API results)
- **Why:** Local embeddings give fast semantic search for common queries; live API queries catch niche foods and branded items not in the pre-loaded set.

## 4. Embedding model: all-MiniLM-L6-v2
- **Chosen:** sentence-transformers/all-MiniLM-L6-v2 (384-dim, fast)
- **Rejected:** OpenAI embeddings (cost, API dependency), BAAI/bge-large (too slow on CPU), TF-IDF (poor semantic matching)
- **Why:** 384-dim is small enough for CPU inference in <1s, good semantic quality, MIT license, works offline after first download.

## 5. Vector storage: In-memory numpy with JSON persistence
- **Chosen:** Numpy dot-product similarity with JSON-serialized items
- **Rejected:** FAISS (overkill for <10K items), ChromaDB (extra dependency), SQLite with extensions (complexity)
- **Why:** For 200-500 food items, numpy dot product is <10ms. JSON persistence means zero infrastructure. Easy to debug and extend.

## 6. LLM interface: OpenAI-compatible API
- **Chosen:** Generic OpenAI-compatible chat completions (configurable via env vars)
- **Rejected:** Direct anthropic/vertex SDKs, local LLM (Ollama — adds infra dependency)
- **Why:** Maximizes compatibility — user can point at OpenRouter, OpenAI, Anthropic, or any OpenAI-compatible endpoint. No vendor lock-in.

## 7. CLI as primary interface
- **Chosen:** Interactive and single-query CLI modes
- **Rejected:** Web UI (Flask/Streamlit — adds complexity and deployment), API server (overkill for a single-user tool)
- **Why:** CLI is the fastest path to a working product. Interactive mode gives a REPL-like experience; single-query mode works in scripts.

## 8. Rate limiting: DEMO_KEY compatible
- **Chosen:** 1.1s interval between USDA API calls (1 req/sec limit for DEMO_KEY)
- **Rejected:** No rate limiting (would get 429 errors), batch fetching (complex caching logic)
- **Why:** Respects USDA's terms. With a real API key (3600 req/hr), the interval can be removed.

## 9. Pre-loaded food set: 50 common foods
- **Chosen:** 50 curated everyday foods covering fruits, vegetables, dairy, meats, grains, condiments
- **Rejected:** Full FDC download (400K+ items — too large for a day-build), 10 foods (too limited), random sampling (poor coverage)
- **Why:** 50 foods with 10 results each = ~500 indexed items. Covers 90% of everyday queries. Easy to extend.

## 10. Answer format: Contextual with citations
- **Chosen:** LLM generates answers citing specific food items, nutrients, and ingredients from the retrieved context
- **Rejected:** Just returning raw nutrient tables (not helpful), pure LLM without context (hallucination risk)
- **Why:** Grounded answers with citations build trust. Users see which foods the answer is based on.

## 11. Testing strategy: Unit tests with mocking
- **Chosen:** pytest with mocked API calls for client, vector store, and RAG engine tests
- **Rejected:** Integration tests against live USDA API (rate-limited, flaky in CI), no tests (risky for a shipped tool)
- **Why:** Unit tests catch logic errors without network dependency. Integration can be added later.

## 12. Package structure: Flat namespace
- **Chosen:** `foodlabel/` package with `fdc_client.py`, `vector_store.py`, `rag_engine.py`, `cli.py`
- **Rejected:** Deep nesting (over-engineered for 4 modules), single monolithic file (hard to test)
- **Why:** Flat structure is easy to navigate. Each module has one responsibility.

## 13. LLM temperature: 0.3
- **Chosen:** Low temperature (0.3) for factual, consistent answers
- **Rejected:** Temperature 0.0 (too deterministic, boring), temperature 0.7+ (creative but risks hallucination)
- **Why:** Nutrition questions need factual accuracy. 0.3 balances consistency with natural language.

## 14. Credential management: Environment variables
- **Chosen:** `USDA_FDC_API_KEY`, `LLM_API_KEY`, `LLM_MODEL`, `LLM_BASE_URL` env vars
- **Rejected:** Hardcoded keys (security risk), .env file loading (python-dotnet dependency), config.yaml (extra file to manage)
- **Why:** Environment variables are the universal standard. Works with Docker, CI/CD, and shell profiles.
