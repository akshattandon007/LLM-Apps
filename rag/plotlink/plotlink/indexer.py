"""Indexer — embed episode summaries and store in ChromaDB.

Uses sentence-transformers (all-MiniLM-L6-v2) for embeddings and
ChromaDB for in-memory/persistent vector storage.
"""

import os

import chromadb
from chromadb.config import Settings
from chromadb.errors import NotFoundError as ChromaNotFoundError
from sentence_transformers import SentenceTransformer

from .models import Episode

# Default chroma storage location
DEFAULT_DB_DIR = os.path.expanduser("~/.plotlink/chromadb")
COLLECTION_NAME = "episodes"

# Embedding model — small, fast, good enough for scene matching
MODEL_NAME = "all-MiniLM-L6-v2"


class MovieMemory:
    """Manages the vector store of episode embeddings."""

    def __init__(self, db_dir: str = DEFAULT_DB_DIR):
        self.db_dir = db_dir
        os.makedirs(db_dir, exist_ok=True)

        self.client = chromadb.PersistentClient(
            path=db_dir,
            settings=Settings(anonymized_telemetry=False),
        )

        # Get or create collection
        try:
            self.collection = self.client.get_collection(COLLECTION_NAME)
        except ChromaNotFoundError:
            self.collection = self.client.create_collection(COLLECTION_NAME)

        # Lazy-load embedding model (expensive first call)
        self._model: SentenceTransformer | None = None

    @property
    def model(self) -> SentenceTransformer:
        if self._model is None:
            self._model = SentenceTransformer(MODEL_NAME)
        return self._model

    def index_episodes(self, episodes: list[Episode]) -> int:
        """Embed and store all episodes for a show. Returns count indexed."""
        if not episodes:
            return 0

        # Remove old entries for this show (if re-indexing)
        show_id = episodes[0].show_id
        existing = self.collection.get(
            where={"show_id": show_id},
            include=[],
        )
        if existing["ids"]:
            self.collection.delete(ids=existing["ids"])

        # Prepare data
        ids = [str(ep.id) for ep in episodes]
        texts = [
            f"{ep.show_name} S{ep.season:02d}E{ep.number:02d} — {ep.name}: {ep.summary}"
            for ep in episodes
        ]
        metadatas = [
            {
                "show_id": ep.show_id,
                "show_name": ep.show_name,
                "season": ep.season,
                "number": ep.number,
                "episode_name": ep.name,
                "air_date": ep.air_date or "",
                "episode_id": ep.id,
            }
            for ep in episodes
        ]

        # Embed in batches of 64 to avoid OOM
        batch_size = 64
        total = 0
        for i in range(0, len(texts), batch_size):
            batch_ids = ids[i : i + batch_size]
            batch_texts = texts[i : i + batch_size]
            batch_meta = metadatas[i : i + batch_size]
            embeddings = self.model.encode(
                batch_texts, show_progress_bar=False
            ).tolist()
            self.collection.add(
                ids=batch_ids,
                embeddings=embeddings,
                metadatas=batch_meta,
                documents=batch_texts,
            )
            total += len(batch_ids)

        return total

    def search(
        self, query: str, n_results: int = 10, show_id: int | None = None
    ) -> list[dict]:
        """Search for episodes matching a scene description.

        Args:
            query: Natural-language scene description.
            n_results: Max results to return.
            show_id: Optional filter to a specific show.

        Returns:
            List of dicts with episode metadata and distance score.

        """
        query_embedding = self.model.encode([query]).tolist()

        where = {"show_id": show_id} if show_id is not None else None

        results = self.collection.query(
            query_embeddings=query_embedding,
            n_results=n_results,
            where=where,
            include=["metadatas", "distances", "documents"],
        )

        output = []
        if results["ids"] and results["ids"][0]:
            for i in range(len(results["ids"][0])):
                output.append(
                    {
                        "id": results["ids"][0][i],
                        "metadata": results["metadatas"][0][i],
                        "distance": results["distances"][0][i],
                        "document": results["documents"][0][i],
                    }
                )
        return output

    def list_shows(self) -> list[dict]:
        """List all indexed shows with episode counts."""
        all_data = self.collection.get(include=["metadatas"])
        shows: dict[int, dict] = {}
        for meta in all_data["metadatas"]:
            sid = meta["show_id"]
            if sid not in shows:
                shows[sid] = {
                    "show_id": sid,
                    "show_name": meta["show_name"],
                    "episode_count": 0,
                }
            shows[sid]["episode_count"] += 1
        return list(shows.values())

    def remove_show(self, show_id: int) -> int:
        """Remove all episodes for a show. Returns count removed."""
        existing = self.collection.get(
            where={"show_id": show_id},
            include=[],
        )
        if existing["ids"]:
            self.collection.delete(ids=existing["ids"])
        return len(existing["ids"])

    def get_show_count(self) -> int:
        """Return total number of indexed shows."""
        return len(self.list_shows())

    def show_info(self) -> dict:
        """Get database info: show count, episode count."""
        count = self.collection.count()
        return {
            "total_episodes": count,
            "total_shows": self.get_show_count(),
        }
