# Flow — GreenBudds

## Execution Trace

```
User Input (CLI query / interactive input)
    │
    ▼
greenbuds/cli.py :: main()
    │  Parses args: query, --interactive, --list-plants, --top-k, --kb-path
    │
    ├── (--list-plants) ──► greenbuds/diagnose.py :: engine.list_plants()
    │                           └─► Returns plant names from KB
    │
    ├── (--interactive) ──► greenbuds/diagnose.py :: engine.interactive_mode()
    │                           └─► REPL loop: user input → diagnose() → print
    │
    └── (query string) ──► greenbuds/diagnose.py :: engine.diagnose(query, top_k)
                                │
                                ▼
                    greenbuds/diagnose.py :: engine.diagnose()
                        │
                        ├── (1) Retrieve: engine.embedder.search(query, k)
                        │        │
                        │        ▼
                        │    greenbuds/embed.py :: PlantEmbedder.search()
                        │        │
                        │        ├── model.encode([query]) → query vector
                        │        │      (sentence-transformers all-MiniLM-L6-v2)
                        │        │
                        │        └── index.search(query_vector, k) → distances + indices
                        │               (FAISS IndexFlatL2)
                        │
                        ├── (2) Extract metadata from top chunks
                        │        ├── matched_plants (set of names)
                        │        └── matched_symptoms (set of symptoms)
                        │
                        └── (3) Generate response: _generate_response(query, chunks)
                                 │
                                 ├── Separate chunks by type (issue / plant_overview / general_tip)
                                 ├── Build diagnosis text from best issue match
                                 ├── Extract treatment from chunk text
                                 └── Extract prevention from chunk text
```

## Initialization Flow

```
greenbuds/cli.py :: main()
    │
    ▼
greenbuds/data.py :: load_knowledge_base(path)
    │  Reads JSON file → parses into KnowledgeBase dataclass
    │  (list of Plant → each with list of PlantIssue)
    │
    ▼
greenbuds/diagnose.py :: DiagnosisEngine.__init__()
    │  Creates PlantEmbedder (no model loaded yet)
    │
    ▼
greenbuds/diagnose.py :: engine.load(kb)
    │
    ├── greenbuds/data.py :: chunk_knowledge_base(kb)
    │      Converts KB into list of searchable text chunks
    │      (plant_overview chunks + issue chunks + general_tip chunks)
    │
    └── greenbuds/embed.py :: PlantEmbedder.load_index(chunks)
           │
           ├── Try loading cached index from /tmp/greenbuds_cache/
           │      (faiss.index + chunks.pkl)
           │
           └── If cache miss: build_index(chunks)
                  │
                  ├── model.encode(all_chunks) → all embeddings
                  │
                  └── faiss.IndexFlatL2(dim).add(embeddings)
                         └── Save to cache
```

## Module Dependency Graph

```
greenbuds/
├── __init__.py          (version constant)
├── __main__.py          (delegates to cli.main())
├── cli.py               (argparse, I/O)
│   ├── depends on: diagnose.py, data.py
│   └── entry_point: main()
├── data.py              (KB loading, chunking)
│   ├── depends on: json (stdlib), dataclasses (stdlib)
│   └── exports: KnowledgeBase, Plant, PlantIssue, load_knowledge_base,
│                chunk_knowledge_base
├── diagnose.py          (RAG engine, response generation)
│   ├── depends on: data.py, embed.py
│   └── exports: DiagnosisEngine
├── embed.py             (embeddings, vector search, caching)
│   ├── depends on: sentence-transformers, faiss, numpy
│   └── exports: PlantEmbedder
└── data/
    └── plant_kb.json    (curated knowledge base, 15 plants)

tests/
└── test_greenbuds.py    (unit tests with mocked KB)
```

## Data Flow

```
User Query ("my monstera has yellow leaves")
    │
    ▼
┌─────────────────────────────────────────────────┐
│              DIAGNOSE (diagnose.py)              │
│                                                   │
│  query ──► embedder.search(query)                 │
│                │                                  │
│                ▼                                  │
│  [issue-chunk-1]  [issue-chunk-2]  [tip-chunk]   │
│  (distance 0.32)  (distance 0.51)  (distance 0.78)│
│                │                                  │
│                ▼                                  │
│  _generate_response(query, chunks)                │
│       │                                           │
│       ▼                                           │
│  {                                                 │
│    diagnosis: "Yellow leaves... causes...",       │
│    treatment: "Adjust watering...",               │
│    prevention: "Water when top 2 inches dry...",  │
│    matched_plants: ["Monstera deliciosa"],        │
│    matched_symptoms: ["Yellowing leaves"]          │
│  }                                                 │
└─────────────────────────────────────────────────┘
    │
    ▼
Formatted CLI output
```

## Key Paths

| Path | Purpose |
|------|---------|
| `greenbuds/cli.py :: main()` | CLI entry — parse args, load KB, dispatch |
| `greenbuds/data.py :: load_knowledge_base()` | Read JSON → structured dataclasses |
| `greenbuds/data.py :: chunk_knowledge_base()` | KB → searchable text chunks |
| `greenbuds/embed.py :: PlantEmbedder.build_index()` | Chunks → embeddings → FAISS index |
| `greenbuds/embed.py :: PlantEmbedder.search()` | Query → vector search → top chunks |
| `greenbuds/diagnose.py :: DiagnosisEngine.diagnose()` | Full RAG pipeline: search → extract → generate |
| `greenbuds/diagnose.py :: DiagnosisEngine._generate_response()` | Template synthesis from retrieved chunks |
| `greenbuds/diagnose.py :: DiagnosisEngine.interactive_mode()` | REPL loop for interactive use |
