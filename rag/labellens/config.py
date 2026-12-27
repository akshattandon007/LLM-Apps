"""LabelLens — Configuration"""

import os


class Config:
    # Embedding model for RAG
    EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

    # ChromaDB persistence
    CHROMA_DB_DIR = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "data", "chroma_db"
    )

    # Open Food Facts API (free, no auth required)
    OFF_API_BASE = "https://world.openfoodfacts.org/api/v2"

    # USDA FoodData Central API (free tier — DEMO_KEY gives 1,000 req/hr; get a free key at https://fdc.nal.usda.gov/api-key-signup.html)
    USDA_API_BASE = "https://api.nal.usda.gov/fdc/v1"
    USDA_API_KEY = os.environ.get("USDA_API_KEY", "DEMO_KEY")

    # LLM generation (OpenAI-compatible endpoint)
    # Tries in order: LABELLENS_API_KEY, OPENROUTER_API_KEY, OPENAI_API_KEY
    _key = (
        os.environ.get("LABELLENS_API_KEY")
        or os.environ.get("OPENROUTER_API_KEY")
        or os.environ.get("OPENAI_API_KEY")
        or ""
    )
    LLM_API_KEY = _key
    # If using OpenRouter key, auto-detect the base URL
    _base = (
        os.environ.get("LABELLENS_API_BASE") or os.environ.get("OPENAI_BASE_URL") or ""
    )
    if not _base and _key and ("sk-or" in _key or "nexos-team" in _key):
        _base = "https://openrouter.ai/api/v1"
    LLM_API_BASE = _base or "https://api.openai.com/v1"
    LLM_MODEL = os.environ.get("LABELLENS_MODEL", "gpt-4o-mini")

    # RAG retrieval
    RETRIEVAL_K = 5

    # Collection name in ChromaDB
    CHROMA_COLLECTION = "labellens_ingredients"
