"""Command-line interface for foodlabel."""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .rag_engine import FoodRAGEngine


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="foodlabel",
        description="🍎 RAG-powered food ingredient & nutrition lookup",
    )
    parser.add_argument(
        "question",
        nargs="*",
        help="Your food/nutrition question (e.g., 'Is this keto-friendly?')",
    )
    parser.add_argument(
        "--interactive", "-i",
        action="store_true",
        help="Interactive mode — keep asking questions",
    )
    parser.add_argument(
        "--version",
        action="store_true",
        help="Show version and exit",
    )
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="Force rebuild the food database",
    )

    args = parser.parse_args()

    if args.version:
        print(f"foodlabel v{__version__}")
        return 0

    engine = FoodRAGEngine()

    def ask_once(question: str) -> None:
        print(f"\n🔍 Searching: {question}")
        print("─" * 50)
        result = engine.ask(question)
        print(f"\n{result['answer']}")
        print(f"\n📊 Sources: {len(result['sources'])} food items referenced")
        for src in result["sources"][:3]:
            print(f"  • {src['name']} (relevance: {src['score']:.2f})")

    if args.interactive:
        engine.initialize(force=args.rebuild)
        print("\n🍎 foodlabel interactive — ask anything about food & nutrition!")
        print("Type 'quit', 'exit', or Ctrl+C to stop.\n")
        try:
            while True:
                try:
                    q = input("❓ ").strip()
                except EOFError:
                    break
                if not q:
                    continue
                if q.lower() in ("quit", "exit", "/q"):
                    break
                ask_once(q)
                print()
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
    elif args.question:
        engine.initialize(force=args.rebuild)
        question = " ".join(args.question)
        ask_once(question)
    else:
        parser.print_help()
        return 1

    engine.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
