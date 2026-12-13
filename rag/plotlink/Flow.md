# Flow.md — PlotLink

## Execution Flow

```
User Input (CLI)
    │
    ▼
plotlink.main.cli()              ← Click group, routes to subcommands
    │
    ├── index command
    │   ├── search_shows(query)   → fetcher.py: TVmaze /search/shows API
    │   ├── [pick show interactively or via --pick]
    │   ├── get_episodes(id,name) → fetcher.py: TVmaze /shows/{id}/episodes API
    │   │   └── _strip_html()     → Remove HTML tags from summaries
    │   ├── MovieMemory.index_episodes(episodes)
    │   │   └── indexer.py:
    │   │       ├── model.encode(texts)       → sentence-transformers (384-dim)
    │   │       ├── collection.add(...)       → ChromaDB PersistentClient
    │   │       └── [batch size: 64 episodes]
    │   └── ✓ "Indexed N episodes from Show"
    │
    ├── find command
    │   ├── MovieMemory.list_shows()          → Show picker for --show filter
    │   ├── MovieMemory.search(query, ...)
    │   │   ├── model.encode([query])         → Embed the scene description
    │   │   ├── collection.query(...)         → ChromaDB vector search
    │   │   │   ├── query_embeddings=[vec]
    │   │   │   ├── n_results=N
    │   │   │   └── where={show_id: N}        ← Optional show filter
    │   │   └── returns [{id, metadata, distance, document}, ...]
    │   └── [Format results with relevance %, summaries]
    │
    ├── list command
    │   └── MovieMemory.list_shows() + show_info()
    │
    ├── remove command
    │   └── MovieMemory.remove_show(show_id)  → ChromaDB collection.delete()
    │
    ├── info command
    │   └── MovieMemory.show_info()           → total_episodes + total_shows
    │
    └── refresh command
        ├── MovieMemory.list_shows()          → Get all indexed shows
        ├── [for each show: get_episodes() + index_episodes()]
        └── ✓ "Refresh complete: N episodes"
```

## Module Dependency Graph

```
plotlink/
│
├── main.py              ← CLI entry point (depends on: models, fetcher, indexer)
├── models.py            ← Data classes: Show, Episode  (standalone)
├── fetcher.py           ← TVmaze API client (depends on: models)
│   └── _rate_limit()    ← 0.3s delay between requests
│   └── _fetch()         ← HTTP GET with caching
│   └── _strip_html()    ← HTML tag removal
│
├── indexer.py           ← Vector DB manager (depends on: models)
│   └── MovieMemory
│       ├── __init__()   ← Init ChromaDB PersistentClient
│       ├── model        ← Lazy-loaded SentenceTransformer
│       ├── index_episodes() → Embed + store
│       ├── search()     → Query + retrieve
│       ├── list_shows() → Grouped show listing
│       └── remove_show() → Delete by show_id
│
└── __init__.py          ← Package metadata
```

## Data Flow

```
                    ┌─────────────────┐
                    │   TVmaze API    │
                    │  (free, no auth)│
                    └────────┬────────┘
                             │ HTTPS GET
                             ▼
┌──────────┐    ┌─────────────────────┐
│ User CLI │───▶│    fetcher.py       │
│ click    │    │ search_shows()      │
│          │    │ get_episodes()      │
└────┬─────┘    └──────────┬──────────┘
     │                     │ Episode[] objects
     │                     ▼
     │             ┌─────────────────┐
     │             │  indexer.py     │
     │             │ SentenceTransformer      ─→ 384-dim vectors
     │             │ ChromaDB (persistent)    ─→ ~/.plotlink/chromadb/
     │             └────────┬────────┘
     │                      │
     ├── index ─────────────┘
     │
     ├── find ──── query → embed → ChromaDB.query() → results
     │
     └── list ──── ChromaDB.get() → grouped by show_id
```

## Key Data Paths

### Path A: Index a Show
```
"plotlink index 'The Office'"
  → search_shows("The Office")
  → Return [Show(id=526, name="The Office", ...)]
  → User picks Show #1 (or --pick 1)
  → get_episodes(26, "The Office")
  → Return [Episode(id=..., season=1, number=1, name="Pilot", ...), ...] (337 episodes)
  → MovieMemory.index_episodes(episodes[0:64])  Batch 1
  → MovieMemory.index_episodes(episodes[64:128]) Batch 2
  → ... (6 batches for 337 episodes)
  → ChromaDB: 337 documents with 384-dim vectors
```

### Path B: Find a Scene```
"plotlink find 'a scene where a character proposes in a rain storm'"
  → model.encode('scene description') → [384-dim query vector]
  → ChromaDB.collection.query(query_embeddings=[vec], n_results=10)
  → Returns [ {metadata: {show_name: "The Office", ...}, distance: 0.72, document: "..."}, ... ]
  → Format: Relevance 64% — The Office S05E12 — "Dinner Party"
  → Summary: "Michael and Jan host a disastrous dinner party..."
```

### Path C: Cross-Show Search```
"plotlink find 'a character says that's what she said' --all-shows"
  → Same as Path B, but no `where` filter
  → Searches ALL indexed shows
  → Could return matches from The Office, Brooklyn Nine-Nine, Parks and Rec, etc.
```