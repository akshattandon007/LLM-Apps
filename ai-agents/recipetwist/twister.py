"""recipetwist — Core logic: fetch classic recipes, remix via LLM.

Architecture:
  MealDBAPI   → fetch original recipe by name or random
  LLMClient   → remix recipe into target cuisine
  Twister     → orchestrator that ties it together
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass, field

import requests
from openai import OpenAI

# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------


@dataclass
class Ingredient:
    name: str
    measure: str

    def __str__(self) -> str:
        return f"{self.measure} {self.name}".strip()


@dataclass
class Recipe:
    name: str
    area: str  # e.g. "Mexican", "Italian"
    category: str  # e.g. "Dessert", "Main"
    instructions: str
    ingredients: list[Ingredient] = field(default_factory=list)
    thumbnail: str = ""
    source_meal_id: str = ""

    def summary(self) -> str:
        ings = ", ".join(str(i) for i in self.ingredients[:6])
        suffix = "..." if len(self.ingredients) > 6 else ""
        return f"{self.name} ({self.area} — {self.category}): {ings}{suffix}"


@dataclass
class RemixedRecipe:
    original_name: str
    original_area: str
    target_cuisine: str
    new_name: str
    new_instructions: str
    new_ingredients: list[Ingredient]
    changes_summary: str
    difficulty: str = "medium"

    def to_dict(self) -> dict:
        return {
            "original_name": self.original_name,
            "original_area": self.original_area,
            "target_cuisine": self.target_cuisine,
            "new_name": self.new_name,
            "new_instructions": self.new_instructions,
            "new_ingredients": [asdict(i) for i in self.new_ingredients],
            "changes_summary": self.changes_summary,
            "difficulty": self.difficulty,
        }


# ---------------------------------------------------------------------------
# MealDB API (free, no auth)
# ---------------------------------------------------------------------------

MEALDB_BASE = "https://www.themealdb.com/api/json/v1/1"


class MealDBAPI:
    """Thin wrapper around TheMealDB free API."""

    @staticmethod
    def search_by_name(name: str) -> Recipe | None:
        """Search for a meal by name. Returns the first match."""
        resp = requests.get(f"{MEALDB_BASE}/search.php", params={"s": name}, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        meals = data.get("meals")
        if not meals:
            return None
        return MealDBAPI._parse_meal(meals[0])

    @staticmethod
    def get_random() -> Recipe | None:
        """Fetch a random meal."""
        resp = requests.get(f"{MEALDB_BASE}/random.php", timeout=10)
        resp.raise_for_status()
        data = resp.json()
        meals = data.get("meals")
        if not meals:
            return None
        return MealDBAPI._parse_meal(meals[0])

    @staticmethod
    def list_cuisines() -> list[str]:
        """List all available cuisine areas."""
        resp = requests.get(f"{MEALDB_BASE}/list.php", params={"a": "list"}, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        return [item["strArea"] for item in data.get("meals", [])]

    @staticmethod
    def _parse_meal(meal: dict) -> Recipe:
        ingredients: list[Ingredient] = []
        for i in range(1, 21):
            name = (meal.get(f"strIngredient{i}") or "").strip()
            measure = (meal.get(f"strMeasure{i}") or "").strip()
            if name:
                ingredients.append(Ingredient(name=name, measure=measure))
        return Recipe(
            name=meal.get("strMeal", "Unknown"),
            area=meal.get("strArea", "Unknown"),
            category=meal.get("strCategory", ""),
            instructions=meal.get("strInstructions", ""),
            ingredients=ingredients,
            thumbnail=meal.get("strMealThumb", ""),
            source_meal_id=meal.get("idMeal", ""),
        )


# ---------------------------------------------------------------------------
# LLM Client
# ---------------------------------------------------------------------------

DEFAULT_MODEL = "gpt-4o-mini"
CUISINE_LIST = [
    "Italian",
    "Mexican",
    "Japanese",
    "Indian",
    "Chinese",
    "French",
    "Thai",
    "Greek",
    "Spanish",
    "American",
    "Moroccan",
    "Turkish",
    "Vietnamese",
    "Korean",
    "Brazilian",
    "Ethiopian",
    "Caribbean",
    "Lebanese",
    "German",
    "British",
]


class LLMClient:
    """Remix a recipe using an LLM (OpenAI-compatible API)."""

    def __init__(self, api_key: str | None = None, model: str = DEFAULT_MODEL):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY", "")
        self.model = os.getenv("LLM_MODEL", model)
        base_url = os.getenv("OPENAI_BASE_URL", None)
        self.client = (
            OpenAI(api_key=self.api_key, base_url=base_url) if self.api_key else None
        )

    @property
    def available(self) -> bool:
        return self.client is not None

    def remix(self, original: Recipe, target_cuisine: str) -> RemixedRecipe:
        """Send the original recipe to the LLM and ask for a remix into the
        target cuisine. Returns a structured RemixedRecipe.
        """
        if not self.available:
            return self._fallback_remix(original, target_cuisine)

        ingredients_text = "\n".join(f"- {i}" for i in original.ingredients)

        prompt = f"""You are a creative chef-AI. Given a classic recipe and a target cuisine,  # noqa: E501
remix the recipe so it tastes and feels like it belongs to the target cuisine.

ORIGINAL RECIPE:
- Name: {original.name}
- Origin: {original.area}
- Category: {original.category}
- Ingredients:
{ingredients_text}
- Instructions: {original.instructions[:1500]}

TARGET CUISINE: {target_cuisine}

Return your response as valid JSON ONLY (no markdown fences, no other text) with these fields:  # noqa: E501
{{
  "new_name": "A creative new name for the dish that reflects the fusion",
  "new_ingredients": [{{"name": "ingredient name", "measure": "quantity"}}],
  "new_instructions": "Full cooking instructions in the style of the target cuisine",
  "changes_summary": "2-3 sentences explaining what changed and why",
  "difficulty": "easy|medium|hard"
}}

The new_ingredients array must be proper JSON with name and measure strings for each ingredient.  # noqa: E501
The new_instructions should be detailed, numbered steps where appropriate.
"""

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.8,
            max_tokens=2000,
        )

        raw = response.choices[0].message.content or ""
        cleaned = self._extract_json(raw)

        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            data = {
                "new_name": f"{target_cuisine} {original.name}",
                "new_ingredients": [],
                "new_instructions": cleaned[:500],
                "changes_summary": "AI remix",
                "difficulty": "medium",
            }

        new_ings = [
            Ingredient(name=i.get("name", ""), measure=i.get("measure", ""))
            for i in data.get("new_ingredients", [])
            if i.get("name")
        ]

        return RemixedRecipe(
            original_name=original.name,
            original_area=original.area,
            target_cuisine=target_cuisine,
            new_name=data.get("new_name", f"{target_cuisine} {original.name}"),
            new_instructions=data.get("new_instructions", original.instructions),
            new_ingredients=new_ings or original.ingredients,
            changes_summary=data.get(
                "changes_summary", f"A {target_cuisine}-style twist on {original.name}."
            ),
            difficulty=data.get("difficulty", "medium"),
        )

    @staticmethod
    def _extract_json(text: str) -> str:
        """Extract JSON from text that may contain markdown fences or preamble."""
        # Remove markdown code fences
        text = re.sub(r"```(?:json)?\s*", "", text)
        # Find first { and last }
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            return text[start : end + 1]
        return text

    @staticmethod
    def _fallback_remix(original: Recipe, target_cuisine: str) -> RemixedRecipe:
        """Fallback when no LLM is configured — does a simple ingredient swap."""
        cuisine_flavors = {
            "Japanese": [
                "soy sauce",
                "mirin",
                "ginger",
                "sesame oil",
                "rice vinegar",
                "tofu",
            ],
            "Mexican": [
                "chili",
                "cumin",
                "coriander",
                "lime",
                "avocado",
                "beans",
                "corn",
            ],
            "Indian": [
                "garam masala",
                "turmeric",
                "cumin",
                "coriander",
                "cardamom",
                "ghee",
                "lentils",
            ],
            "Italian": [
                "olive oil",
                "garlic",
                "basil",
                "tomato",
                "parmesan",
                "oregano",
            ],
            "Thai": [
                "coconut milk",
                "fish sauce",
                "lemongrass",
                "galangal",
                "chili",
                "basil",
            ],
            "French": ["butter", "cream", "shallots", "thyme", "white wine", "dijon"],
            "Chinese": [
                "soy sauce",
                "oyster sauce",
                "ginger",
                "garlic",
                "five spice",
                "sesame oil",
            ],
            "Greek": ["olive oil", "lemon", "oregano", "feta", "yogurt", "garlic"],
            "Korean": [
                "gochujang",
                "soy sauce",
                "sesame oil",
                "garlic",
                "kimchi",
                "rice",
            ],
            "American": ["bacon", "cheddar", "bbq sauce", "potato", "corn", "cream"],
        }
        flavors = cuisine_flavors.get(target_cuisine, ["salt", "pepper", "herbs"])

        new_ings = []
        for ing in original.ingredients[:8]:
            new_ings.append(ing)  # noqa: PERF402
        for f in flavors[:3]:
            new_ings.append(Ingredient(name=f, measure="to taste"))

        return RemixedRecipe(
            original_name=original.name,
            original_area=original.area,
            target_cuisine=target_cuisine,
            new_name=f"{target_cuisine} {original.name}",
            new_instructions=f"Prepare {original.name} with a {target_cuisine} twist.\n"
            f"1. Gather all ingredients.\n"
            f"2. Follow the original preparation method but substitute flavors "
            f"with {target_cuisine} ingredients ({', '.join(flavors[:4])}).\n"
            f"3. Adjust seasoning to taste and serve.",
            new_ingredients=new_ings,
            changes_summary=f"A simple {target_cuisine}-style adaptation of {original.name}. "
            f"Key flavors: {', '.join(flavors[:4])}.",
            difficulty="easy",
        )


# ---------------------------------------------------------------------------
# Twister — public orchestrator
# ---------------------------------------------------------------------------


class Twister:
    """High-level orchestrator that ties MealDB + LLM together."""

    def __init__(self, llm_client: LLMClient | None = None):
        self.mealdb = MealDBAPI()
        self.llm = llm_client or LLMClient()

    def remix_by_name(
        self, dish_name: str, target_cuisine: str
    ) -> RemixedRecipe | None:
        """Search for a dish by name, then remix it into the target cuisine."""
        recipe = self.mealdb.search_by_name(dish_name)
        if not recipe:
            return None
        return self.llm.remix(recipe, target_cuisine)

    def remix_random(self, target_cuisine: str) -> RemixedRecipe | None:
        """Fetch a random dish and remix it."""
        recipe = self.mealdb.get_random()
        if not recipe:
            return None
        return self.llm.remix(recipe, target_cuisine)

    def get_cuisines(self) -> list[str]:
        """Return available target cuisines."""
        return CUISINE_LIST

    def search_dishes(self, query: str) -> list[Recipe]:
        """Search for dishes by name, return all matches."""
        resp = requests.get(
            f"{MEALDB_BASE}/search.php",
            params={"s": query},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        meals = data.get("meals") or []
        return [MealDBAPI._parse_meal(m) for m in meals[:10]]
