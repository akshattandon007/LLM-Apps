# 🎁 GiftWise

**Personal gift recommendation RAG — from your notes, for the people you love.**

Stop guessing. GiftWise indexes your personal notes about friends and family (sizes, interests, past gifts, wish lists) into a local vector store, then answers gift questions grounded in what you actually know about them.

```
giftwise ask "what should I get for mom's 60th birthday?"
→ "Your notes say she loves gardening and mentioned wanting a Japanese pruning
   shears. She's a size 8 garden glove. She already has a trowel set from last
   year. Recommendation: Okatsune 103 pruning shears (~$45) — professional
   quality, fits her gardening passion, and she doesn't have one."
```

## ✨ Features

- **Fully local** — all data stays on your machine. No cloud, no accounts, no tracking.
- **Plain-text notes** — create `.txt` files in `~/.giftwise/notes/`. Edit with any text editor.
- **Free & offline** — retrieval works without any API keys. LLM generation is optional.
- **Sample notes included** — run `giftwise init` to get started immediately.
- **LLM-powered** (optional) — connect any OpenAI-compatible API for natural language recommendations.

## 📦 Installation

```bash
pip install giftwise
# Or from source:
pip install -e .
```

**Requirements:** Python 3.10+, 500MB disk for the embedding model.

## 🚀 Quick Start

```bash
# 1. Initialize with sample notes
giftwise init

# 2. Index them
giftwise index

# 3. Ask a question (retrieval only, no LLM needed)
giftwise ask --no-llm "what should I get for Alice?"

# 4. With LLM (set an API key first)
export OPENAI_API_KEY="sk-..."
giftwise ask "birthday gift for Bob under $50?"
```

## 📝 Usage

### Adding notes

```bash
# Add a new person
giftwise add mom "Loves: gardening, cooking, mysteries"
giftwise add mom "Sizes: Medium top, 8 shoe"
giftwise add mom "Birthday: June 15"

# Or edit the file directly
vim ~/.giftwise/notes/mom.txt
```

### Managing notes

```bash
# List everyone
giftwise list

# Show notes for a person
giftwise show mom
```

### Indexing

```bash
# Index all notes
giftwise index

# Re-index a specific person (after editing their file)
giftwise index --person mom
```

### Asking questions

```bash
# Retrieval only (no API key needed)
giftwise ask --no-llm "gift ideas for dad"

# With LLM (requires API key)
giftwise ask "what's a good birthday gift for Alice under $100?"

# Filter to one person
giftwise ask --person bob "what does he need for fishing?"
```

## ⚙️ Configuration

| Env Variable | Default | Purpose |
|---|---|---|
| `GIFTWISE_NOTES_DIR` | `~/.giftwise/notes/` | Where note files are stored |
| `GIFTWISE_CHROMA_DIR` | `~/.giftwise/chroma_db/` | Where vector index is stored |
| `GIFTWISE_LLM_API_KEY` | (same as `OPENAI_API_KEY`) | API key for LLM generation |
| `GIFTWISE_LLM_API_BASE` | `https://api.openai.com/v1` | API base URL (use for OpenRouter, Groq, etc.) |
| `GIFTWISE_LLM_MODEL` | `gpt-4o-mini` | Model name |
| `GIFTWISE_TEMPERATURE` | `0.3` | LLM creativity (0.0-1.0) |
| `GIFTWISE_MAX_TOKENS` | `512` | Max response length |

### Using with OpenRouter (free tier)

```bash
export GIFTWISE_LLM_API_BASE="https://openrouter.ai/api/v1"
export GIFTWISE_LLM_API_KEY="sk-or-..."
export GIFTWISE_LLM_MODEL="meta-llama/llama-3.2-3b-instruct:free"
```

## 🏗 Architecture

```
giftwise/
├── cli.py      # CLI entry point (argparse)
├── config.py   # Paths, env vars, defaults
├── index.py    # Index notes → ChromaDB vector store
└── query.py    # Retrieve → generate recommendations
```

See [Decisions.md](./Decisions.md) for architectural trade-offs and [Flow.md](./Flow.md) for execution traces.

## 📄 License

MIT
