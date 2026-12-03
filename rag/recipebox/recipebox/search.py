"""High-level search orchestration — the public API."""

from __future__ import annotations

from typing import Optional

from .models import RecipeCollection, SearchResult
from .indexer import RecipeIndex


class RecipeSearch:
    """Orchestrates search across a recipe collection."""

    def __init__(self, index: RecipeIndex, recipes: RecipeCollection):
        self.index = index
        self.recipes = recipes

    def search(
        self,
        query: str,
        mode: str = "hybrid",
        top_k: int = 10,
    ) -> list[SearchResult]:
        """Search recipes. Mode: 'semantic', 'keyword', or 'hybrid'."""
        if mode == "semantic":
            return self.index.search(query, self.recipes, top_k)
        elif mode == "keyword":
            return self.index.keyword_search(query, self.recipes)
        else:
            return self.index.hybrid_search(query, self.recipes, top_k)

    def suggest_meal(self, constraints: str) -> str:
        """Use keyword search + random selection for meal suggestion.
        
        When no LLM is available, this falls back to a reasonable pick
        based on ingredient match + meal type.
        """
        results = self.index.keyword_search(constraints, self.recipes)
        if not results:
            return "No recipes match those constraints."

        import random
        pick = random.choice(results[:5])
        r = pick.recipe
        return (
            f"**{r.title}** ({r.cuisine or 'various'} — {r.meal_type or 'any meal'})\n"
            f"{r.total_time_minutes} min total · {r.servings} servings\n"
            f"Ingredients: {', '.join(r.ingredient_lines)}\n"
        )

    def list_cuisines(self) -> list[str]:
        """Return all unique cuisines in the collection."""
        return sorted(set(r.cuisine for r in self.recipes.recipes if r.cuisine))

    def list_tags(self) -> list[str]:
        """Return all unique tags in the collection."""
        all_tags = set()
        for r in self.recipes.recipes:
            all_tags.update(r.tags)
        return sorted(all_tags)

    def stats(self) -> dict:
        """Return collection statistics."""
        recipes = self.recipes.recipes
        if not recipes:
            return {"total": 0}
        return {
            "total": len(recipes),
            "cuisines": len(set(r.cuisine for r in recipes if r.cuisine)),
            "meal_types": len(set(r.meal_type for r in recipes if r.meal_type)),
            "avg_prep_time": round(sum(r.prep_time_minutes for r in recipes) / len(recipes), 1),
            "total_ingredients": sum(len(r.ingredient_lines) for r in recipes),
        }