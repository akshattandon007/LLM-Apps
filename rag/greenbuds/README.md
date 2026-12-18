# 🌿 GreenBudds — Plant Health Q&A RAG System

**Diagnose your houseplant's problems using AI-powered search over expert plant care guides.**

Describe your plant's symptoms and get instant diagnosis with causes, treatment, and prevention tips — no app subscription, no API key, no internet required after setup.

## 🚀 Quick Start

```bash
# Install
pip install .

# Diagnose a plant problem
greenbuds "my monstera has yellow leaves and brown spots"

# Interactive mode
greenbuds --interactive

# List all plants in the knowledge base
greenbuds --list-plants
```

## ✨ Features

- **🔍 RAG-powered diagnosis** — Retrieves the most relevant plant care advice from a curated knowledge base of 15+ common houseplants
- **💊 Treatment + Prevention** — Each diagnosis comes with actionable care steps
- **🔄 Interactive mode** — Chat-like REPL for casual browsing
- **📚 15+ houseplants** — Monstera, Pothos, Snake Plant, Fiddle Leaf Fig, Succulents, Peace Lily, ZZ Plant, Spider Plant, Aloe Vera, Calathea, Rubber Plant, English Ivy, Jade Plant, Bonsai, Orchids
- **🔌 Fully offline** — Uses local sentence-transformers + FAISS; no API keys needed
- **🧩 Extensible** — Add new plants by editing the JSON knowledge base

## 📋 Usage

```bash
# Single query
greenbuds "my snake plant has mushy leaves"

# Custom number of sources
greenbuds "why is my peace lily drooping" --top-k 3

# Interactive chat mode
greenbuds -i

# List available plants
greenbuds -l

# Custom knowledge base
greenbuds --kb-path /path/to/plants.json "my aloe is turning brown"
```

## 🏗️ Architecture

```
User Query → Embedding (sentence-transformers) → FAISS Vector Search
    → Retrieved Plant Care Chunks → Template Synthesis → Diagnosis
```

The system uses **Retrieval-Augmented Generation (RAG)**:
1. **Index**: A curated JSON knowledge base is chunked and embedded using `all-MiniLM-L6-v2`
2. **Retrieve**: Your query is embedded and the closest-matching plant issues are found via FAISS
3. **Generate**: A structured diagnosis is synthesized from the retrieved information

## 📁 Project Structure

```
greenbuds/
├── greenbuds/
│   ├── __init__.py      # Package init
│   ├── __main__.py      # python -m greenbuds support
│   ├── cli.py           # CLI entry point (argparse)
│   ├── data.py          # Knowledge base loading & chunking
│   ├── embed.py         # Sentence-transformers + FAISS vector search
│   ├── diagnose.py      # RAG engine & response generation
│   └── data/
│       └── plant_kb.json  # Curated plant care knowledge base
├── tests/
│   └── test_greenbuds.py # Unit tests
├── Decisions.md          # Architecture decisions & trade-offs
├── Flow.md               # Execution trace & module dependency graph
├── pyproject.toml        # Project configuration
└── README.md
```

## 🧪 Tests

```bash
pip install pytest
pytest tests/ -v
```

## 📊 Knowledge Base

The bundled knowledge base covers 15 common houseplants with:
- Care profiles (light, water, humidity, temperature)
- Symptom → Cause → Treatment → Prevention for each issue
- Pest identification
- General plant care tips

**Sources**: USDA Plant Guide, extension.org fact sheets, university agriculture school databases.

## 🔧 Extending

Add new plants by editing `greenbuds/data/plant_kb.json`:

```json
{
  "plants": [{
    "id": "my-new-plant",
    "name": "Scientific name",
    "common_name": "Common Name",
    "common_issues": [{
      "symptom": "Symptom description",
      "causes": ["Cause 1", "Cause 2"],
      "diagnosis_questions": ["Question?"],
      "treatment": "Treatment steps",
      "prevention": "Prevention tips"
    }]
  }]
}
```

Then rebuild the index by running any query — the index auto-rebuilds when the KB changes.

## 📄 License

MIT
