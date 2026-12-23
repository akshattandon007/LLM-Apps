"""
High-level search interface for courseRAG.
"""
import logging
from typing import List, Optional

from config import TOP_K
from embedder import embed_query
from vector_store import load_index, search as vector_search
from models import SearchResult

logger = logging.getLogger(__name__)


def search_courses(query: str, k: int = TOP_K) -> List[SearchResult]:
    """Search indexed courses by semantic similarity to the query."""
    index, meta = load_index()
    if index is None:
        raise RuntimeError(
            "No index found. Run 'python3 main.py index' first to build the index."
        )

    query_emb = embed_query(query)
    results = vector_search(query_emb, index, meta, k=k)
    return results
