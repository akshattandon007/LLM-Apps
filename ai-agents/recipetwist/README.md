# 🍳 recipetwist — AI Recipe Remixer

Give it a classic dish and a target cuisine — it remixes the recipe into a fusion masterpiece.

**Example:** Tacos → Japanese → *Tokyo Tacos* with soy-marinated fish, pickled daikon, and wasabi crema.

## ✨ Features

- **Search any dish** from TheMealDB's 250+ recipe database
- **Pick a target cuisine** from 20 world cuisines (Italian, Japanese, Indian, Thai, Mexican, etc.)
- **AI-powered remix** — the LLM rewrites ingredients, instructions, and gives you a fusion name
- **Fallback mode** — works even without an API key (smart ingredient substitution)
- **"Surprise Me"** button for random discovery
- **Beautiful web UI** — responsive, works on mobile

## 🚀 Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set your OpenAI API key (optional — fallback mode works without it)
export OPENAI_API_KEY="sk-..."

# 3. Run the app
python app.py
```

Open **http://localhost:8080** in your browser.

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | — | OpenAI API key (optional; fallback mode without it) |
| `OPENAI_BASE_URL` | — | Custom API endpoint (e.g., for Together/Groq) |
| `LLM_MODEL` | `gpt-4o-mini` | Model name to use |
| `PORT` | `8080` | Web server port |
| `SECRET_KEY` | auto | Flask session key |
| `DEBUG` | `false` | Enable Flask debug mode |

## 🧪 Running Tests

```bash
pip install pytest
pytest tests/ -v
```

Tests include both mock-based unit tests and real API integration tests (skipped if API is unreachable).

## 🏗 Architecture

- **`app.py`** — Flask web server with REST API routes
- **`twister.py`** — Core logic: MealDB API client, LLM client, fallback remixer
- **`templates/index.html`** — Single-page web UI
- **`tests/test_twister.py`** — Test suite

## 📡 API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/` | Web UI |
| `GET` | `/api/search?q=chicken` | Search dishes by name |
| `POST` | `/api/remix` | Remix a dish `{"dish":"Tacos","cuisine":"Japanese"}` |
| `POST` | `/api/remix-random` | Remix a random dish `{"cuisine":"Indian"}` |
| `GET` | `/api/cuisines` | List all target cuisines |
| `GET` | `/health` | Health check |

## 📄 License

MIT — built for the joy of fusion cooking.
