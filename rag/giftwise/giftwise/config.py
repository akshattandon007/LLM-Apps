"""Configuration management for GiftWise."""

import os
from pathlib import Path

# Default notes directory — user can override with env var
DEFAULT_NOTES_DIR = Path.home() / ".giftwise" / "notes"
DEFAULT_CHROMA_DIR = Path.home() / ".giftwise" / "chroma_db"

# Embedding model — small, fast, free, runs locally
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

# LLM defaults (OpenAI-compatible)
LLM_API_KEY = os.environ.get("GIFTWISE_LLM_API_KEY") or os.environ.get("OPENAI_API_KEY", "")
LLM_API_BASE = os.environ.get("GIFTWISE_LLM_API_BASE", "https://api.openai.com/v1")
LLM_MODEL = os.environ.get("GIFTWISE_LLM_MODEL", "gpt-4o-mini")
LLM_TEMPERATURE = float(os.environ.get("GIFTWISE_TEMPERATURE", "0.3"))
LLM_MAX_TOKENS = int(os.environ.get("GIFTWISE_MAX_TOKENS", "512"))


def notes_dir() -> Path:
    """Return the notes directory, creating it if needed."""
    d = Path(os.environ.get("GIFTWISE_NOTES_DIR", DEFAULT_NOTES_DIR))
    d.mkdir(parents=True, exist_ok=True)
    return d


def chroma_dir() -> Path:
    """Return the ChromaDB directory, creating it if needed."""
    d = Path(os.environ.get("GIFTWISE_CHROMA_DIR", DEFAULT_CHROMA_DIR))
    d.mkdir(parents=True, exist_ok=True)
    return d
