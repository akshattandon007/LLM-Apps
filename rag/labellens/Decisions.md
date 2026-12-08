# Decisions.md — LabelLens

## Why this project exists
Food labels are written in jargon. People with allergies or dietary restrictions struggle to decode ingredient lists, identify hidden allergens, and understand FDA labeling rules. LabelLens is a RAG-powered tool that lets anyone ask plain-English questions about food ingredients and get grounded, document-based answers.

## Decisions

### 1. Architecture: Local RAG over a built-in corpus
- **Decision**: Use a pre-built local knowledge base (ChromaDB + sentence-transformers) instead of querying an external RAG service.
- **Why**: No external service dependency = works offline, zero cost, no data leakage. The allergen knowledge changes slowly (FDA updates occasionally), so a local corpus is practical.
- **Rejected alternatives**: Pinecone (paid, requires internet), LangChain (overkill for this scope), LlamaIndex (adds complexity without benefit).

### 2. Embedding model: all-MiniLM-L6-v2
- **Decision**: Use `sentence-transformers/all-MiniLM-L6-v2` (384-dim, ~80MB).
- **Why**: Smallest usable model that gives decent semantic retrieval. Fast to download, fast to embed, runs on CPU. Good enough for a domain-specific food-ingredient corpus.
- **Rejected alternatives**: `text-embedding-3-large` (paid API, requires internet), `bge-large` (too large for CPU), TF-IDF (no semantic understanding — "caseinate" and "milk" wouldn't match).

### 3. Vector store: ChromaDB
- **Decision**: Use ChromaDB with local persistence.
- **Why**: Simple API, built-in persistence, no separate server. Handles our scale (hundreds of documents) easily.
- **Rejected alternatives**: FAISS (manual persistence, no metadata filtering out of the box), SQLite + cosine sim (would need to reimplement vector search), pgvector (requires PostgreSQL).

### 4. LLM generation: OpenAI-compatible API
- **Decision**: Use the `openai` Python package pointed at any OpenAI-compatible endpoint.
- **Why**: Standard API. Works with OpenAI, OpenRouter, Ollama, vLLM, etc. User can bring their own key and endpoint.
- **Rejected alternatives**: Hardcoding a specific provider (locks users in), using Anthropic API (different SDK, fewer compatible backends), local LLM via llama.cpp (too slow for CPU, huge downloads).

### 5. LLM-free fallback
- **Decision**: Include a fallback answer mode when no API key is configured.
- **Why**: The corpus itself contains structured allergen info. Even without an LLM, the tool can summarize relevant allergen documents. This makes the tool usable immediately after install.
- **Rejected alternatives**: Requiring an API key at all times (blocks immediate use), showing raw retrieved docs (bad UX).

### 6. Built-in allergen knowledge base
- **Decision**: Hardcode the FDA Big 9 allergens and common ingredient definitions as structured Python data.
- **Why**: This data is stable, authoritative, and small. Hardcoding means zero API calls needed for the core knowledge. The FDA updates allergen rules rarely (last addition: sesame in 2023).
- **Rejected alternatives**: Scraping FDA website at runtime (fragile, slow), relying solely on Open Food Facts API (incomplete coverage, rate limits).

### 7. Open Food Facts integration
- **Decision**: Include a lightweight client for the Open Food Facts API.
- **Why**: Lets users look up real products by barcode or name. Free, no auth, CC-licensed data. Covers 3M+ products.
- **Rejected alternatives**: USDA Branded Foods API (requires key, narrower coverage), scraping grocery sites (legal grey area, fragile).

### 8. USDA FoodData Central integration
- **Decision**: Include a client for USDA FoodData Central API.
- **Why**: Authoritative source for ingredient definitions, nutrient data, and food descriptions. Free tier (DEMO_KEY) works for light use.
- **Rejected alternatives**: Wikipedia (unreliable for medical/allergen info), proprietary databases (expensive).

### 9. CLI-first interface
- **Decision**: Build as a command-line tool with --query, --ingredients, --product, and --interactive modes.
- **Why**: Fastest to build, works in any terminal, composable with other tools. Interactive mode covers the "chat with it" use case.
- **Rejected alternatives**: Web UI (requires Flask/Streamlit, more deps, can't run headless), GUI app (platform-specific, overkill).

### 10. Corpus initialization on first run
- **Decision**: Auto-initialize the corpus on first `main.py` invocation.
- **Why**: Zero-friction onboarding. The user doesn't need to remember a separate setup step.
- **Rejected alternatives**: Requiring `--init-corpus` on first run (easy to forget, confusing), shipping pre-built ChromaDB (brittle across platforms).

### 11. Test strategy: unit tests + one live API smoke test
- **Decision**: Unit-test the knowledge base, corpus builder, and data extraction. Make the Open Food Facts API test best-effort (doesn't fail on rate limit).
- **Why**: The core logic is the allergen knowledge and retrieval, which is deterministic. Live API tests are integration-level and flaky.
- **Rejected alternatives**: Mocking all APIs (gives false confidence), requiring full integration suite (slow, flaky).

### 12. Dependencies kept minimal
- **Decision**: Only 5 runtime deps: sentence-transformers, chromadb, requests, openai, numpy.
- **Why**: All are pre-installed in many Python environments. Quick install, small footprint.
- **Rejected alternatives**: Adding LangChain or LlamaIndex (many transitive deps, version conflicts), Streamlit for UI (adds 50+ deps for one interface).

## Key Risks and Mitigations
- **Rate limits on Open Food Facts API**: Mitigated by local corpus — API lookups are optional enhancement.
- **LLM API key required for full answers**: Mitigated by LLM-free fallback mode.
- **Chromadb version compatibility**: Pinned to >=1.5.0, tested with 1.5.9.
- **Embedding model download**: ~80MB on first run. Mitigated by showing progress bar and caching model locally.
