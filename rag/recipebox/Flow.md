# Flow.md — RecipeBox

## Execution traces and module dependency graph

---

## Module dependency graph

```
recipebox/
│
├── recipebox/
│   ├── __init__.py          # Package init, version string
│   ├── cli.py ──────────────>  models.py, storage.py, indexer.py, search.py
│   │   Entry point: main() -> argparse -> cmd_*(args) functions
│   │
│   ├── models.py            # Pure data (no dependencies on other modules)
│   │   Recipe            — dataclass with to_dict()/from_dict()/to_search_text()
│   │   SearchResult      — dataclass for (recipe, score, matched_on)
│   │   RecipeCollection  — in-memory container with add/remove/get/__iter__
│   │   recipe_from_text() — parses markdown files → Recipe
│   │   recipe_from_yaml() — parses YAML files → Recipe
│   │
│   ├── storage.py ──────>  models.py
│   │   save_recipes()       — RecipeCollection → JSON → ~/.recipebox/recipes.json
│   │   load_recipes()       — JSON → RecipeCollection
│   │   import_recipes_from_directory() — scans dir → calls recipe_from_*() → adds to collection
│   │
│   ├── indexer.py ──────>  models.py, sentence_transformers (opt), chromadb (opt)
│   │   EmbeddingProvider         — abstract base
│   │   SentenceTransformerProvider — model_name → SentenceTransformer → embed()
│   │   RandomEmbeddingProvider    — random vectors (demo mode)
│   │   RecipeIndex
│   │   ├── index_recipes()    — embeds all recipes → ChromaDB collection
│   │   ├── search()           — query → embed → ChromaDB query → SearchResult[]
│   │   ├── keyword_search()   — term-match on title/ingredients/cuisine/tags
│   │   └── hybrid_search()    — weighted (semantic + keyword) → reranked
│   │
│   ├── search.py ──────>  indexer.py, models.py
│   │   RecipeSearch
│   │   ├── search()           — dispatches to semantic/keyword/hybrid (mode flag)
│   │   ├── suggest_meal()     — keyword search + random pick
│   │   ├── list_cuisines()    — unique cuisines from collection
│   │   ├── list_tags()        — unique tags from collection
│   │   └── stats()            — aggregate collection metrics
│   │
│   └── utils.py              # Pure functions (no module deps)
│       normalize_text()       — lowercase, collapse whitespace
│       extract_ingredient_names() — strip quantities/units
│       format_minutes()        — int → "1h 30min"
│
├── tests/
│   ├── test_storage.py     -> models.py, storage.py
│   ├── test_search.py      -> models.py, indexer.py, search.py
│   └── test_cli.py         -> cli.py (argparse tests)
│
├── pyproject.toml
├── requirements.txt
└── README.md
```

---

## Execution trace: `recipebox search "chicken dinner"`

### Call chain

```
1. recipebox search "chicken dinner" --mode hybrid --top-k 10
     │
     ▼
2. cli.build_parser()
     — parses args: command="search", query="chicken dinner", mode="hybrid", top_k=10
     │
     ▼
3. cli.cmd_search(args)
     │
     ├── 3a. storage.load_recipes(args.data_dir)
     │       └── reads ~/.recipebox/recipes.json → RecipeCollection
     │
     ├── 3b. indexer.RecipeIndex(provider=SentenceTransformerProvider())
     │       └── lazy-loads all-MiniLM-L6-v2 model
     │
     ├── 3c. indexer.RecipeIndex.index_recipes(collection)
     │       └── for each recipe: to_search_text() → embed → ChromaDB.add()
     │
     ├── 3d. search.RecipeSearch(searcher)
     │       └── wraps the index and collection
     │
     ├── 3e. searcher.search("chicken dinner", mode="hybrid", top_k=10)
     │       │
     │       ├── 3e-i  indexer.RecipeIndex.search("chicken dinner", ..., top_k=10)
     │       │           └── embed(query) → ChromaDB.query() → [SearchResult...]
     │       │
     │       ├── 3e-ii indexer.RecipeIndex.keyword_search("chicken dinner", ...)
     │       │           └── for each recipe: check title/ingredients/cuisine/tags → [SearchResult...]
     │       │
     │       └── 3e-iii  Weighted merge (60% semantic + 40% keyword)
     │                    → sort by combined score → top 10 → [SearchResult...]
     │
     └── 3f. Print results (title, cuisine, time, ingredients, score)
```

### Data flow

```
User input: "chicken dinner"
     │
     ▼
[CLI] String → argparse → cmd_search()
     │
     ▼
[Storage] recipes.json → RecipeCollection (list of Recipe objects)
     │
     ├─►[Indexer] Each Recipe.to_search_text() → SentenceTransformer → [384-dim vector]
     │             Vectors → ChromaDB collection
     │
     ├─►[Semantic search] "chicken dinner" → embed → ChromaDB cosine-similarity → scored recipes
     │
     ├─►[Keyword search] "chicken dinner" → split→terms → term-match across all Recipe fields → scored recipes
     │
     ├─►[Hybrid merge] 0.6*semantic + 0.4*keyword → re-sorted
     │
     ▼
[Output] Top N SearchResult → formatted table → stdout
```

---

## Execution trace: `recipebox add -f ~/recipe.yaml`

### Call chain

```
1. recipebox add -f ~/recipe.yaml
     │
     ▼
2. cli.cmd_add(args)
     │
     ├── 2a. storage.load_recipes() → existing RecipeCollection
     │
     ├── 2b. models.recipe_from_yaml(Path("~/recipe.yaml"))
     │       └── yaml.safe_load() → Recipe.from_dict() → Recipe
     │
     ├── 2c. collection.add(recipe) → RecipeCollection
     │
     ├── 2d. storage.save_recipes(collection) → JSON → ~/.recipebox/recipes.json
     │
     └── 2e. indexer.RecipeIndex.index_recipes(collection) → re-index all
```

---

## Execution trace: `recipebox interactive`

### Call chain

```
1. recipebox interactive
     │
     ▼
2. cli.cmd_interactive(args)
     │
     ├── 2a. load recipes → RecipeCollection
     ├── 2b. build RecipeSearch (with SentenceTransformerProvider)
     ├── 2c. Print banner + prompt loop
     │
     └── Loop until "quit":
         │
         ├── "suggest X"  → searcher.suggest_meal(X)
         ├── "stats"      → searcher.stats()
         ├── "cuisines"   → searcher.list_cuisines()
         ├── "tags"       → searcher.list_tags()
         └── <anything>   → searcher.search(text, top_k=5)
```

---

## Key data structures

```
Recipe {
    title: str
    ingredients: list[str]
    instructions: str
    cuisine: str
    meal_type: str         ("breakfast" | "lunch" | "dinner" | "snack" | "dessert")
    prep_time_minutes: int
    cook_time_minutes: int
    servings: int
    tags: list[str]
    source: str
    notes: str
    file_path: str
    date_added: str        (ISO 8601)
}
→ to_search_text() combines ALL fields into a single text blob for embedding

SearchResult {
    recipe: Recipe
    score: float           (0=unrelated, 1=perfect match)
    matched_on: str        ("title" | "ingredient" | "cuisine" ... )
}

RecipeCollection {
    recipes: list[Recipe]
    name: str
    → add() / remove() / get() / __iter__()
}
```

---

## File save/load flow

```
save_recipes():
  RecipeCollection → [r.to_dict() for r in recipes]
                   → json.dump → ~/.recipebox/recipes.json

load_recipes():
  ~/.recipebox/recipes.json → json.load
                           → [Recipe.from_dict(d) for d in data["recipes"]]
                           → RecipeCollection
```

The JSON file is the single source of truth. The ChromaDB index is rebuilt on every search call (fast for <500 recipes — ~2 seconds including model loading).

---

## Module dependency direction

```
cli.py
  ├── models.py     (Recipe, RecipeCollection, parsers)
  ├── storage.py    (save/load/import)
  │   └── models.py
  ├── indexer.py    (embedding + vector search)
  │   └── models.py
  └── search.py     (orchestration)
      ├── indexer.py
      └── models.py

utils.py — no deps, consumed by any module
```

All arrows point inward: `models.py` is the leaf dependency (no dependencies on other RecipeBox modules). `cli.py` depends on everything.