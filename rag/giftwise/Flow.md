# Flow.md — GiftWise

## Execution Overview

GiftWise has three main execution paths:

1. **Indexing** — Read notes files → chunk → embed → store in ChromaDB
2. **Query (retrieval-only)** — Embed query → search ChromaDB → return chunks
3. **Query (with LLM)** — Embed query → search ChromaDB → build context → call LLM → return answer

---

## 1. Module Dependency Graph

```
giftwise/cli.py           ← entry point (argparse dispatch)
    ├── giftwise/config.py    ← paths, env vars, defaults
    ├── giftwise/index.py     ← indexing pipeline
    │   ├── giftwise/config.py
    │   ├── chromadb
    │   └── sentence_transformers
    └── giftwise/query.py     ← retrieval + generation
        ├── giftwise/config.py
        ├── chromadb
        ├── sentence_transformers
        └── openai (optional)

tests/test_giftwise.py    ← integration tests
    └── giftwise/cli.py
```

---

## 2. Indexing Path (`giftwise index`)

```
CLI: giftwise index [--person NAME]
  │
  ├── cli.cmd_index(args)
  │   └── index.index_notes(person=...)
  │       │
  │       ├── 1. Discover files
  │       │   notes_dir() → Path("~/.giftwise/notes/")
  │       │   glob("*.txt") → [alice.txt, bob.txt, ...]
  │       │   (or single file if person filter set)
  │       │
  │       ├── 2. For each file:
  │       │   ├── read_text() → raw string
  │       │   └── _chunk_text(text, person_name, max_chars=800)
  │       │       │
  │       │       └── Split on newlines, accumulate up to 800 chars
  │       │           Returns: [(chunk_text, {person, chunk_id, source}), ...]
  │       │
  │       ├── 3. Connect to ChromaDB
  │       │   PersistentClient(path="~/.giftwise/chroma_db/")
  │       │   get_or_create_collection("giftwise")
  │       │
  │       ├── 4. Generate embeddings (batch)
  │       │   SentenceTransformer("all-MiniLM-L6-v2")
  │       │   model.encode(chunk_texts) → List[List[float]]
  │       │
  │       └── 5. Upsert into ChromaDB
  │           collection.upsert(ids, embeddings, documents, metadatas)
  │
  └── Returns: total_chunks_indexed (int)
```

### Data flow for indexing:
```
notes/*.txt ──read──► raw text ──chunk──► (chunk, metadata) pairs
                                              │
                                              ▼
                                     SentenceTransformer
                                     (all-MiniLM-L6-v2)
                                              │
                                              ▼
                                     embeddings (384-dim float vectors)
                                              │
                                              ▼
                                     ChromaDB PersistentClient
                                     collection "giftwise"
                                     (stored in ~/.giftwise/chroma_db/)
```

---

## 3. Query Path (`giftwise ask`)

### 3a. Retrieval-only (`--no-llm`)

```
CLI: giftwise ask --no-llm "what should I get for mom?"
  │
  ├── cli.cmd_ask(args)
  │   │
  │   ├── 1. Check indexed people
  │   │   index.list_indexed_people()
  │   │   │
  │   │   └── ChromaDB get() → extract unique "person" metadata
  │   │
  │   ├── 2. Retrieve relevant chunks
  │   │   query.retrieve(query, n_results=5, person_filter=None)
  │   │   │
  │   │   ├── SentenceTransformer.encode([query]) → query_embedding
  │   │   ├── ChromaDB collection.query(query_embeddings=[...])
  │   │   │
  │   │   └── Returns: [{document, metadata, distance}, ...]
  │   │
  │   └── 3. Display chunks
  │       Print each chunk with person name and distance
  │
  └── Returns: 0
```

### 3b. With LLM generation (default)

```
CLI: giftwise ask "what should I get for mom's birthday?"
  │
  ├── Steps 1-2 same as retrieval-only above
  │
  ├── 3. Generate recommendation
  │   query.generate(query, context_chunks)
  │   │
  │   ├── Build context string from chunks
  │   │   "[Note about Alice]:\n<chunk_text>"
  │   │   "[Note about Bob]:\n<chunk_text>"
  │   │
  │   ├── Call LLM (OpenAI-compatible)
  │   │   OpenAI(api_key=..., base_url=...)
  │   │   chat.completions.create(
  │   │     model="gpt-4o-mini",
  │   │     messages=[
  │   │       {"role": "system", "content": <system prompt>},
  │   │       {"role": "user", "content": context + question}
  │   │     ]
  │   │   )
  │   │
  │   └── Returns: LLM response text
  │
  └── Print generated recommendation
```

### Data flow for query:
```
User query ──► SentenceTransformer ──► query_embedding
                                            │
                                            ▼
                                   ChromaDB collection.query()
                                            │
                                            ▼
                                   Retrieved chunks (text + metadata)
                                            │
                              ┌─────────────┴─────────────┐
                              ▼                           ▼
                    --no-llm?                    LLM available?
                        │                           │
                        ▼                           ▼
                  Print chunks              Build context string
                                            Call OpenAI-compatible API
                                                    │
                                                    ▼
                                            Print LLM recommendation
```

---

## 4. Initialization Path (`giftwise init`)

```
CLI: giftwise init
  │
  ├── Create ~/.giftwise/notes/ directory
  ├── Write sample alice.txt, bob.txt, charlie.txt
  │
  └── Print instructions for next steps
```

---

## 5. Adding Notes Path (`giftwise add`)

```
CLI: giftwise add <person> <note>
  │
  ├── cli.cmd_add(args)
  │   │
  │   ├── Path("~/.giftwise/notes/<person>.txt")
  │   ├── If exists: append note to existing content
  │   └── If new: create file with note content
  │
  └── Returns: 0
```

---

## Key Design Properties

- **No circular dependencies**: `config.py` has zero internal imports. `index.py` imports only `config.py`. `query.py` imports only `config.py`. `cli.py` imports `config.py`, `index.py`, and `query.py`.
- **Lazy loading**: sentence-transformers and ChromaDB are imported inside function bodies, so `giftwise --help` and `giftwise add` work without these heavy dependencies installed.
- **Optional LLM**: The `openai` import is inside `generate()`, so retrieval works without it.
- **Single entry point**: All commands go through `cli.main()`, which is exposed as both `giftwise` (console_scripts) and `python -m giftwise`.
