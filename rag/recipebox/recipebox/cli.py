"""RecipeBox CLI — import, search, and explore your personal recipe collection."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .indexer import RandomEmbeddingProvider, RecipeIndex, SentenceTransformerProvider
from .models import Recipe, RecipeCollection
from .search import RecipeSearch
from .storage import import_recipes_from_directory, load_recipes, save_recipes


def _get_search(recipes: RecipeCollection, demo: bool = False):
    """Build a RecipeSearch with the appropriate index backend."""
    if demo:
        provider = RandomEmbeddingProvider()
    else:
        try:
            provider = SentenceTransformerProvider()
        except ImportError:
            print(
                "⚠  sentence-transformers not available, using demo mode (random embeddings)"
            )
            provider = RandomEmbeddingProvider()
    index = RecipeIndex(provider=provider)
    index.index_recipes(recipes)
    return RecipeSearch(index, recipes)


def cmd_add(args):
    """Add a new recipe interactively or from a file."""
    recipes = load_recipes(args.data_dir)

    if args.file:
        from .models import recipe_from_text, recipe_from_yaml

        path = Path(args.file)
        if not path.exists():
            print(f"❌ File not found: {args.file}")
            sys.exit(1)
        if path.suffix.lower() in (".yaml", ".yml"):
            recipe = recipe_from_yaml(path)
        else:
            recipe = recipe_from_text(path)
        recipes.add(recipe)
        print(f"✅ Imported: {recipe.title}")
    else:
        print("📝 Enter your recipe (blank title to finish):")
        title = input("  Title: ").strip()
        if not title:
            print("❌ No title — cancelled.")
            return
        ingredients = []
        print("  Ingredients (one per line, blank to finish):")
        while True:
            ing = input("    ").strip()
            if not ing:
                break
            ingredients.append(ing)
        print("  Instructions (one line, or leave blank):")
        instructions = input("    ").strip()
        cuisine = input("  Cuisine (e.g. Italian, Thai): ").strip()
        meal_type = input(
            "  Meal type (breakfast/lunch/dinner/snack/dessert): "
        ).strip()
        recipe = Recipe(
            title=title,
            ingredients=ingredients,
            instructions=instructions,
            cuisine=cuisine,
            meal_type=meal_type,
        )
        recipes.add(recipe)

    save_recipes(recipes, args.data_dir)
    index = RecipeIndex()
    index.index_recipes(recipes)
    print(f"📚 Collection now has {len(recipes)} recipes.")


def cmd_import(args):
    """Import recipes from a directory of files."""
    recipes = load_recipes(args.data_dir)
    try:
        count = import_recipes_from_directory(args.directory, recipes)
    except NotADirectoryError as e:
        print(f"❌ {e}")
        sys.exit(1)
    if count == 0:
        print("📭 No new recipes found. Supported: .md, .txt, .yaml, .yml")
        return
    save_recipes(recipes, args.data_dir)
    print(f"✅ Imported {count} recipe(s). Collection now has {len(recipes)} recipes.")


def cmd_list(args):
    """List all recipes in the collection."""
    recipes = load_recipes(args.data_dir)
    if not recipes.recipes:
        print("📭 Your recipe collection is empty. Add some with `recipebox add`.")
        return

    for r in sorted(recipes.recipes, key=lambda x: x.title.lower()):
        parts = [f"  {r.title}"]
        if r.cuisine:
            parts.append(f"  ({r.cuisine}")
        if r.meal_type:
            parts[-1] += f" · {r.meal_type}"
        if r.total_time_minutes:
            parts[-1] += f" · {r.total_time_minutes} min"
        parts[-1] += ")" if len(parts) > 1 else ""
        print("\n".join(parts))
    print(f"\n📚 Total: {len(recipes.recipes)} recipe(s)")


def cmd_search(args):
    """Search recipes by query."""
    recipes = load_recipes(args.data_dir)
    if not recipes.recipes:
        print("📭 Your recipe collection is empty. Nothing to search.")
        return

    searcher = _get_search(recipes)
    results = searcher.search(args.query, mode=args.mode, top_k=args.top_k)

    if not results:
        print(f"🔍 No results for: {args.query}")
        return

    print(f"🔍 Results for '{args.query}' ({args.mode}):\n")
    for i, r in enumerate(results, 1):
        recipe = r.recipe
        print(f"  {i}. {recipe.title}")
        if recipe.cuisine:
            print(f"     Cuisine: {recipe.cuisine}")
        if recipe.meal_type:
            print(f"     Type: {recipe.meal_type}")
        print(f"     ⏱ {recipe.total_time_minutes} min | 🍽 {recipe.servings} servings")
        print(f"     Score: {r.score:.3f}")
        if recipe.ingredient_lines:
            print(f"     Ingredients: {', '.join(recipe.ingredient_lines[:5])}")
            if len(recipe.ingredient_lines) > 5:
                print(f"       ... and {len(recipe.ingredient_lines) - 5} more")
        print()


def cmd_interactive(args):
    """Interactive Q&A mode."""
    recipes = load_recipes(args.data_dir)
    if not recipes.recipes:
        print(
            "📭 Your recipe collection is empty. Add recipes first with `recipebox add`."
        )
        return

    searcher = _get_search(recipes)
    print("🍳 RecipeBox — Interactive Q&A")
    print(f"   {len(recipes)} recipes loaded. Ask anything (or 'quit' to exit).\n")

    while True:
        try:
            query = input("🔍 ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not query or query.lower() in ("quit", "exit", "q"):
            break

        if query.lower().startswith("suggest"):
            constraints = query[7:].strip()
            result = searcher.suggest_meal(constraints)
            print(f"\n{result}\n")
        elif query.lower().startswith("stats"):
            stats = searcher.stats()
            print(
                f"  📊 {stats['total']} recipes · {stats['cuisines']} cuisines · {stats['meal_types']} meal types"
            )
            print(
                f"  ⏱ Avg prep time: {stats['avg_prep_time']} min · {stats['total_ingredients']} total ingredients\n"
            )
        elif query.lower().startswith("cuisines"):
            cuisines = searcher.list_cuisines()
            print(
                f"  🌍 {', '.join(cuisines)}\n"
                if cuisines
                else "  No cuisines tagged.\n"
            )
        elif query.lower().startswith("tags"):
            tags = searcher.list_tags()
            print(f"  🏷️ {', '.join(tags)}\n" if tags else "  No tags.\n")
        else:
            results = searcher.search(query, top_k=5)
            if not results:
                print("  🤷 No matching recipes found. Try different words?\n")
            else:
                for i, r in enumerate(results, 1):
                    print(f"  {i}. {r.recipe.title} (score: {r.score:.2f})")
                print()


def cmd_stats(args):
    """Show collection statistics."""
    recipes = load_recipes(args.data_dir)
    if not recipes.recipes:
        print("📭 Your recipe collection is empty.")
        return

    searcher = _get_search(recipes, demo=True)
    stats = searcher.stats()
    print("📊 RecipeBox — Collection Stats")
    print(f"  Total recipes:      {stats['total']}")
    print(f"  Cuisines:           {stats['cuisines']}")
    print(f"  Meal types:         {stats['meal_types']}")
    print(f"  Avg prep time:      {stats['avg_prep_time']} min")
    print(f"  Total ingredients:  {stats['total_ingredients']}")
    print(f"  Cuisines:           {', '.join(searcher.list_cuisines())}")
    print(f"  Tags:               {', '.join(searcher.list_tags())}")


def cmd_demo(args):
    """Run a demo with sample recipes — no data file needed."""
    print("🍳 RecipeBox Demo Mode — loading sample recipes...\n")

    samples = [
        Recipe(
            title="Classic Margherita Pizza",
            ingredients=[
                "Pizza dough",
                "San Marzano tomatoes",
                "Fresh mozzarella",
                "Fresh basil",
                "Extra virgin olive oil",
                "Salt",
            ],
            instructions="Stretch dough, spread crushed tomatoes, add mozzarella slices, bake at 450°F for 12 min, top with basil.",
            cuisine="Italian",
            meal_type="dinner",
            prep_time_minutes=20,
            cook_time_minutes=12,
            servings=2,
            tags=["pizza", "italian", "classic"],
        ),
        Recipe(
            title="Thai Green Curry",
            ingredients=[
                "Coconut milk",
                "Green curry paste",
                "Chicken thighs",
                "Bamboo shoots",
                "Thai basil",
                "Fish sauce",
                "Jasmine rice",
            ],
            instructions="Sauté curry paste, add coconut milk and chicken, simmer 25 min, add bamboo shoots, serve over rice.",
            cuisine="Thai",
            meal_type="dinner",
            prep_time_minutes=15,
            cook_time_minutes=30,
            servings=4,
            tags=["curry", "thai", "spicy"],
        ),
        Recipe(
            title="Overnight Oats",
            ingredients=[
                "Rolled oats",
                "Greek yogurt",
                "Almond milk",
                "Chia seeds",
                "Maple syrup",
                "Blueberries",
            ],
            instructions="Mix all ingredients, refrigerate overnight, top with blueberries before serving.",
            cuisine="American",
            meal_type="breakfast",
            prep_time_minutes=5,
            cook_time_minutes=0,
            servings=1,
            tags=["breakfast", "healthy", "no-cook"],
        ),
        Recipe(
            title="Chicken Tikka Masala",
            ingredients=[
                "Chicken breast",
                "Yogurt",
                "Garam masala",
                "Turmeric",
                "Cumin",
                "Tomato puree",
                "Cream",
                "Onion",
                "Ginger",
                "Garlic",
            ],
            instructions="Marinate chicken in yogurt+spices, grill, simmer in tomato-cream sauce with onions for 20 min.",
            cuisine="Indian",
            meal_type="dinner",
            prep_time_minutes=30,
            cook_time_minutes=25,
            servings=4,
            tags=["curry", "indian", "popular"],
        ),
        Recipe(
            title="Avocado Toast",
            ingredients=[
                "Sourdough bread",
                "Avocado",
                "Cherry tomatoes",
                "Lemon juice",
                "Salt",
                "Pepper",
                "Red pepper flakes",
            ],
            instructions="Toast bread, mash avocado, spread on toast, top with halved tomatoes, lemon, salt, and pepper.",
            cuisine="American",
            meal_type="breakfast",
            prep_time_minutes=5,
            cook_time_minutes=3,
            servings=1,
            tags=["breakfast", "quick", "healthy"],
        ),
        Recipe(
            title="Miso Ramen",
            ingredients=[
                "Ramen noodles",
                "Miso paste",
                "Chicken broth",
                "Soft-boiled egg",
                "Chashu pork",
                "Green onions",
                "Nori",
                "Corn",
            ],
            instructions="Boil broth with miso paste, cook noodles, assemble with toppings in bowl.",
            cuisine="Japanese",
            meal_type="dinner",
            prep_time_minutes=20,
            cook_time_minutes=15,
            servings=2,
            tags=["ramen", "japanese", "comfort"],
        ),
        Recipe(
            title="Banana Pancakes",
            ingredients=[
                "Banana",
                "Eggs",
                "Oats",
                "Baking powder",
                "Cinnamon",
                "Honey",
            ],
            instructions="Mash banana, mix with other ingredients, cook on griddle 3 min per side, drizzle honey.",
            cuisine="American",
            meal_type="breakfast",
            prep_time_minutes=5,
            cook_time_minutes=10,
            servings=2,
            tags=["pancakes", "breakfast", "healthy"],
        ),
        Recipe(
            title="Strawberry Spinach Smoothie",
            ingredients=[
                "Spinach",
                "Strawberries",
                "Banana",
                "Almond milk",
                "Flax seeds",
            ],
            instructions="Blend all ingredients until smooth, serve immediately.",
            cuisine="American",
            meal_type="breakfast",
            prep_time_minutes=5,
            cook_time_minutes=0,
            servings=1,
            tags=["smoothie", "healthy", "quick"],
        ),
    ]

    for s in samples:
        s.date_added = "2026-12-03"

    collection = RecipeCollection(recipes=samples, name="demo")
    searcher = _get_search(collection, demo=False)

    print(f"📚 Loaded {len(collection)} sample recipes.\n")

    queries = [
        "chicken for dinner",
        "breakfast with berries",
        "quick healthy meal under 10 minutes",
        "Italian cuisine",
        "something with coconut milk",
    ]

    for q in queries:
        print(f"🔍 {q}")
        results = searcher.search(q, top_k=3)
        for r in results:
            print(f"   {r.recipe.title} (score: {r.score:.2f})")
        print()

    print("📊 Stats:")
    stats = searcher.stats()
    print(f"   {stats['total']} recipes · {stats['cuisines']} cuisines\n")
    print("✅ Demo complete!")


def build_parser():
    parser = argparse.ArgumentParser(
        prog="recipebox",
        description="🍳 RecipeBox — RAG over your personal recipe collection",
    )
    parser.add_argument(
        "--data-dir", help="Custom data directory (default: ~/.recipebox)"
    )
    parser.add_argument(
        "--version", action="version", version=f"RecipeBox v{__version__}"
    )

    sub = parser.add_subparsers(dest="command", required=True)

    # add
    p_add = sub.add_parser("add", help="Add a new recipe")
    p_add.add_argument("--file", "-f", help="Path to a recipe file (.md, .txt, .yaml)")
    p_add.set_defaults(func=cmd_add)

    # import
    p_imp = sub.add_parser("import", help="Import recipes from a directory")
    p_imp.add_argument("directory", help="Directory of recipe files")
    p_imp.set_defaults(func=cmd_import)

    # list
    sub.add_parser("list", help="List all recipes").set_defaults(func=cmd_list)

    # search
    p_search = sub.add_parser("search", help="Search recipes")
    p_search.add_argument(
        "query", help="Search query (ingredients, cuisine, meal type, etc.)"
    )
    p_search.add_argument(
        "--mode", choices=["semantic", "keyword", "hybrid"], default="hybrid"
    )
    p_search.add_argument("--top-k", type=int, default=10)
    p_search.set_defaults(func=cmd_search)

    # interactive
    sub.add_parser(
        "interactive", aliases=["i", "chat"], help="Interactive Q&A mode"
    ).set_defaults(func=cmd_interactive)

    # stats
    sub.add_parser("stats", help="Show collection statistics").set_defaults(
        func=cmd_stats
    )

    # demo
    sub.add_parser("demo", help="Run demo with sample recipes").set_defaults(
        func=cmd_demo
    )

    return parser


def main(argv: list[str] | None = None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if hasattr(args, "func"):
        args.func(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
