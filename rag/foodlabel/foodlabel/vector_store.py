"""Lightweight local vector store using sentence-transformers + numpy.

Embeds food descriptions and ingredients for semantic retrieval.
"""

from __future__ import annotations

import json
import os
from typing import Any

import numpy as np


class FoodVectorStore:
    """In-memory vector store for food items.

    Uses sentence-transformers for embeddings and numpy for cosine similarity.
    """

    def __init__(self, model_name: str = "all-MiniLM-L6-v2") -> None:
        self.model_name = model_name
        self._model = None  # lazy-loaded
        self.items: list[dict[str, Any]] = []
        self.embeddings: np.ndarray | None = None

    @property
    def model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.model_name)
        return self._model

    def add_items(self, foods: list[dict[str, Any]]) -> None:
        """Add food items to the store and rebuild the embedding index."""
        self.items.extend(foods)
        self._rebuild_index()

    def _make_text(self, food: dict[str, Any]) -> str:
        """Create a searchable text representation of a food item."""
        parts = [food.get("description", "")]
        brand = food.get("brandOwner", "")
        if brand:
            parts.append(brand)
        ingredients = food.get("ingredients", "")
        if ingredients:
            parts.append(ingredients)
        category = food.get("foodCategory", "")
        if category:
            parts.append(category)

        # Add nutrient names for dietary queries
        for n in food.get("foodNutrients", []):
            name = n.get("nutrientName", "")
            if name:
                parts.append(name)

        return " | ".join(parts)

    def _rebuild_index(self) -> None:
        """Recompute embeddings for all stored items."""
        if not self.items:
            self.embeddings = None
            return
        texts = [self._make_text(f) for f in self.items]
        self.embeddings = self.model.encode(texts, show_progress_bar=False)

    def search(self, query: str, top_k: int = 10) -> list[dict[str, Any]]:
        """Search for foods most semantically similar to the query.

        Returns items with a 'score' key added.
        """
        if not self.items or self.embeddings is None:
            return []

        query_vec = self.model.encode([query], show_progress_bar=False)[0]
        scores = np.dot(self.embeddings, query_vec) / (
            np.linalg.norm(self.embeddings, axis=1) * np.linalg.norm(query_vec) + 1e-10
        )
        top_indices = np.argsort(scores)[::-1][:top_k]

        results = []
        for idx in top_indices:
            item = dict(self.items[idx])
            item["_score"] = float(scores[idx])
            results.append(item)
        return results

    def save(self, path: str) -> None:
        """Persist the store to disk."""
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        data = {
            "items": self.items,
            "model_name": self.model_name,
        }
        with open(path, "w") as f:
            json.dump(data, f)

    @classmethod
    def load(cls, path: str) -> "FoodVectorStore":
        """Load a previously saved store."""
        with open(path) as f:
            data = json.load(f)
        store = cls(model_name=data["model_name"])
        store.items = data["items"]
        if store.items:
            store._rebuild_index()
        return store

    @property
    def size(self) -> int:
        return len(self.items)
