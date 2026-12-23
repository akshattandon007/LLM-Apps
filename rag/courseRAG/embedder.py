"""
Chunk course text and generate embeddings.
"""
import logging
from typing import List, Tuple

import numpy as np
from sentence_transformers import SentenceTransformer

from config import EMBED_MODEL, CHUNK_SIZE, CHUNK_OVERLAP
from models import Course, Chunk

logger = logging.getLogger(__name__)

# Lazy-loaded model singleton
_model = None


def get_model() -> SentenceTransformer:
    """Get or create the embedding model."""
    global _model
    if _model is None:
        logger.info("Loading embedding model: %s", EMBED_MODEL)
        _model = SentenceTransformer(EMBED_MODEL)
    return _model


def chunk_text(text: str, course_id: str, title: str, url: str) -> List[Chunk]:
    """Split text into overlapping chunks."""
    words = text.split()
    chunks = []

    if not words:
        return chunks

    step = CHUNK_SIZE - CHUNK_OVERLAP
    if step <= 0:
        step = CHUNK_SIZE // 2

    for i in range(0, len(words), step):
        chunk_words = words[i : i + CHUNK_SIZE]
        if len(chunk_words) < 20:  # skip tiny trailing chunks
            continue
        chunk_text_str = " ".join(chunk_words)
        chunk_id = f"{course_id}_chunk_{i // step}"
        chunks.append(
            Chunk(
                chunk_id=chunk_id,
                course_id=course_id,
                title=title,
                text=chunk_text_str,
                url=url,
            )
        )

    return chunks


def chunk_courses(courses: List[Course]) -> List[Chunk]:
    """Chunk all courses into embeddable pieces."""
    all_chunks = []
    for course in courses:
        full = course.full_text()
        chunks = chunk_text(full, course.course_id, course.title, course.url)
        all_chunks.extend(chunks)
    logger.info("Created %d chunks from %d courses", len(all_chunks), len(courses))
    return all_chunks


def embed_chunks(chunks: List[Chunk]) -> np.ndarray:
    """Generate embeddings for a list of chunks."""
    model = get_model()
    texts = [c.text for c in chunks]
    logger.info("Embedding %d chunks...", len(texts))
    embeddings = model.encode(texts, show_progress_bar=True, normalize_embeddings=True)
    return np.array(embeddings, dtype=np.float32)


def embed_query(query: str) -> np.ndarray:
    """Generate embedding for a search query."""
    model = get_model()
    emb = model.encode([query], normalize_embeddings=True)
    return np.array(emb, dtype=np.float32)
