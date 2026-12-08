# Flow.md — LabelLens

## Module Dependency Graph

```
main.py
  ├── config.py              (Config class — settings/constants)
  ├── rag_engine.py
  │     ├── config.py
  │     ├── data_sources.py
  │     │     ├── config.py
  │     │     └── (requests → external APIs: Open Food Facts, USDA)
  │     ├── sentence-transformers  (embedding model)
  │     └── chromadb               (vector store)
  └── tests/
        ├── __init__.py
        └── test_labellens.py
              ├── data_sources.py
              └── config.py
```

## Execution Flow

### A. Initialization (on first `main.py` run)

```
main.main()
  │
  ├── parse_args()                 → determine mode
  │
  └── initialize_corpus()
        │
        ├── _get_chroma_client()   → create ChromaDB PersistentClient
        ├── get/create collection  → "labellens_ingredients"
        ├── build_allergen_corpus()
        │     ├── iterate BIG_9_ALLERGENS dict
        │     │     ├── for each: create main allergen doc
        │     │     └── for each: create individual name docs (top 5)
        │     └── iterate COMMON_INGREDIENTS dict
        │           └── create info doc per ingredient
        ├── _embed(texts)          → SentenceTransformer.encode()
        └── collection.add()       → store embeddings + docs in ChromaDB
```

### B. Query flow (`--query "Is caseinate safe for milk allergy?"`)

```
main.main()
  │
  ├── initialize_corpus()         → no-op if already built
  │
  ├── retrieve(query)
  │     ├── _embed([query])        → embed query with same model
  │     ├── collection.query()     → cosine similarity search in ChromaDB
  │     └── return top-k documents with content + metadata
  │
  └── generate_answer(query, context)
        ├── build system prompt    → "You are LabelLens..."
        ├── build user prompt      → context + user question
        ├── OpenAI client          → chat.completions.create()
        │     └── on failure → _fallback_answer()
        └── return answer text
```

### C. Ingredient list analysis (`--ingredients "water, caseinate, soy lecithin"`)

```
main.main()
  │
  ├── initialize_corpus()
  │
  └── analyze_ingredient_list(text)
        ├── retrieve(text)                    → broad query over full list
        ├── for each individual ingredient:
        │     └── retrieve(ingredient, k=2)   → targeted lookup
        ├── deduplicate results
        └── generate_answer(query, context)
              └── (same LLM flow as above)
```

### D. Product lookup (`--product "peanut butter"`)

```
main.main()
  │
  └── search_off_products(query)
        ├── GET {OFF_API_BASE}/search
        │     params: search_terms, page_size, json=1
        └── for each result:
              └── extract_ingredients(product)
                    → return product_name, ingredients_text, allergens, traces
```

### E. Interactive mode (`--interactive`)

```
main.main()
  │
  └── interactive_mode()
        ├── initialize_corpus()
        └── loop:
              ├── read user input
              ├── if comma-separated → analyze_ingredient_list()
              │     └── (see flow C)
              ├── else → retrieve() + generate_answer()
              │     └── (see flow B)
              └── print answer
```

## Data Flow Diagram

```
┌──────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  User Input  │────▶│   main.py CLI    │────▶│  rag_engine.py  │
│  (query/     │     │  (argparse)      │     │  (retrieve +    │
│   ingredients│     └──────────────────┘     │   generate)     │
│   /product)  │                              └────────┬────────┘
└──────────────┘                                       │
                                               ┌───────┴────────┐
                                               │  ChromaDB      │
                                               │  (vector store) │
                                               └───────┬────────┘
                                                       │
                                               ┌───────┴────────┐
                                               │ data_sources.py│
                                               │  (built-in KB  │
                                               │   + APIs)      │
                                               └───────┬────────┘
                                                       │
                                    ┌──────────────────┼──────────────────┐
                                    ▼                  ▼                  ▼
                            ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
                            │ BIG_9        │  │ Open Food    │  │ USDA         │
                            │ ALLERGENS    │  │ Facts API    │  │ FoodData     │
                            │ (hardcoded)  │  │ (free)       │  │ Central API  │
                            └──────────────┘  └──────────────┘  └──────────────┘
```

## Call Chain (Function Level)

```
main()
  ├── initialize_corpus(force=False)
  │     ├── _get_chroma_client()
  │     ├── build_allergen_corpus()
  │     │     ├── BIG_9_ALLERGENS dict iteration
  │     │     └── COMMON_INGREDIENTS dict iteration
  │     ├── _embed(texts)
  │     │     └── SentenceTransformer.encode()
  │     └── collection.add()
  │
  ├── retrieve(query, k=5)
  │     ├── _get_chroma_client()
  │     ├── _embed([query])
  │     └── collection.query()
  │
  ├── generate_answer(query, context, model)
  │     ├── OpenAI().chat.completions.create()
  │     └── _fallback_answer(query, context)  [on error]
  │
  ├── analyze_ingredient_list(ingredient_text)
  │     ├── retrieve(ingredient_text)
  │     ├── for each ingredient: retrieve(ingredient)
  │     ├── deduplicate
  │     └── generate_answer()
  │
  └── search_off_products(query)
        └── requests.get(OFF_API_BASE + "/search")
```
