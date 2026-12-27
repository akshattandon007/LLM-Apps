"""Embedding and vector search for the plant knowledge base.

Uses sentence-transformers for local embeddings and FAISS for
efficient similarity search — no external API needed.
"""

import os
import pickle  # nosec
import tempfile

import numpy as np

# Cache directory for pre-built index
CACHE_DIR = os.path.join(tempfile.gettempdir(), "greenbuds_cache")
INDEX_FILE = os.path.join(CACHE_DIR, "faiss_index.pkl")
CHUNKS_FILE = os.path.join(CACHE_DIR, "chunks.pkl")


class PlantEmbedder:
    """Handles embedding and retrieval over the plant knowledge base."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        self.model = None
        self.index = None
        self.chunks = []
        self._loaded = False

    def _lazy_load_model(self):
        """Load sentence-transformers model on first use."""
        if self.model is not None:
            return
        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(self.model_name)
        except ImportError:
            raise ImportError(
                "sentence-transformers is required. Install with: "
                "pip install sentence-transformers"
            )

    def build_index(self, chunks: list[dict]) -> None:
        """Build a FAISS index from text chunks."""
        self._lazy_load_model()

        texts = [c["text"] for c in chunks]
        embeddings = self.model.encode(texts, show_progress_bar=False)

        import faiss
        dimension = embeddings.shape[1]
        self.index = faiss.IndexFlatL2(dimension)
        self.index.add(embeddings.astype(np.float32))
        self.chunks = chunks
        self._loaded = True

        # Cache to disk
        os.makedirs(CACHE_DIR, exist_ok=True)
        faiss.write_index(self.index, os.path.join(CACHE_DIR, "faiss.index"))
        with open(CHUNKS_FILE, "wb") as f:
            pickle.dump(chunks, f)

    def load_index(self, chunks: list[dict] | None = None) -> bool:
        """Try to load a cached index from disk."""
        index_path = os.path.join(CACHE_DIR, "faiss.index")
        chunks_path = CHUNKS_FILE

        if os.path.exists(index_path) and os.path.exists(chunks_path):
            try:
                import faiss
                self.index = faiss.read_index(index_path)
                with open(chunks_path, "rb") as f:
                    self.chunks = pickle.load(f)  # nosec
                self._loaded = True
                return True
            except Exception:  # ruff: ignore[try-except-pass]  # noqa: S110, BLE001  # nosec
                pass

        # Build from provided chunks if no cache
        if chunks:
            self.build_index(chunks)
            return True

        return False

    def search(self, query: str, k: int = 5) -> list[tuple[dict, float]]:
        """Search for the most relevant chunks given a query.

        Returns list of (chunk, distance) tuples sorted by relevance.
        """
        if not self._loaded:
            raise RuntimeError(
                "Index not loaded. Call load_index() or build_index() first."
            )

        self._lazy_load_model()
        query_embedding = self.model.encode([query], show_progress_bar=False)

        distances, indices = self.index.search(
            query_embedding.astype(np.float32), k
        )

        results = []
        for i, idx in enumerate(indices[0]):
            if idx < len(self.chunks) and idx >= 0:
                results.append((self.chunks[idx], float(distances[0][i])))

        return results
