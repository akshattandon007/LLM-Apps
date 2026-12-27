"""High-level search interface for courseRAG."""

import logging

from config import TOP_K
from embedder import embed_query
from models import SearchResult
from vector_store import load_index
from vector_store import search as vector_search

logger = logging.getLogger(__name__)


def search_courses(query: str, k: int = TOP_K) -> list[SearchResult]:
    """Search indexed courses by semantic similarity to the query."""
    index, meta = load_index()
    if index is None:
        raise RuntimeError(
            "No index found. Run 'python3 main.py index' first to build the index.",
        )

    query_emb = embed_query(query)
    results = vector_search(query_emb, index, meta, k=k)
    return results
