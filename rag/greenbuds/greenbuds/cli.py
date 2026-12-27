"""CLI entry point for GreenBudds plant health RAG system."""

import argparse
import sys

from greenbuds import __version__
from greenbuds.data import load_knowledge_base
from greenbuds.diagnose import DiagnosisEngine


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser."""
    parser = argparse.ArgumentParser(
        prog="greenbuds",
        description="🌿 GreenBudds — Plant Health Q&A RAG System",
        epilog="Describe your plant's symptoms and get a diagnosis using RAG over expert plant care guides.",
    )
    parser.add_argument(
        "--version",
        "-V",
        action="version",
        version=f"greenbuds {__version__}",
    )
    parser.add_argument(
        "query",
        nargs="?",
        help="Describe your plant's symptoms (e.g., 'my monstera has yellow leaves')",
    )
    parser.add_argument(
        "--top-k",
        "-k",
        type=int,
        default=5,
        help="Number of relevant sources to retrieve (default: 5)",
    )
    parser.add_argument(
        "--list-plants",
        "-l",
        action="store_true",
        help="List all plants in the knowledge base",
    )
    parser.add_argument(
        "--interactive",
        "-i",
        action="store_true",
        help="Run in interactive mode",
    )
    parser.add_argument(
        "--kb-path",
        type=str,
        default=None,
        help="Path to custom plant knowledge base JSON file",
    )
    return parser


def main() -> None:
    """Main CLI entry point."""
    parser = build_parser()
    args = parser.parse_args()

    # Load the knowledge base
    try:
        kb = load_knowledge_base(args.kb_path)
    except FileNotFoundError as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)

    # Initialize the diagnosis engine
    engine = DiagnosisEngine()
    engine.load(kb)

    if args.list_plants:
        plants = engine.list_plants()
        print(f"📋 Plants in database ({len(plants)}):")
        for p in plants:
            print(f"  - {p['name']} ({p['common_name']}) [{p['care_level']}]")
        return

    if args.interactive:
        engine.interactive_mode()
        return

    if args.query:
        result = engine.diagnose(args.query, top_k=args.top_k)
        engine._print_diagnosis(result)
        return

    # No query or mode specified — show help
    parser.print_help()
    print("\n\n💡 Example: greenbuds 'my snake plant has mushy leaves'")
