# Flow — courseRAG

## Architecture Overview

```
main.py (CLI entry point)
  ├── cmd_index()          → Fetch → Chunk → Embed → Build Index
  │     ├── fetcher.fetch_all_courses()
  │     │     ├── fetcher.fetch_course_list()     [MIT OCW API: /courses]
  │     │     ├── fetcher.fetch_course_detail()   [MIT OCW API: /courses/{id}]
  │     │     └── fetcher.parse_course()          [raw dict → Course]
  │     ├── embedder.chunk_courses()
  │     │     └── embedder.chunk_text()           [word-split → overlapping chunks]
  │     ├── embedder.embed_chunks()
  │     │     └── embedder.get_model()            [SentenceTransformer]
  │     └── vector_store.build_index()
  │           └── faiss.IndexFlatIP.add()         [save .index + .json]
  │
  ├── cmd_search(query)   → Embed query → Vector search → Display results
  │     ├── embedder.embed_query()
  │     │     └── embedder.get_model()
  │     ├── vector_store.load_index()
  │     ├── vector_store.search()                 [faiss IndexFlatIP.search]
  │     └── rich.Table rendering
  │
  └── cmd_info()          → Load index → Show stats
        └── vector_store.load_index()
```

## Module Dependency Graph

```
main.py
  ├── config.py         (constants, paths, env vars)
  ├── models.py         (Course, Chunk, SearchResult dataclasses)
  ├── fetcher.py        (API calls → Course objects)
  │     ├── config.py
  │     ├── models.py
  │     └── requests
  ├── embedder.py       (chunking + embedding)
  │     ├── config.py
  │     ├── models.py
  │     ├── numpy
  │     └── sentence_transformers
  ├── vector_store.py   (FAISS index CRUD)
  │     ├── config.py
  │     ├── models.py
  │     ├── faiss
  │     └── numpy
  └── searcher.py       (high-level search orchestration)
        ├── config.py
        ├── embedder.py
        └── vector_store.py
```

## Data Flow

### Index Build (`python3 main.py index`)

```
MIT OCW API
    │  GET /api/v1/courses?limit=50&offset=N  (paginated)
    ▼
fetcher.fetch_course_list() → List[raw dict]
    │
    │  For each course (with rate-limit 0.2s between calls):
    │    GET /api/v1/courses/{course_id}  (if description too short)
    │    fetcher.parse_course() → Course dataclass
    ▼
List[Course]
    │
    │  embedder.chunk_courses()
    │    For each Course:
    │      course.full_text() → "Course: ...\nDepartment: ...\n..."
    │      embedder.chunk_text() → List[Chunk]
    ▼
List[Chunk]  (each: course_id, title, text, url)
    │
    │  embedder.embed_chunks()
    │    model.encode([chunk.text for each chunk]) → np.ndarray [N x 384]
    ▼
embeddings: np.ndarray [N_chunks x 384]
    │
    │  vector_store.build_index(embeddings, chunks)
    │    faiss.IndexFlatIP(dim=384).add(embeddings)
    │    json.dump(chunks metadata → courses_meta.json)
    │    faiss.write_index → courses.index
    ▼
✅ Index ready at ~/.courserag/courses.index
```

### Search (`python3 main.py search "quantum machine learning"`)

```
CLI: "quantum machine learning"
    │
    │  embedder.embed_query("quantum machine learning")
    │    model.encode(["quantum machine learning"]) → np.ndarray [1 x 384]
    ▼
query_emb: np.ndarray [1 x 384]
    │
    │  vector_store.load_index()
    │    faiss.read_index → IndexFlatIP [N x 384]
    │    json.load → List[meta]
    ▼
index + metadata
    │
    │  vector_store.search(query_emb, index, meta, k=5)
    │    index.search(query_emb, k=5) → (scores, indices)
    │    Lookup each index in meta → List[SearchResult]
    ▼
List[SearchResult]  (course_id, title, snippet, url, score)
    │
    │  main.py: rich.Table rendering
    ▼
┌────┬────────────────────┬──────────────────────────────────────────────┐
│Score│ Course             │ Snippet                                      │
├────┼────────────────────┼──────────────────────────────────────────────┤
│0.87│ Quantum Mechanics I │ Course: Quantum Mechanics I Department: Physics │
│... │ ...                │ ...                                          │
└────┴────────────────────┴──────────────────────────────────────────────┘
```

## Key Function Call Chains

### `cmd_index()` (full pipeline)
```
cmd_index()
  └─ fetch_all_courses()
       ├─ fetch_course_list()          — paginated HTTP GET
       ├─ parse_course(raw)            — per course
       └─ fetch_course_detail(id)      — only when description is short
  └─ chunk_courses(courses)
       └─ chunk_text(text, id, title, url) — per course
  └─ embed_chunks(chunks)
       └─ get_model() → SentenceTransformer
  └─ build_index(embeddings, chunks)
       └─ faiss.write_index() + json.dump()
```

### `cmd_search(query)` (query path)
```
cmd_search(query)
  └─ search_courses(query)
       ├─ load_index() → (index, meta)
       ├─ embed_query(query) → query_emb
       └─ vector_search(query_emb, index, meta, k)
            └─ index.search(query_emb, k) → results
```

## Configuration Flow

```
config.py
  ├─ OCW_API_BASE, OCW_COURSES_URL    → used by fetcher.py
  ├─ EMBED_MODEL                       → used by embedder.py
  ├─ INDEX_PATH, META_PATH             → used by vector_store.py
  ├─ CHUNK_SIZE, CHUNK_OVERLAP         → used by embedder.py
  ├─ TOP_K                             → used by searcher.py
  └─ DATA_DIR (env COURSERAG_DATA)     → base for all paths
```
