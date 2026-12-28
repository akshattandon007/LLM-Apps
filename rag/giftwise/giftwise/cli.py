"""GiftWise CLI — personal gift recommendation RAG from your notes."""

import argparse
import sys
from pathlib import Path

from giftwise import __version__
from giftwise.config import notes_dir
from giftwise.index import index_notes, list_indexed_people
from giftwise.query import retrieve, generate


def cmd_init(args) -> int:
    """Initialize GiftWise: create notes directory and sample files."""
    nd = notes_dir()
    print(f"  ✓  Notes directory: {nd}")
    print(f"  ✓  ChromaDB will be stored in ~/.giftwise/chroma_db/")

    # Create sample note files
    sample_1 = nd / "alice.txt"
    if not sample_1.exists():
        sample_1.write_text(
            "Alice — my partner\n"
            "Birthday: March 14\n"
            "Loves: cooking, hiking, indie music, vintage cameras\n"
            "Sizes: Medium top, 28-30 waist, 7.5 shoe (US women's)\n"
            "Allergies: shellfish\n"
            "Past gifts I've given: Le Creuset dutch oven (loved it), "
            "Patagonia fleece (wears it constantly), vinyl record of Japanese Breakfast\n"
            "Wish list: wants to try pottery, mentioned wanting a film camera, "
            "loves the brand Staud\n"
            "Favorite scents: cedar, vanilla, bergamot\n"
            "Dislikes: crowded spaces, surprises that involve people jumping out\n"
        )
        print(f"  ✓  Created sample note: {sample_1}")

    sample_2 = nd / "bob.txt"
    if not sample_2.exists():
        sample_2.write_text(
            "Bob — my dad\n"
            "Birthday: July 22\n"
            "Loves: fishing, classic rock, woodworking, bourbon\n"
            "Sizes: XL shirt, 36-34 pants, 11 shoe (US men's)\n"
            "Past gifts: Yeti cooler (uses every weekend), "
            "concert tickets (huge hit), subscription to Woodsmith magazine\n"
            "Wish list: needs new fishing rod, mentioned wanting a "
            "decent pocket knife, always runs out of good bourbon\n"
            "Dislikes: spicy food, anything with too much tech\n"
        )
        print(f"  ✓  Created sample note: {sample_2}")

    sample_3 = nd / "charlie.txt"
    if not sample_3.exists():
        sample_3.write_text(
            "Charlie — my 10-year-old nephew\n"
            "Birthday: September 5\n"
            "Loves: Minecraft, dinosaurs, LEGO, drawing comics\n"
            "Sizes: Youth Medium top, Youth 4 shoe (US boys)\n"
            "Past gifts: LEGO dinosaur set (favorite thing ever), "
            "Minecraft handbook set (reads them constantly)\n"
            "Wish list: wants a \"real\" drawing tablet, "
            "asked for a subscription to National Geographic Kids\n"
            "Dislikes: clothes as gifts, vegetables\n"
        )
        print(f"  ✓  Created sample note: {sample_3}")

    print("\n  📝  Add your own notes: write .txt files in the notes directory,")
    print("     or use: giftwise add <person> <note>")
    print("\n  Then run: giftwise index")
    print("  Then ask: giftwise ask \"what should I get for mom's birthday?\"")
    return 0


def cmd_add(args) -> int:
    """Add a note about a person."""
    nd = notes_dir()
    fpath = nd / f"{args.person}.txt"

    if fpath.exists():
        existing = fpath.read_text(encoding="utf-8").strip()
        if existing:
            args.note = existing + "\n" + args.note

    fpath.write_text(args.note + "\n", encoding="utf-8")
    print(f"  ✓  Added note for '{args.person}'")
    return 0


def cmd_show(args) -> int:
    """Show notes for a person."""
    nd = notes_dir()
    fpath = nd / f"{args.person}.txt"
    if not fpath.exists():
        print(f"  ⚠  No notes for '{args.person}'")
        return 1
    print(fpath.read_text(encoding="utf-8").strip())
    return 0


def cmd_list(args) -> int:
    """List all people with notes."""
    nd = notes_dir()
    files = sorted(nd.glob("*.txt"))
    if not files:
        print("  ℹ  No notes yet. Add some with: giftwise add <person> <note>")
        return 0
    for f in files:
        person = f.stem
        lines = f.read_text(encoding="utf-8").strip().split("\n")
        summary = lines[0][:60] if lines else "(empty)"
        print(f"  • {person}: {summary}")
    return 0


def cmd_index(args) -> int:
    """Index all notes into the vector store."""
    print("  Indexing notes...")
    count = index_notes(person=args.person or "")
    print(f"\n  ✅  Indexed {count} chunks total")
    return 0


def cmd_ask(args) -> int:
    """Ask a gift recommendation question."""
    # First check if anything is indexed
    people = list_indexed_people()
    if not people:
        print("  ⚠  No indexed notes found. Run 'giftwise index' first.")
        return 1

    print(f"  🔍  Searching notes about: {', '.join(people)}")
    print(f"  Query: {args.query}\n")

    person_filter = args.person or None
    chunks = retrieve(args.query, n_results=args.top_k, person_filter=person_filter)

    if not chunks:
        print("  ℹ  No relevant notes found for this query.")
        return 0

    print(f"  Retrieved {len(chunks)} relevant note chunks\n")

    if args.no_llm:
        # Just show the retrieved notes
        for i, c in enumerate(chunks, 1):
            person = c["metadata"].get("person", "?")
            print(f"  --- [{i}] Note about {person} (distance: {c['distance']:.3f}) ---")
            print(f"  {c['document']}\n")
    else:
        # Generate with LLM
        print("  Generating recommendation...\n")
        result = generate(args.query, chunks)
        print(result)

    return 0


def main(argv: list = None) -> int:
    parser = argparse.ArgumentParser(
        prog="giftwise",
        description="GiftWise — personal gift recommendation RAG from your notes",
    )
    parser.add_argument("--version", action="version", version=f"GiftWise v{__version__}")

    sub = parser.add_subparsers(dest="command", required=True)

    # init
    p_init = sub.add_parser("init", help="Initialize GiftWise with sample notes")

    # add
    p_add = sub.add_parser("add", help="Add a note about a person")
    p_add.add_argument("person", help="Person's name (used as filename)")
    p_add.add_argument("note", help="Note content about this person")

    # show
    p_show = sub.add_parser("show", help="Show notes for a person")
    p_show.add_argument("person", help="Person's name")

    # list
    sub.add_parser("list", help="List all people with notes")

    # index
    p_index = sub.add_parser("index", help="Index notes into vector store")
    p_index.add_argument("--person", "-p", default="", help="Only index this person")

    # ask
    p_ask = sub.add_parser("ask", help="Ask a gift recommendation question")
    p_ask.add_argument("query", help="Your question (e.g. 'what should I get mom for her birthday?')")
    p_ask.add_argument("--person", "-p", default="", help="Filter to this person only")
    p_ask.add_argument("--top-k", type=int, default=5, help="Number of notes to retrieve (default: 5)")
    p_ask.add_argument("--no-llm", action="store_true", help="Skip LLM, just show retrieved notes")

    args = parser.parse_args(argv)

    commands = {
        "init": cmd_init,
        "add": cmd_add,
        "show": cmd_show,
        "list": cmd_list,
        "index": cmd_index,
        "ask": cmd_ask,
    }

    return commands[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
