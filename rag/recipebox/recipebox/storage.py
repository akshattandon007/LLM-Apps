"""Persistent storage for recipes using JSON files."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from .models import Recipe, RecipeCollection

DEFAULT_DIR = Path.home() / ".recipebox"


def get_data_dir(data_dir: str | None = None) -> Path:
    """Return the data directory, creating it if needed."""
    if data_dir:
        path = Path(data_dir)
    else:
        path = DEFAULT_DIR
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_recipes(recipes: RecipeCollection, data_dir: str | None = None) -> Path:
    """Save all recipes to a JSON file. Returns the file path."""
    path = get_data_dir(data_dir) / "recipes.json"
    data = {
        "name": recipes.name,
        "recipes": [r.to_dict() for r in recipes.recipes],
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return path


def load_recipes(data_dir: str | None = None) -> RecipeCollection:
    """Load recipes from a JSON file. Returns empty collection if file missing."""
    path = get_data_dir(data_dir) / "recipes.json"
    if not path.exists():
        return RecipeCollection()
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    recipes = [Recipe.from_dict(r) for r in data.get("recipes", [])]
    return RecipeCollection(recipes=recipes, name=data.get("name", "default"))


def import_recipes_from_directory(
    directory: str,
    collection: RecipeCollection,
    recursive: bool = True,
) -> int:
    """Import recipe files (.md, .txt, .yaml, .yml) from a directory.
    
    Returns the number of recipes imported.
    """
    from .models import recipe_from_text, recipe_from_yaml

    path = Path(directory)
    if not path.is_dir():
        raise NotADirectoryError(f"{directory} is not a directory or doesn't exist")

    glob_pattern = "**/*" if recursive else "*"
    count = 0

    for f in sorted(path.glob(glob_pattern)):
        if not f.is_file():
            continue
        try:
            if f.suffix.lower() in (".yaml", ".yml"):
                recipe = recipe_from_yaml(f)
            elif f.suffix.lower() in (".md", ".txt", ".markdown"):
                recipe = recipe_from_text(f)
            else:
                continue
            recipe.date_added = date.today().isoformat()
            collection.add(recipe)
            count += 1
        except Exception:  # ruff: ignore[try-except-continue]  # noqa: S112, BLE001  # nosec
            # Skip files that can't be parsed
            continue

    return count