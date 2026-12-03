# RecipeBox

> **🍳 Your personal recipe library, searchable by meaning**  
> RAG over your personal recipe collection — add recipes, ask what to cook in plain language, find dishes by ingredient, cuisine, or mood.

---

## What it does

RecipeBox indexes your personal recipe collection (markdown, YAML, or interactive input) using local embeddings and vector search, then lets you ask natural-language questions about what's in your kitchen.

**No API keys required for search.** All embeddings run locally via `sentence-transformers`. Optionally connect an OpenRouter/OpenAI-compatible LLM for meal planning suggestions.

---

## Quick start

```bash
# Install
pip install -e .

# Import your recipes
recipebox import ~/my-recipes/

# Or add one interactively
recipebox add

# Search in plain English
recipebox search "something with chicken and rice for dinner"

# Try the demo (sample recipes included)
recipebox demo

# Interactive Q&A
recipebox interactive
```

---

## Usage

### `recipebox add`
Add a single recipe — either interactively or from a file:

```bash
recipebox add                                         # interactive mode
recipebox add -f ~/recipes/lasagna.md                 # from markdown file
recipebox add -f ~/recipes/thai-curry.yaml            # from YAML file
```

### `recipebox import`
Batch-import from a directory of recipe files:

```bash
recipebox import ~/cookbook/
```

Supports `.md`, `.txt`, `.yaml`, `.yml` files.

### `recipebox search`
Search your collection:

```bash
recipebox search "chicken"                            # keyword + semantic (hybrid)
recipebox search "quick breakfast under 15 minutes"   # works naturally
recipebox search "italian" --mode keyword             # pure keyword mode
recipebox search "dessert" --mode semantic --top-k 5  # semantic only
```

### `recipebox list`
List all recipes in your collection.

### `recipebox stats`
See collection statistics — total recipes, cuisines, meal types, avg prep time.

### `recipebox interactive`
Interactive Q&A mode where you type queries freely:

```
🔍 what can I make with chicken and coconut milk?
🔍 suggest something for breakfast
🔍 Italian recipes
🔍 cuisines
🔍 stats
🔍 quit
```

### `recipebox demo`
Run a demo with 8 built-in sample recipes to test functionality immediately.

---

## Recipe file format

**Markdown (`.md`):**
```markdown
# Recipe Title

- ingredient 1
- ingredient 2

Instructions go here...
```

**YAML (`.yaml`):**
```yaml
title: My Recipe
ingredients:
  - 2 cups flour
  - 1 egg
instructions: Mix and bake at 350°F for 30 min.
cuisine: Italian
meal_type: dinner
prep_time_minutes: 15
cook_time_minutes: 30
servings: 4
tags:
  - pizza
  - classic
```

---

## How it works

1. **Storage** — Recipes are stored as JSON in `~/.recipebox/recipes.json`
2. **Embedding** — Each recipe is embedded via `sentence-transformers` (`all-MiniLM-L6-v2`, 384-dim)
3. **Indexing** — Embeddings go into a local ChromaDB vector store
4. **Search** — Three modes: semantic (vector), keyword (term-match), hybrid (weighted combination)
5. **Interactive** — CLI reads a query, runs hybrid search, displays top results

---

## Tests

```bash
# Install dev dependencies
pip install pytest

# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_search.py -v
```

Test coverage includes: recipe model creation, save/load round-trip, keyword search, hybrid search, CLI argument parsing, empty collection handling, and demo mode.

---

## Project structure

```
recipebox/
├── recipebox/
│   ├── __init__.py      # Version
│   ├── cli.py           # CLI entry point (argparse)
│   ├── indexer.py       # Embedding + ChromaDB vector index
│   ├── models.py        # Recipe dataclass, parsers
│   ├── search.py        # Search orchestration (semantic/keyword/hybrid)
│   ├── storage.py       # Persistent JSON storage
│   └── utils.py         # Text helpers
├── tests/
│   ├── test_storage.py  # Model & storage tests
│   ├── test_search.py   # Search logic tests
│   └── test_cli.py      # CLI argument tests
├── README.md
├── Decisions.md
├── Flow.md
├── pyproject.toml
└── requirements.txt
```

---

## License

MIT