# Decisions — courseRAG

## 1. **Project scope: RAG over MIT OpenCourseWare**
- **Chosen:** Build a semantic search engine over MIT OCW course data using RAG.
- **Rejected:** Building a general-purpose course aggregator (too broad), a tutor chatbot (needs LLM API keys), a study planner (LearnerLane already exists).
- **Why:** MIT OCW has a free, zero-auth REST API with 2,500+ courses. Self-learners have no way to search course content by concept rather than keywords. Pure RAG keeps it simple, buildable in a day, and doesn't depend on paid APIs.

## 2. **Data source: MIT OCW API v1**
- **Chosen:** MIT OCW's public REST API (`ocw.mit.edu/api/v1`).
- **Rejected:** Scraping course HTML pages (fragile, rate-limiting), Coursera API (requires partner access), edX API (requires OAuth), Wikipedia-based course lists (incomplete metadata).
- **Why:** Zero authentication, well-documented JSON responses, includes course descriptions, topics, and instructor data. The API returns paginated results with metadata summaries, and individual course detail endpoints.

## 3. **Embedding model: all-MiniLM-L6-v2**
- **Chosen:** `sentence-transformers/all-MiniLM-L6-v2` (384-dim, fast).
- **Rejected:** `text-embedding-3-small` (OpenAI — costs money, needs API key), `BAAI/bge-large-en` (slower, heavier), `all-mpnet-base-v2` (better quality but 3x slower).
- **Why:** 384-dimensional embeddings are fast to compute and search, good enough accuracy for course-level semantic matching, works offline with no API key. The model downloads once and caches locally.

## 4. **Vector store: FAISS (IndexFlatIP)**
- **Chosen:** FAISS `IndexFlatIP` (inner product = cosine similarity on normalized vectors).
- **Rejected:** ChromaDB (heavier dependency, persistent server), SQLite with vector extension (not always available), Annoy (slower at index building).
- **Why:** FAISS is lightweight, pure CPU, no server needed. Using inner product on normalized embeddings gives cosine similarity ranking. IndexFlatIP is exact search (not approximate) — fine for up to ~100K vectors.

## 5. **CLI interface (not web)**
- **Chosen:** Command-line interface via `main.py` with subcommands (`index`, `search`, `info`).
- **Rejected:** Streamlit web app (needs a browser, harder to run headlessly), FastAPI server (overkill for a single-purpose tool), Jupyter notebook (not a reusable tool).
- **Why:** CLI is the fastest path to a working tool. The user runs it from a terminal or cron. The `rich` library provides formatted output (tables, panels) without a web server.

## 6. **Programming language: Python**
- **Chosen:** Python 3.10+.
- **Rejected:** Go (excellent perf but poor NLP library ecosystem), Node.js (FAISS bindings immature), Rust (steep learning curve, slow to iterate).
- **Why:** Python has mature libraries for embeddings (`sentence-transformers`), vector search (`faiss-cpu`), and HTTP (`requests`). Fastest development cycle for an NLP-heavy tool.

## 7. **Chunking strategy: fixed-size word chunks with overlap**
- **Chosen:** 300-word chunks with 50-word overlap.
- **Rejected:** Sentence-level chunking (too short for course descriptions), paragraph chunking (inconsistent structure across courses), semantic splitting (needs another model).
- **Why:** Course descriptions vary from 50 to 2000+ words. Fixed-size word chunks with overlap ensure each chunk has enough context for meaningful embeddings while capturing continuity across boundaries.

## 8. **Storage: local filesystem**
- **Chosen:** Store index and metadata under `~/.courserag/` (configurable via `COURSERAG_DATA` env var).
- **Rejected:** Cloud storage (S3, GCS — adds auth complexity), SQLite database (unnecessary for read-only search), Redis (requires a server).
- **Why:** The index is purely local — no network needed at query time. Filesystem storage keeps it simple and portable. The env var allows CI or containerized deployments to point elsewhere.

## 9. **Result ranking: cosine similarity via normalized embeddings**
- **Chosen:** Normalize all embeddings to unit length, use FAISS `IndexFlatIP` (inner product = cosine similarity).
- **Rejected:** Euclidean distance (L2) — sensitive to embedding magnitude; dot product on raw embeddings — biased by vector length; learned ranking (needs training data).
- **Why:** Cosine similarity is the standard for sentence embeddings, gives intuitive 0–1 scores, and FAISS `IndexFlatIP` on normalized vectors computes it efficiently.

## 10. **Error handling: fail-fast with clear messages**
- **Chosen:** Raise clear exceptions when index is missing, network fails, or API returns errors. Log warnings for recoverable issues.
- **Rejected:** Silent fallbacks (returning empty results without explanation), retry loops for everything (unnecessary for a CLI tool).
- **Why:** The user needs to know when the index needs rebuilding or the network is down. Fail-fast with actionable error messages reduces debugging time.

## 11. **Test strategy: unit tests with pytest**
- **Chosen:** `pytest` with in-memory test data and temporary files for index tests.
- **Rejected:** Integration tests hitting the live MIT OCW API (slow, flaky), doctests (limited coverage), snapshot tests (brittle).
- **Why:** Unit tests run fast, don't need network access, and can be run offline. The vector store test builds a small FAISS index in a temp directory to verify the full search pipeline.

## 12. **Configuration: environment variables + defaults**
- **Chosen:** `COURSERAG_DATA` env var for data directory, hardcoded defaults for everything else.
- **Rejected:** `.env` file (another dependency), YAML config (over-engineered for 10 lines of settings), CLI flags for every setting (noisy).
- **Why:** A single env var for the data directory covers 90% of customization needs. Everything else has sensible defaults that work out of the box.

## 13. **Progress reporting: Rich console output**
- **Chosen:** `rich` library for formatted tables, panels, and colored output.
- **Rejected:** Plain print statements (hard to read), `tqdm` progress bars alone (no structured output), JSON-only output (user-unfriendly).
- **Why:** Rich makes CLI output readable and polished. The `index` command shows step-by-step progress; `search` renders results in a formatted table with scores and snippets.

## 14. **Fetch cap: MAX_COURSES = 500**
- **Chosen:** Cap at 500 courses for a demo/index run.
- **Rejected:** Fetching all 2,500+ courses (takes 10+ minutes with rate limiting), fetching only 100 (too few for meaningful results).
- **Why:** 500 courses gives a diverse sample across departments and levels while keeping index builds under 5 minutes. The cap is a constant in config.py — easy to raise for a full production index.
