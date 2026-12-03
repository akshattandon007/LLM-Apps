# Decisions.md — RecipeBox

## 12 architectural decisions with rejected alternatives

---

### 1. CLI-first vs Web UI
**Chosen:** CLI-first  
**Rejected:** Flask web app, Streamlit dashboard  
**Why:** CLI is faster to ship, doesn't require a browser, works headless, and follows the repo convention (every other RAG project is CLI-first). A web layer can be added as a separate project.

---

### 2. Python over TypeScript
**Chosen:** Python 3.10+  
**Rejected:** TypeScript/Node.js  
**Why:** The ML/NLP ecosystem (sentence-transformers, ChromaDB) is Python-native. TypeScript has no mature embedded vector DB that runs without a separate server.

---

### 3. sentence-transformers over OpenAI Embeddings API
**Chosen:** Local sentence-transformers (all-MiniLM-L6-v2)  
**Rejected:** OpenAI `text-embedding-3-small`, Cohere embed, HuggingFace Inference API  
**Why:** Zero API keys, zero cost, works offline. The 384-dim model runs on CPU in <1 sec for <1000 recipes. OpenAI embeddings would require a key + internet + cost per query.

---

### 4. ChromaDB over FAISS
**Chosen:** ChromaDB  
**Rejected:** FAISS, Qdrant (local mode), SQLite + cosine-similarity in Python  
**Why:** ChromaDB is the simplest embedded vector DB — persists to disk, has a Pythonic API, doesn't need a server. FAISS is faster for billion-scale but requires manual ID management and metadata filtering. ChromaDB handles metadata natively.

---

### 5. JSON file storage over SQLite
**Chosen:** JSON files in `~/.recipebox/`  
**Rejected:** SQLite, MongoDB, YAML files  
**Why:** Recipes are low-volume (<500 for most home cooks). JSON is human-readable, easy to debug, trivial to back up. SQLite adds a query layer we don't need since all searching goes through the vector index.

---

### 6. Hybrid search (semantic + keyword) over semantic-only
**Chosen:** Hybrid with configurable weighting (default 60% semantic, 40% keyword)  
**Rejected:** Semantic-only search, keyword-only search  
**Why:** Semantic search handles "something with chicken and rice" beautifully but misses exact ingredient matches. Keyword search catches precise terms. Hybrid balances both. The `--mode` flag lets users pick when they know what they want.

---

### 7. RandomEmbeddingProvider fallback over requiring ML at install
**Chosen:** Demo mode with random embeddings  
**Rejected:** Hard dependency on sentence-transformers for all modes  
**Why:** Lets users try RecipeBox with `recipebox demo` without installing pytorch/sentence-transformers. Random embeddings sort by meaningless vectors but the keyword search fallback still works meaningfully.

---

### 8. Rich/CLI over plain print() formatting
**Chosen:** Rich library for colored output  
**Rejected:** Pure print(), tabulate  
**Why:** Rich renders tables with word-wrap, supports markdown, and is a single dependency. Not chosen for core — just nicer output.

---

### 9. Typed Recipe dataclass over dicts
**Chosen:** `@dataclass` with typed fields  
**Rejected:** Raw dicts, TypedDict, Pydantic models  
**Why:** Dataclasses give type hints, default values, and `asdict()` for serialization without pulling in Pydantic. Dicts are fragile (no schema enforcement).

---

### 10. Markdown + YAML import over recipe-parsing library
**Chosen:** Custom lightweight parsers for `.md` and `.yaml` files  
**Rejected:** recipe-scrapers, jsonld parsers  
**Why:** recipe-scrapers is web-scraping focused and brittle. A simple parser that reads markdown files (title → ingredients → instructions) covers 90% of personal recipe collections.

---

### 11. OpenRouter-optional over bundled LLM
**Chosen:** Suggest mode uses keyword + random selection when no LLM key is configured  
**Rejected:** Bundling openai as a hard dependency  
**Why:** The core feature (search) works without any LLM. Wealth of other RAG projects here use optional OpenRouter connections. No reason to require a paid API for a search tool.

---

### 12. Single-file recipes over database import
**Chosen:** Each recipe is self-contained in the collection JSON  
**Rejected:** Linked recipe IDs, relational schema, normalized ingredient tables  
**Why:** A home cook with 50 recipes doesn't need normalized data. Self-contained documents match RAG's document-retrieval paradigm — each recipe is a retrievable unit.

---

### Rejected ideas considered but not adopted

| Idea | Why rejected |
|------|-------------|
| Web scraping recipes from URLs | Requires per-site parsers, blocks on network, maintenance burden |
| Multi-user support | Single-user tool; multi-user adds auth complexity with no demand |
| OCR from cookbook photos | Out of scope for v1; could be an extension |
| Meal planning calendar | Nice but scope-creep; better as a separate project |
| Nutrition calculation | Requires USDA database + complex parsing; PocketDiet already does this |