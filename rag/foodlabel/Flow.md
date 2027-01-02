# Flow — foodlabel

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                        CLI (cli.py)                          │
│  ┌──────────┐  ┌───────────────┐  ┌──────────────────────┐  │
│  │ single-   │  │ interactive   │  │ --version / --help   │  │
│  │ query     │  │ (REPL loop)   │  │                      │  │
│  └────┬─────┘  └───────┬───────┘  └──────────────────────┘  │
│       │                │                                     │
│       └────────┬───────┘                                     │
│                ▼                                             │
│          FoodRAGEngine.ask(question)                         │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────┐
│                    RAG Engine (rag_engine.py)                 │
│                                                              │
│  ┌─────────────────┐    ┌──────────────────┐                 │
│  │ initialize()     │    │ ask(question)    │                 │
│  │  ┌──────────┐   │    │  ┌────────────┐  │                 │
│  │  │for food  │   │    │  │_build_     │  │                 │
│  │  │in COMMON_│───┼────┼─▶│context()   │  │                 │
│  │  │FOODS:    │   │    │  └─────┬──────┘  │                 │
│  │  │ search() │   │    │        │         │                 │
│  │  │ add_items│   │    │        ▼         │                 │
│  │  └──────────┘   │    │  ┌────────────┐  │                 │
│  └─────────────────┘    │  │_call_llm() │  │                 │
│                         │  └────────────┘  │                 │
│                         └──────────────────┘                 │
└──────────────────────────────────────────────────────────────┘
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
┌─────────────────┐  ┌──────────┐  ┌──────────┐
│  FDC Client     │  │  Vector  │  │  LLM API │
│  (fdc_client.py)│  │  Store   │  │ (httpx)  │
│                 │  │(vector_  │  │          │
│  • search_foods │  │ store.py)│  │ POST     │
│  • get_food     │  │          │  │ /chat/   │
│  • get_foods_   │  │ • add_   │  │ complet- │
│    list         │  │   items  │  │ ions     │
│  • format_food_ │  │ • search │  │          │
│    summary      │  │ • save   │  │          │
│  • extract_     │  │ • load   │  │          │
│    nutrients    │  └──────────┘  └──────────┘
└────────┬────────┘
         │
         ▼
┌────────────────────┐
│ USDA FoodData      │
│ Central API        │
│ (api.nal.usda.gov) │
│                    │
│ GET /v1/foods/     │
│   search           │
│ GET /v1/food/{id}  │
│ GET /v1/foods/list │
└────────────────────┘
```

## Module Dependency Graph

```
cli.py
  └─▶ rag_engine.py
        ├─▶ fdc_client.py
        │     └─▶ httpx (external)
        ├─▶ vector_store.py
        │     ├─▶ sentence-transformers (external)
        │     └─▶ numpy (external)
        └─▶ httpx (external, for LLM API)
```

## Function Call Chains

### Query Flow
```
cli.main()
  └─ FoodRAGEngine.ask("Is this keto?")
       ├─ FoodRAGEngine.initialize()  [first call only]
       │    └─ FDCClient.search_foods(food_name)  [for each COMMON_FOOD]
       │         └─ httpx.Client.get("foods/search")
       │    └─ FoodVectorStore.add_items(foods)
       │         └─ FoodVectorStore._rebuild_index()
       │              └─ SentenceTransformer.encode(texts)
       │
       ├─ FoodRAGEngine._build_context("Is this keto?")
       │    ├─ FoodVectorStore.search("Is this keto?", top_k=8)
       │    │    └─ SentenceTransformer.encode(["Is this keto?"])
       │    │    └─ np.dot(embeddings, query_vec)
       │    │    └─ np.argsort(scores)[::-1]
       │    ├─ FDCClient.search_foods("keto", page_size=5)
       │    │    └─ httpx.Client.get("foods/search")
       │    └─ format_food_summary(item)  [for each result]
       │         └─ extract_nutrients(item)
       │
       └─ FoodRAGEngine._call_llm(system_prompt, user_prompt)
            └─ httpx.Client.post("chat/completions")
```

### Initialization Flow
```
FoodRAGEngine.initialize()
  └─ for food_name in COMMON_FOODS (50 items):
       └─ FDCClient.search_foods(food_name, page_size=10)
            └─ httpx.Client.get("foods/search", params={query, api_key, pageSize})
       └─ FoodVectorStore.add_items(foods)
            └─ FoodVectorStore._rebuild_index()
  └─ self._initialized = True
```

## Data Flow

```
User Input (question)
    │
    ▼
Query Embedding ──▶ Vector Store Search ──▶ Top-K Food Items
    │                                               │
    ▼                                               │
USDA API Search ────────────────────────────────────┼──▶ Merge & Deduplicate
                                                    │
                                                    ▼
                                          Formatted Context (text)
                                                    │
                                                    ▼
                                          LLM API Call
                                                    │
                                                    ▼
                                          Answer with Citations
```

## Key Design Decisions Affecting Flow

1. **Hybrid retrieval** ensures both semantic matching (vector store) and fresh data (live API) are combined.
2. **Rate limiting** is applied at the FDC client level, so all callers automatically respect USDA limits.
3. **Lazy model loading** — sentence-transformers model loads on first `encode()` call, not at import time.
4. **Auto-initialization** — `ask()` calls `initialize()` if not already done, so single-query mode works seamlessly.
