# Decisions — GreenBudds

## 1. CLI-first vs Web app
**Chosen:** CLI with optional interactive mode  
**Rejected:** Flask/Streamlit web app, mobile app  
**Why:** A web app adds deployment complexity (server, domain, hosting) and splits user attention. The RAG system is a query → answer tool — CLI is the fastest path to a working product. The interactive mode (`-i`) gives a REPL-like experience for casual use. The CLI can later be wrapped in a web UI without changing the core.

## 2. Local embeddings vs API-based embeddings
**Chosen:** Local sentence-transformers (`all-MiniLM-L6-v2`)  
**Rejected:** OpenAI embeddings API, Cohere embeddings API, Google embeddings  
**Why:** Zero-auth, zero-cost, fully offline. The knowledge base is small (~30KB of text) — a 384-dim model is more than sufficient. API-based embeddings would add latency, cost, and a dependency on internet access. The trade-off is a ~80MB model download on first use, which is acceptable for a CLI tool.

## 3. FAISS vs Chroma vs custom vector search
**Chosen:** FAISS (IndexFlatL2)  
**Rejected:** ChromaDB, Qdrant, Milvus, custom cosine similarity  
**Why:** FAISS is lightweight, installs via pip (`faiss-cpu`), and is the industry standard for local vector search. ChromaDB adds a server process and persistence layer that's overkill for ~100 chunks. Custom cosine similarity would work but lacks the optimization and convenience of FAISS. IndexFlatL2 (brute force) is fine for this scale; no need for IVF or HNSW.

## 4. JSON knowledge base vs scraping live data
**Chosen:** Pre-bundled curated JSON knowledge base  
**Rejected:** Live scraping of USDA/extension.org, API-based plant databases  
**Why:** A bundled KB guarantees offline operation, instant startup, and deterministic behavior. Live scraping adds fragility (site structure changes, rate limiting, network failures) and latency. The curated JSON covers 15+ common houseplants with expert-reviewed information. The `sources` metadata traces each entry back to its origin (USDA, extension.org, university databases) for trust.

## 5. Sentence-transformers model choice
**Chosen:** `all-MiniLM-L6-v2`  
**Rejected:** `all-mpnet-base-v2`, `multi-qa-MiniLM-L6-cos-v1`, `text-embedding-ada-002`  
**Why:** all-MiniLM-L6-v2 offers the best speed/quality trade-off at 384-dim embeddings. It's 5x faster than mpnet with only a 2-3% quality drop for this use case. The multi-qa variant is optimized for search but has less general language understanding. ada-002 is API-based and requires a key.

## 6. Chunking strategy
**Chosen:** Per-plant-overview + per-issue + per-tip chunks  
**Rejected:** Single monolithic plant document, paragraph-level chunks, sliding window chunks  
**Why:** Each plant issue (symptom → cause → treatment) is a self-contained unit of knowledge. Chunking by issue ensures the retrieved context directly answers the user's symptom query. Plant overview chunks provide care context. General tips are separate for holistic advice. Sliding window chunks would create too many near-duplicate entries.

## 7. Response generation: Template vs LLM
**Chosen:** Template-based synthesis with structured formatting  
**Rejected:** Local LLM (LLaMA, Mistral), API-based LLM (OpenAI, Claude, Hermes)  
**Why:** A template approach runs instantly, works offline, and is deterministic — the same query always gets the same answer. The retrieved chunks already contain the diagnosis, causes, and treatment. Templates simply organize and present this information cleanly. An LLM would add latency, cost, and variability. The RAG retrieval is the intelligence; formatting is mechanical.

## 8. Package structure: Flat vs src layout
**Chosen:** Flat package (`greenbuds/` at root)  
**Rejected:** `src/` layout, single-module  
**Why:** A flat layout is simpler for a single-package project. The `src/` layout adds a nesting level without benefit here — there's no shared namespace conflict. Single-module would be too crowded for data.py + embed.py + diagnose.py + cli.py.

## 9. FAISS index caching strategy
**Chosen:** Pickle chunks + FAISS binary index in `/tmp/greenbuds_cache/`  
**Rejected:** SQLite persistence, in-memory-only, Redis  
**Why:** On first run, the system builds the index (~5 seconds). Subsequent runs load from disk in under 0.5 seconds. `/tmp/` is auto-cleaned on reboot, but the index rebuilds on demand. SQLite would be overkill. In-memory-only would make every run slow.

## 10. Test strategy
**Chosen:** Unit tests with mocked KB, no ML model loading in tests  
**Rejected:** Integration tests with real sentence-transformers, end-to-end CLI tests  
**Why:** The ML model adds an 80MB download and non-deterministic float comparisons. Unit tests verify the logic (chunking, response generation, CLI parsing) without the model. The `_generate_response` method is tested directly with pre-built chunks. A separate smoke test validates the full pipeline.

## 11. Python version requirement
**Chosen:** Python >= 3.9  
**Rejected:** Python 3.7, Python 3.12+ only  
**Why:** sentence-transformers and FAISS both support 3.9+. Python 3.7 is EOL. Requiring 3.12+ would exclude users on Ubuntu 20.04 LTS (ships 3.8). 3.9 is the safest minimum.

## 12. Dependency pinning
**Chosen:** Minimum versions in pyproject.toml, not exact pins  
**Rejected:** Exact version pins (`sentence-transformers==2.2.0`), no version constraints  
**Why:** Minimum versions allow pip to resolve conflicts with other installed packages. Exact pins cause installation failures when dependencies shift. No constraints risks breaking with future major releases. The `>=` strategy is the standard for application packages.

## 13. No config file
**Chosen:** CLI flags + code defaults only  
**Rejected:** YAML/TOML config file, environment variables  
**Why:** The system has only two tunables (top_k and kb_path). CLI flags are sufficient — a config file adds complexity without value. If more options are needed later, argparse can grow with them.

## 14. No logging framework
**Chosen:** print-based output only  
**Rejected:** logging module, structlog  
**Why:** This is a CLI tool for end users, not a server process. print() output goes directly to the terminal. Adding logging would clutter output and require log-level configuration. Errors go to stderr via `print(..., file=sys.stderr)`.

## 15. Knowledge base format
**Chosen:** Single JSON file with hierarchical structure  
**Rejected:** CSV, YAML, TOML, SQLite database, multiple Markdown files  
**Why:** JSON is universally supported, human-readable, and supports nested data naturally. The plant → issues → symptoms hierarchy maps directly to JSON objects. CSV would need multiple tables. YAML/TOML are less familiar to most editors. SQLite is overkill for static data. Multiple Markdown files would complicate loading.
