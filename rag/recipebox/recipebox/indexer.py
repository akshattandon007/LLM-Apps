"""Embedding and vector index management for recipe search."""

from __future__ import annotations

from .models import RecipeCollection, SearchResult

# ---------------------------------------------------------------------------
# Embedding provider abstraction
# ---------------------------------------------------------------------------


class EmbeddingProvider:
    """Abstract base for embedding providers. Subclasses must implement embed()."""

    def embed(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError

    @property
    def dimension(self) -> int:
        raise NotImplementedError

    @property
    def name(self) -> str:
        return self.__class__.__name__


class SentenceTransformerProvider(EmbeddingProvider):
    """Embedding via sentence-transformers (local, CPU-friendly)."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        self._model = None
        self._dim = 384  # all-MiniLM-L6-v2

    def _lazy_load(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.model_name)

    def embed(self, texts: list[str]) -> list[list[float]]:
        self._lazy_load()
        return self._model.encode(texts, show_progress_bar=False).tolist()

    @property
    def dimension(self) -> int:
        return self._dim

    @property
    def name(self) -> str:
        return f"sentence-transformers/{self.model_name}"


class RandomEmbeddingProvider(EmbeddingProvider):
    """Random embeddings for demo/testing — no ML deps needed."""

    def __init__(self, dim: int = 64):
        import random

        self._rng = random.Random(42)  # nosec
        self._dim = dim

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [[self._rng.random() for _ in range(self._dim)] for _ in texts]

    @property
    def dimension(self) -> int:
        return self._dim

    @property
    def name(self) -> str:
        return "random/demo"


# ---------------------------------------------------------------------------
# Recipe index
# ---------------------------------------------------------------------------


class RecipeIndex:
    """Manages the vector index over a RecipeCollection."""

    def __init__(
        self,
        provider: EmbeddingProvider | None = None,
        persist_dir: str | None = None,
    ):
        self.provider = provider or SentenceTransformerProvider()
        self._collection_db = None
        self._persist_dir = persist_dir
        self._recipe_ids: list[str] = []  # order matches chroma ids
        self._collection_name = "recipes"
        self._initialized = False

    def _get_db(self):
        if self._collection_db is None:
            import chromadb
            from chromadb.config import Settings

            settings = Settings(anonymized_telemetry=False)
            if self._persist_dir:
                settings.persist_directory = self._persist_dir
            client = chromadb.Client(settings)
            try:
                self._collection_db = client.get_or_create_collection(
                    name=self._collection_name,
                )
            except Exception:  # ruff: ignore[catch-exception-or-base-exception]  # noqa: BLE001
                self._collection_db = client.create_collection(
                    name=self._collection_name,
                    metadata={"hnsw:space": "cosine"},
                )
        return self._collection_db

    def index_recipes(self, recipes: RecipeCollection) -> int:
        """Index all recipes in the collection. Returns count indexed."""
        db = self._get_db()
        texts = [r.to_search_text() for r in recipes.recipes]
        ids = [f"recipe_{i}" for i in range(len(recipes.recipes))]

        if not texts:
            return 0

        embeddings = self.provider.embed(texts)
        metadatas = [
            {
                "title": r.title,
                "cuisine": r.cuisine,
                "meal_type": r.meal_type,
                "servings": r.servings,
                "tags": ",".join(r.tags),
            }
            for r in recipes.recipes
        ]

        db.delete(where={"title": {"$eq": ""}})  # clear old (empty where workaround)
        db.add(ids=ids, embeddings=embeddings, metadatas=metadatas, documents=texts)
        self._recipe_ids = ids
        self._initialized = True
        return len(recipes.recipes)

    def search(
        self,
        query: str,
        recipes: RecipeCollection,
        top_k: int = 10,
    ) -> list[SearchResult]:
        """Search recipes by semantic similarity to the query."""
        db = self._get_db()
        query_embedding = self.provider.embed([query])[0]

        results = db.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, len(recipes.recipes) or 1),
        )

        hits: list[SearchResult] = []
        if not results or "ids" not in results or not results["ids"]:
            return hits

        ids_list = results["ids"][0]
        distances = results["distances"][0]
        metadatas_list = results["metadatas"][0]

        for idx, (rid, dist, meta) in enumerate(
            zip(ids_list, distances, metadatas_list)
        ):
            title = meta.get("title", "") if meta else ""
            recipe = recipes.get(title) if title else None
            if recipe:
                score = 1.0 - float(dist)  # cosine: 1 = most similar
                hits.append(SearchResult(recipe=recipe, score=score))

        return sorted(hits, key=lambda r: r.score, reverse=True)

    def keyword_search(
        self,
        query: str,
        recipes: RecipeCollection,
    ) -> list[SearchResult]:
        """Simple keyword/ingredient filter search — no embeddings needed."""
        query_lower = query.lower()
        terms = query_lower.split()
        results: list[SearchResult] = []

        for recipe in recipes.recipes:
            score = 0.0
            matched_on = []

            # Check title
            if query_lower in recipe.title.lower():
                score += 3.0
                matched_on.append("title")

            # Check ingredients
            for ing in recipe.ingredient_lines:
                if any(term in ing.lower() for term in terms):
                    score += 2.0
                    matched_on.append("ingredient")
                    break

            # Check cuisine
            if recipe.cuisine and query_lower in recipe.cuisine.lower():
                score += 2.0
                matched_on.append("cuisine")

            # Check meal_type
            if query_lower in recipe.meal_type.lower():
                score += 1.5
                matched_on.append("meal_type")

            # Check tags
            for tag in recipe.tags:
                if query_lower in tag.lower():
                    score += 1.0
                    matched_on.append("tag")

            if score > 0:
                results.append(
                    SearchResult(
                        recipe=recipe,
                        score=score,
                        matched_on=", ".join(set(matched_on)),
                    )
                )

        return sorted(results, key=lambda r: r.score, reverse=True)

    def hybrid_search(
        self,
        query: str,
        recipes: RecipeCollection,
        top_k: int = 10,
        semantic_weight: float = 0.6,
    ) -> list[SearchResult]:
        """Combine semantic and keyword search with weighted scores."""
        semantic = self.search(query, recipes, top_k)
        keyword = self.keyword_search(query, recipes)

        # Normalize and combine
        score_map: dict[str, float] = {}
        detail_map: dict[str, str] = {}

        max_sem = max((s.score for s in semantic), default=1.0)
        max_kw = max((s.score for s in keyword), default=1.0)

        for r in semantic:
            score_map[r.recipe.title] = semantic_weight * (r.score / max_sem)
            detail_map[r.recipe.title] = "semantic"

        for r in keyword:
            kw_score = (1 - semantic_weight) * (r.score / max_kw)
            score_map[r.recipe.title] = score_map.get(r.recipe.title, 0.0) + kw_score
            detail_map[r.recipe.title] = "hybrid"

        combined = sorted(score_map.items(), key=lambda x: x[1], reverse=True)
        result: list[SearchResult] = []
        seen = set()
        for title, score in combined:
            if title in seen:
                continue
            seen.add(title)
            recipe = recipes.get(title)
            if recipe:
                result.append(
                    SearchResult(
                        recipe=recipe,
                        score=score,
                        matched_on=detail_map[title],
                    )
                )
        return result[:top_k]
