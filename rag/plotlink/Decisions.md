# Decisions.md — PlotLink

## 1. CLI over Web Interface
**Chosen:** Python CLI using Click.
**Rejected:** Web app (Flask/Streamlit), mobile app.
**Why:** CLI is faster to build, doesn't require hosting, and the entire workflow (search show → fetch episodes → index → query) works naturally as piped terminal commands. A web UI would add weeks of frontend work with no functional benefit for a single-user tool.

## 2. TVmaze over Wikipedia as Primary Data Source
**Chosen:** TVmaze REST API (free, no auth, structured episode data).
**Rejected:** Wikipedia API (episode data is inconsistently formatted, requires HTML parsing), IMDb (no free API without enterprise agreement), TVDB (requires API key registration).
**Why:** TVmaze returns clean, structured JSON with episode names, numbers, seasons, summaries, and air dates for 250K+ shows. Zero authentication required. 20 requests/10s rate limit is generous for a CLI tool.

## 3. sentence-transformers (all-MiniLM-L6-v2) over OpenAI Embeddings
**Chosen:** Local sentence-transformers model `all-MiniLM-L6-v2` (384-dim embeddings).
**Rejected:** OpenAI `text-embedding-3-small`/`ada-002` (paid API, requires internet, slower for batch indexing), TF-IDF/BOW (no semantic understanding).
**Why:** `all-MiniLM-L6-v2` is small (~80MB), fast (batch-encode 100+ episodes/second on CPU), and produces semantically meaningful embeddings without needing an API key or internet. TF-IDF would fail on scene descriptions that use different words than the summary.

## 4. ChromaDB over FAISS + Manual Persistence
**Chosen:** ChromaDB (PersistentClient, file-based storage).
**Rejected:** FAISS with numpy serialization, SQLite with manual vector handling, Pinecone/Weaviate (cloud services).
**Why:** ChromaDB provides a complete vector store with metadata filtering, persistence, and query API out of the box. FAISS would require building manual metadata storage and persistence layer. Cloud services require API keys and internet.

## 5. Single-Collection over Per-Show Collections
**Chosen:** One ChromaDB collection with `show_id` metadata for filtering.
**Rejected:** Separate ChromaDB collection per indexed show.
**Why:** A single collection allows cross-show search ("find this scene across ALL shows"). Metadata filtering with `where={"show_id": N}` makes show-specific queries just as fast. Managing hundreds of collections would be more complex.

## 6. In-Memory Cache over Persistent Cache for API Responses
**Chosen:** Simple 5-minute TTL in-memory cache for TVmaze API responses.
**Rejected:** Disk-based cache, no cache.
**Why:** The cache avoids redundant API calls within the same session (e.g., searching, then re-searching). 5-minute TTL prevents stale data. Disk-based cache would add complexity for marginal benefit since episode data rarely changes between sessions.

## 7. Batch Embedding (64 per batch) over One-by-One
**Chosen:** Encode episodes in batches of 64.
**Rejected:** Single encoding per episode, single batch for all episodes.
**Why:** sentence-transformers encodes batches much more efficiently than individual calls (GPU tensor parallelism). A batch of 64 is small enough to avoid OOM on low-RAM machines but large enough to benefit from vectorization.

## 8. HTML Stripping over Raw HTML Storage + Search
**Chosen:** Strip HTML tags from TVmaze summaries before embedding.
**Rejected:** Store and embed raw HTML summaries.
**Why:** TVmaze summaries contain `<p>`, `<b>`, `<i>` tags that add noise to embeddings. A character description like "the <b>main</b> character" should embed based on the words "the main character", not the HTML markup.

## 9. Click CLI over argparse
**Chosen:** Click library for CLI framework.
**Rejected:** argparse (stdlib), typer.
**Why:** Click provides cleaner subcommand routing (`index`, `find`, `list`, `remove`, `info`), automatic help generation, and typed option handling. argparse would require more boilerplate for the multi-command structure. Typer was rejected because Click is already available in the environment.

## 10. Package Structure (plotlink/plotlink) over Flat Module
**Chosen:** Nested package structure with `plotlink/` as installable package.
**Rejected:** Single flat module, single file.
**Why:** Separation into `models.py`, `fetcher.py`, `indexer.py`, and `main.py` keeps each concern isolated and testable. The package structure makes `pip install -e .` work cleanly and supports the `plotlink` console script entry point.

## 11. PersistentClient over In-Memory Client for ChromaDB
**Chosen:** `chromadb.PersistentClient` (saves to `~/.plotlink/chromadb/`).
**Rejected:** `chromadb.Client()` (in-memory only, lost on exit).
**Why:** Episode indexing is expensive (API calls + embedding). Once indexed, data should persist across sessions. The persistent client writes to a predictable path that the user can backup or delete.

## 12. Normalized Distance Score (0-100%) over Raw Distance
**Chosen:** Convert ChromaDB's L2 distance to a human-readable 0-100% relevance score.
**Rejected:** Display raw L2 distance, cosine similarity.
**Why:** L2 distance ranges are unintuitive (0.0 = perfect match, higher = worse). A 0-100% score normalized with `1.0 - min(distance/2.0, 1.0)` gives users an intuitive sense of match quality.

## 13. Skip Special Episodes (No Season/Number) over Including Them
**Chosen:** Filter out episodes where `season` or `number` is null.
**Rejected:** Include all episodes including specials, create synthetic season/number.
**Why:** Specials (behind-the-scenes, recaps, interviews) clutter search results and don't correspond to actual episodes users would remember watching. Their summaries are often generic ("cast interviews about season 3") rather than narratively meaningful.