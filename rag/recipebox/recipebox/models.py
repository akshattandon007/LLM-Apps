"""Data models for recipes and search results."""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Optional


@dataclass
class Recipe:
    """A single recipe with ingredients, instructions, and metadata."""

    title: str
    ingredients: list[str] = field(default_factory=list)
    instructions: str = ""
    cuisine: str = ""
    meal_type: str = ""            # breakfast, lunch, dinner, snack, dessert
    prep_time_minutes: int = 0
    cook_time_minutes: int = 0
    servings: int = 0
    tags: list[str] = field(default_factory=list)
    source: str = ""               # URL, book, or "manual"
    notes: str = ""
    file_path: str = ""            # Original file path if imported
    date_added: str = ""           # ISO date string

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Recipe":
        return cls(**{k: v for k, v in d.items() if k in cls.__annotations__})

    @property
    def total_time_minutes(self) -> int:
        return self.prep_time_minutes + self.cook_time_minutes

    @property
    def ingredient_lines(self) -> list[str]:
        """Return a clean list of ingredient lines for embedding."""
        return [i.strip() for i in self.ingredients if i.strip()]

    def to_search_text(self) -> str:
        """Full text representation used for embedding."""
        parts = [
            self.title,
            "Ingredients: " + ", ".join(self.ingredient_lines),
            self.instructions,
        ]
        if self.cuisine:
            parts.append(f"Cuisine: {self.cuisine}")
        if self.meal_type:
            parts.append(f"Type: {self.meal_type}")
        if self.tags:
            parts.append(f"Tags: {', '.join(self.tags)}")
        if self.notes:
            parts.append(self.notes)
        return "\n".join(parts)


@dataclass
class SearchResult:
    """A single search result with relevance info."""

    recipe: Recipe
    score: float
    matched_on: str = ""  # What triggered the match (ingredient, cuisine, etc.)


@dataclass
class RecipeCollection:
    """In-memory collection of recipes with metadata."""

    recipes: list[Recipe] = field(default_factory=list)
    name: str = "default"

    def add(self, recipe: Recipe) -> None:
        self.recipes.append(recipe)

    def remove(self, title: str) -> bool:
        before = len(self.recipes)
        self.recipes = [r for r in self.recipes if r.title.lower() != title.lower()]
        return len(self.recipes) < before

    def get(self, title: str) -> Optional[Recipe]:
        for r in self.recipes:
            if r.title.lower() == title.lower():
                return r
        return None

    def __len__(self) -> int:
        return len(self.recipes)

    def __iter__(self):
        return iter(self.recipes)


def recipe_from_yaml(path: Path) -> Recipe:
    """Parse a recipe from a YAML file."""
    import yaml
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise ValueError(f"Expected YAML dict in {path}, got {type(data).__name__}")
    data.setdefault("file_path", str(path))
    return Recipe.from_dict(data)


def recipe_from_text(path: Path) -> Recipe:
    """Parse a recipe from a plain-text markdown file.
    
    Expects frontmatter-style format:
    
    # Recipe Title
    
    - ingredient 1
    - ingredient 2
    
    Instructions here...
    """
    text = path.read_text(encoding="utf-8")
    lines = text.strip().split("\n")

    title = ""
    ingredients: list[str] = []
    instructions_lines: list[str] = []
    mode = "header"

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("# ") and not title:
            title = stripped.lstrip("# ").strip()
            mode = "header"
        elif stripped.startswith("- ") or stripped.startswith("* "):
            ingredients.append(stripped.lstrip("- *").strip())
            mode = "ingredients"
        elif stripped == "":
            pass  # skip blanks
        else:
            if mode == "ingredients" or mode == "header":
                mode = "instructions"
            instructions_lines.append(stripped)

    return Recipe(
        title=title or path.stem,
        ingredients=ingredients,
        instructions="\n".join(instructions_lines).strip(),
        file_path=str(path),
        tags=["imported"],
    )