#!/usr/bin/env python3
"""LabelLens — Ingredient Label Decoder

A RAG-powered tool that helps consumers decode food ingredient labels,
identify hidden allergens, and understand what's in their food.

Usage:
    python main.py --query "Is caseinate safe for a milk allergy?"
    python main.py --ingredients "water, sugar, caseinate, soy lecithin, natural flavors"  # noqa: E501
    python main.py --product "peanut butter"       # search Open Food Facts
    python main.py --interactive                    # interactive REPL mode
    python main.py --init-corpus                    # (re)build the RAG corpus
"""

import argparse
import logging

from data_sources import extract_ingredients, search_off_products
from rag_engine import (
    analyze_ingredient_list,
    generate_answer,
    initialize_corpus,
    retrieve,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s  %(name)s  %(message)s",
)
logger = logging.getLogger("labellens")


def interactive_mode():
    """Run an interactive REPL for ingredient questions."""
    print("🔬 LabelLens Interactive Mode")
    print("Ask about ingredients, allergens, or paste an ingredient list.")
    print("Type 'quit' to exit, 'rebuild' to rebuild the corpus.\n")

    while True:
        try:
            query = input(">>> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not query:
            continue
        if query.lower() in ("quit", "exit", "q"):
            break
        if query.lower() == "rebuild":
            print("Rebuilding corpus...")
            count = initialize_corpus(force=True)
            print(f"Corpus rebuilt: {count} documents.\n")
            continue

        # Check if it looks like an ingredient list (comma-separated)
        if "," in query and len(query.split(",")) > 1:
            print("\n📋 Analyzing ingredient list...\n")
            answer = analyze_ingredient_list(query)
        else:
            print(f"\n🔍 Searching for: {query}\n")
            context = retrieve(query)
            if not context:
                print(
                    "No relevant information found. Try rebuilding the corpus with 'rebuild'.\n"
                )
                continue
            answer = generate_answer(query, context)

        print(answer)
        print("\n" + "─" * 50 + "\n")


def main():
    parser = argparse.ArgumentParser(description="LabelLens — Ingredient Label Decoder")
    parser.add_argument(
        "--init-corpus", action="store_true", help="(Re)build the RAG corpus"
    )
    parser.add_argument(
        "--query", type=str, help="Ask a question about an ingredient or allergen"
    )
    parser.add_argument(
        "--ingredients", type=str, help="Analyze a comma-separated ingredient list"
    )
    parser.add_argument(
        "--product", type=str, help="Look up a product on Open Food Facts"
    )
    parser.add_argument(
        "--interactive", action="store_true", help="Run in interactive REPL mode"
    )
    parser.add_argument(
        "--verbose", action="store_true", help="Show detailed retrieval info"
    )

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger("labellens").setLevel(logging.DEBUG)

    # Initialize the corpus on first run if needed
    count = initialize_corpus()
    if args.verbose:
        print(f"Corpus ready: {count} documents indexed.\n")

    if args.init_corpus:
        count = initialize_corpus(force=True)
        print(f"✅ Corpus rebuilt: {count} documents.")
        return

    if args.interactive:
        interactive_mode()
        return

    if args.product:
        print(f"🔍 Searching Open Food Facts for: {args.product}")
        products = search_off_products(args.product)
        if not products:
            print("No products found.")
            return

        for p in products[:3]:
            info = extract_ingredients(p)
            print(f"\n📦 {info['product_name']}")
            if info["ingredients_text"]:
                print(f"   Ingredients: {info['ingredients_text'][:200]}...")
            if info["allergens"]:
                print(f"   ⚠️  Allergens: {', '.join(info['allergens'])}")
            print()
        return

    if args.ingredients:
        print(f"📋 Analyzing: {args.ingredients}\n")
        answer = analyze_ingredient_list(args.ingredients)
        print(answer)
        return

    if args.query:
        print(f"🔍 Query: {args.query}\n")
        context = retrieve(args.query)
        if not context:
            print("No relevant information found.")
            return
        if args.verbose:
            print(f"Retrieved {len(context)} documents:\n")
            for i, doc in enumerate(context):
                print(
                    f"  [{i + 1}] (distance={doc['distance']:.4f}) "
                    f"[{doc['metadata'].get('allergen', doc['metadata'].get('ingredient', '?'))}]"
                )
                print(f"      {doc['content'][:100]}...\n")
        answer = generate_answer(args.query, context)
        print(answer)
        return

    # Default: show help
    parser.print_help()
    print('\n\nExample: python main.py --query "Is caseinate safe for milk allergy?"')


if __name__ == "__main__":
    main()
