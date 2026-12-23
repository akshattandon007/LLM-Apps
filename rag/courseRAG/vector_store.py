"""
FAISS vector store for course embeddings.
"""
import json
import logging
from typing import List, Optional

import faiss
import numpy as np

from config import INDEX_PATH, META_PATH, TOP_K
from models import Chunk, SearchResult

logger = logging.getLogger(__name__)


def build_index(embeddings: np.ndarray, chunks: List[Chunk]) -> faiss.Index:
    """Build a FAISS index from embeddings and save metadata."""
    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)  # Inner product = cosine sim (normalized vectors)
    index.add(embeddings)

    # Save index
    faiss.write_index(index, str(INDEX_PATH))
    logger.info("Index saved to %s (%d vectors, dim=%d)", INDEX_PATH, index.ntotal, dim)

    # Save metadata
    meta = [
        {
            "chunk_id": c.chunk_id,
            "course_id": c.course_id,
            "title": c.title,
            "text": c.text,
            "url": c.url,
        }
        for c in chunks
    ]
    META_PATH.write_text(json.dumps(meta, indent=2))
    logger.info("Metadata saved to %s (%d entries)", META_PATH, len(meta))

    return index


def load_index() -> Optional[tuple]:
    """Load a previously saved index and metadata."""
    if not INDEX_PATH.exists() or not META_PATH.exists():
        return None

    index = faiss.read_index(str(INDEX_PATH))
    meta = json.loads(META_PATH.read_text())
    logger.info("Loaded index (%d vectors) and metadata (%d entries)", index.ntotal, len(meta))
    return index, meta


def search(query_emb: np.ndarray, index: faiss.Index, meta: List[dict], k: int = TOP_K) -> List[SearchResult]:
    """Search the index for the nearest neighbors to query_emb."""
    scores, indices = index.search(query_emb, k)

    results = []
    for i, idx in enumerate(indices[0]):
        if idx < 0 or idx >= len(meta):
            continue
        entry = meta[idx]
        results.append(
            SearchResult(
                course_id=entry["course_id"],
                title=entry["title"],
                chunk_text=entry["text"],
                url=entry["url"],
                score=float(scores[0][i]),
            )
        )

    return results
