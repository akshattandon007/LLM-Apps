# Decisions.md — GiftWise

## 1. CLI vs Web App
**Chosen:** CLI (Python argparse)  
**Rejected:** Flask/FastAPI web app, Streamlit GUI  
**Why:** GiftWise manages personal, private data. A CLI keeps everything local — no server, no browser, no data leaves the machine. It's also faster to build and simpler for a power-user audience. A web UI could be added later as `giftwise ui`.

## 2. Python over Go/Rust
**Chosen:** Python 3  
**Rejected:** Go, Rust, Node.js  
**Why:** The RAG stack (ChromaDB, sentence-transformers, OpenAI SDK) is Python-native. Building the same in Go or Rust would require wrapping C/C++ libraries or implementing vector search from scratch. Python delivers the fastest path to a working product.

## 3. Local ChromaDB vs Cloud Vector Store
**Chosen:** ChromaDB (PersistentClient)  
**Rejected:** Pinecone, Weaviate Cloud, Qdrant Cloud  
**Why:** ChromaDB runs entirely locally — no API keys, no network calls, no cost, no privacy exposure. PersistentClient saves to disk so the index survives restarts. Pinecone et al. are great for production but add cost, latency, and a dependency on a cloud service for what should be a local tool.

## 4. Sentence-Transformers vs OpenAI Embeddings
**Chosen:** `all-MiniLM-L6-v2` via sentence-transformers  
**Rejected:** `text-embedding-3-small` (OpenAI), `text-embedding-ada-002`  
**Why:** Local embeddings = zero cost, zero API keys, offline operation, no data sent to third parties. `all-MiniLM-L6-v2` is 80MB, runs on CPU in milliseconds, and produces 384-dim vectors that are good enough for personal note retrieval. OpenAI embeddings would require an API key and send note content to their servers — unacceptable for private gift notes.

## 5. Overlapping Chunking Strategy
**Chosen:** Fixed-size chunks (800 chars) with no overlap, split on newlines  
**Rejected:** Sliding window with overlap, sentence-aware splitting, token-based splitting  
**Why:** Gift notes are short, semi-structured text files (10-30 lines). Overlap would create redundant chunks and waste vector store space. Splitting on newlines preserves semantic boundaries (each line is a distinct fact). 800 chars is generous enough to capture multi-line entries while keeping chunks focused.

## 6. Person-Per-File Organization
**Chosen:** One `.txt` file per person in `~/.giftwise/notes/`  
**Rejected:** JSON database, SQLite, single YAML file  
**Why:** Plain text files are the most universal, human-readable, and easy to edit format. Users can create them with any text editor, sync them via Dropbox/iCloud, and version them with git. The filename serves as the person's identifier.

## 7. LLM Integration Pattern
**Chosen:** OpenAI-compatible API (default `gpt-4o-mini`) with env-var configuration  
**Rejected:** Local LLM (Ollama/Llama.cpp), hardcoded provider  
**Why:** `gpt-4o-mini` is cheap ($0.15/M input tokens), fast, and produces excellent gift recommendations. The OpenAI-compatible interface means users can swap to OpenRouter, Groq, or any compatible provider via env vars. Local LLMs are an option but require GPU/quantization setup that complicates the "install and run" experience.

## 8. No LLM Fallback Mode
**Chosen:** `--no-llm` flag shows raw retrieved notes without LLM generation  
**Rejected:** Requiring an LLM API key for all functionality  
**Why:** The tool should be useful even without an LLM. Users can see what notes are relevant to a query and make their own gift decisions. The RAG retrieval itself (ChromaDB + sentence-transformers) works entirely offline and free.

## 9. Argparse over Click
**Chosen:** argparse (stdlib)  
**Rejected:** Click, Typer  
**Why:** argparse is in the Python standard library — zero dependencies, zero install overhead. For a tool with 6 subcommands, Click's decorators add complexity without enough benefit. argparse keeps the dependency footprint minimal.

## 10. Metadata in ChromaDB
**Chosen:** Store person name and chunk ID as metadata on each embedding  
**Rejected:** Separate SQLite index mapping chunks to people  
**Why:** ChromaDB's metadata filtering is sufficient for person-based retrieval. A separate index would add complexity and a synchronization point. The metadata approach means one query returns both the text and who it's about.

## 11. Upsert Instead of Delete+Reindex
**Chosen:** `collection.upsert()` to update notes  
**Rejected:** Delete all + reindex from scratch on every run  
**Why:** Upsert replaces only the chunks that have changed (same chunk ID = same content hash prefix). This is faster and preserves embeddings for unchanged notes. Full reindex would be wasteful for the typical use case of adding one note at a time.

## 12. Test Strategy
**Chosen:** Integration tests that exercise the full pipeline (init → add → index → ask) with temp directories  
**Rejected:** Pure unit tests with mocked ChromaDB  
**Why:** The core value of GiftWise is the integration between indexing, retrieval, and generation. Testing with real ChromaDB and real sentence-transformers catches real issues. Mocking would test the code structure but miss embedding quality, ChromaDB API changes, and end-to-end correctness.

## 13. Config via Environment Variables
**Chosen:** Environment variables (`GIFTWISE_*`) with sensible defaults  
**Rejected:** Config file (`~/.giftwise/config.toml`), CLI flags for every option  
**Why:** Environment variables are the standard for API keys and path overrides. They compose well with `.env` files, Docker, and CI. CLI flags for model/endpoint would make every command verbose. The defaults work for 90% of users.

## 14. No Authentication System
**Chosen:** No auth — fully local, single-user  
**Rejected:** Multi-user with login, shared gift lists  
**Why:** Gift notes are deeply personal. A multi-user system would require accounts, encryption, and sharing logic — all of which complicate the architecture and attack surface. Single-user local keeps the tool simple and private.
