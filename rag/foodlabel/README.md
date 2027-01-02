# 🍎 foodlabel

**RAG-powered food ingredient & nutrition lookup.**

Ask questions about what's in your food — powered by the USDA FoodData Central database.

```
❓ Is this keto-friendly?
❓ What's maltodextrin?
❓ Does this contain milk protein?
❓ How much sugar is in an apple?
❓ Is oat milk healthier than almond milk?
```

## How it works

1. **Ingests** data from the USDA FoodData Central API (50+ common foods, ~500 items)
2. **Embeds** food descriptions, ingredients, and nutrients with sentence-transformers
3. **Retrieves** the most relevant foods for your question via semantic search
4. **Generates** a grounded answer citing specific nutrients and ingredients

## Quick start

```bash
pip install -r requirements.txt

# Interactive mode
LLM_API_KEY=sk-... python -m foodlabel.cli --interactive

# Single question
LLM_API_KEY=sk-... python -m foodlabel.cli "Is avocado keto-friendly?"
```

## Configuration

| Env var | Default | Description |
|---------|---------|-------------|
| `LLM_API_KEY` | — | Your OpenAI-compatible API key |
| `LLM_MODEL` | `openai/gpt-4o-mini` | Model name |
| `LLM_BASE_URL` | `https://openrouter.ai/api/v1` | API base URL |
| `USDA_FDC_API_KEY` | `DEMO_KEY` | USDA FDC API key (free at api.data.gov) |

## Project structure

```
foodlabel/
├── __init__.py          # Package init
├── cli.py               # Command-line interface
├── fdc_client.py        # USDA FoodData Central API client
├── rag_engine.py        # RAG pipeline
├── vector_store.py      # Local embedding-based vector store
tests/
├── test_fdc_client.py
├── test_vector_store.py
├── test_rag_engine.py
Decisions.md             # Architecture decisions log
Flow.md                  # Execution flow documentation
README.md                # This file
requirements.txt         # Python dependencies
setup.py                 # Package setup
```

## Data source

[USDA FoodData Central](https://fdc.nal.usda.gov/) — the US government's authoritative food composition database. Free, no authentication required for basic queries (DEMO_KEY).

## License

MIT
