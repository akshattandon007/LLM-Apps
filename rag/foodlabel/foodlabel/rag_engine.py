"""RAG engine: retrieves food context and generates answers via LLM."""

from __future__ import annotations

import json
import os
from typing import Any

from .fdc_client import FDCClient, format_food_summary
from .vector_store import FoodVectorStore


DEFAULT_LLM_MODEL = "openai/gpt-4o-mini"
# A curated set of common foods to pre-load
COMMON_FOODS = [
    "apple", "banana", "orange", "strawberry", "blueberry", "grape",
    "watermelon", "mango", "pineapple", "avocado", "tomato", "carrot",
    "broccoli", "spinach", "kale", "lettuce", "potato", "sweet potato",
    "onion", "garlic", "bell pepper", "cucumber", "milk", "cheddar cheese",
    "mozzarella", "yogurt", "butter", "egg", "chicken breast", "beef",
    "pork", "salmon", "tuna", "shrimp", "rice", "pasta", "bread",
    "oatmeal", "almond", "peanut butter", "olive oil", "sugar",
    "salt", "black pepper", "honey", "coffee", "green tea",
    "dark chocolate", "soy sauce", "vinegar",
]


class FoodRAGEngine:
    """RAG pipeline for food/nutrition questions.

    Retrieves relevant food data from USDA API + local vector store,
    then generates answers via an LLM.
    """

    def __init__(
        self,
        api_key: str | None = None,
        llm_model: str | None = None,
        llm_base_url: str | None = None,
    ) -> None:
        self.fdc = FDCClient(api_key)
        self.store = FoodVectorStore()
        self.llm_model = llm_model or os.environ.get(
            "LLM_MODEL", DEFAULT_LLM_MODEL
        )
        self.llm_base_url = llm_base_url or os.environ.get(
            "LLM_BASE_URL", "https://openrouter.ai/api/v1"
        )
        self._llm_api_key = os.environ.get("LLM_API_KEY", "")
        self._initialized = False

    def initialize(self, force: bool = False) -> None:
        """Pre-load the vector store with common foods from USDA."""
        if self._initialized and not force:
            return

        print("🍎 Loading food database from USDA FoodData Central...")
        count = 0
        for food_name in COMMON_FOODS:
            try:
                result = self.fdc.search_foods(food_name, page_size=10)
                foods = result.get("foods", [])
                if foods:
                    self.store.add_items(foods)
                    count += len(foods)
            except Exception as e:
                print(f"  ⚠ Error loading '{food_name}': {e}")
                continue

        self._initialized = True
        print(f"✅ Loaded {count} food items into vector store ({self.store.size} total)")

    def _build_context(self, query: str, top_k: int = 8) -> str:
        """Build a context string from retrieved food data."""
        # 1. Search local vector store
        vector_results = self.store.search(query, top_k=top_k)

        # 2. Also search USDA API directly for fresher/broader results
        try:
            api_results = self.fdc.search_foods(query, page_size=5)
            api_foods = api_results.get("foods", [])
        except Exception:
            api_foods = []

        # Merge: prefer vector results, add API-only results
        seen_ids: set[int] = set()
        context_parts: list[str] = []

        for item in vector_results:
            fid = item.get("fdcId")
            if fid:
                seen_ids.add(fid)
            context_parts.append(format_food_summary(item))

        for item in api_foods:
            fid = item.get("fdcId")
            if fid and fid not in seen_ids:
                seen_ids.add(fid)
                context_parts.append(format_food_summary(item))

        if not context_parts:
            return "No relevant food data found for this query."

        return "\n\n---\n\n".join(context_parts)

    def _call_llm(self, system_prompt: str, user_prompt: str) -> str:
        """Call an OpenAI-compatible LLM API."""
        import httpx

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._llm_api_key}",
        }
        payload = {
            "model": self.llm_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.3,
            "max_tokens": 1024,
        }

        url = f"{self.llm_base_url.rstrip('/')}/chat/completions"
        resp = httpx.post(url, headers=headers, json=payload, timeout=30.0)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]

    def ask(self, question: str) -> dict[str, Any]:
        """Ask a food/nutrition question and get an answer with citations.

        Returns:
            {"answer": str, "sources": list[dict], "context_size": int}
        """
        if not self._initialized:
            self.initialize()

        context = self._build_context(question)

        system_prompt = (
            "You are a food and nutrition expert assistant. "
            "Answer the user's question using ONLY the food data provided below. "
            "Cite specific food items, nutrients, and ingredients from the context. "
            "If the context doesn't contain enough information, say so. "
            "Be concise but informative. Include relevant nutrient values when applicable. "
            "Format your answer with **bold** for key terms and bullet points for lists."
        )

        user_prompt = (
            f"## Food Data Context\n\n{context}\n\n"
            f"## Question\n\n{question}"
        )

        answer = self._call_llm(system_prompt, user_prompt)

        # Extract source food names from context
        sources = []
        for item in self.store.search(question, top_k=5):
            sources.append({
                "name": item.get("description", "Unknown"),
                "fdcId": item.get("fdcId"),
                "score": item.get("_score", 0),
            })

        return {
            "answer": answer,
            "sources": sources,
            "context_size": len(context),
        }

    def close(self) -> None:
        self.fdc.close()
