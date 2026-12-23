#!/usr/bin/env python3
"""
courseRAG — Semantic search over MIT OpenCourseWare.

Usage:
    python3 main.py index       # Fetch courses and build the search index
    python3 main.py search <query>  # Search indexed courses
    python3 main.py info        # Show index stats
"""
import logging
import sys
import json
from pathlib import Path

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.markdown import Markdown

from config import APP_NAME, APP_DESC, DATA_DIR, INDEX_PATH, META_PATH
from fetcher import fetch_all_courses
from embedder import chunk_courses, embed_chunks
from vector_store import build_index, load_index
from searcher import search_courses

console = Console()
logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s | %(message)s",
    handlers=[logging.StreamHandler(sys.stderr)],
)
logger = logging.getLogger(__name__)


def cmd_index():
    """Fetch all courses, chunk, embed, and build the FAISS index."""
    console.print(Panel(f"[bold blue]{APP_NAME}[/] — {APP_DESC}", expand=False))
    console.print("\n[yellow]Step 1/3: Fetching courses from MIT OCW...[/]")

    courses = fetch_all_courses()
    console.print(f"[green]✓[/] Fetched [bold]{len(courses)}[/] courses\n")

    console.print("[yellow]Step 2/3: Chunking and embedding...[/]")
    chunks = chunk_courses(courses)
    embeddings = embed_chunks(chunks)
    console.print(f"[green]✓[/] Generated [bold]{len(embeddings)}[/] embeddings\n")

    console.print("[yellow]Step 3/3: Building FAISS index...[/]")
    build_index(embeddings, chunks)
    console.print(f"[green]✓[/] Index saved to [bold]{INDEX_PATH}[/]")
    console.print(f"[green]✓[/] Metadata saved to [bold]{META_PATH}[/]")

    console.print("\n[bold green]Done![/] Run [bold]python3 main.py search \"your query\"[/] to search.")


def cmd_search(query: str):
    """Search the index for courses matching the query."""
    try:
        results = search_courses(query)
    except RuntimeError as e:
        console.print(f"[red]Error:[/] {e}")
        sys.exit(1)

    if not results:
        console.print("[yellow]No matching courses found. Try a different query.[/]")
        return

    table = Table(title=f"Top {len(results)} Results for: \"{query}\"")
    table.add_column("Score", style="cyan", width=8)
    table.add_column("Course", style="green")
    table.add_column("Snippet", style="white", max_width=60)
    table.add_column("URL", style="blue", no_wrap=True)

    for r in results:
        # Truncate snippet
        snippet = r.chunk_text[:120].replace("\n", " ")
        if len(r.chunk_text) > 120:
            snippet += "..."
        table.add_row(
            f"{r.score:.4f}",
            r.title,
            snippet,
            r.url,
        )

    console.print(table)
    console.print(
        f"\n[dim]Showing {len(results)} result(s). Use -k N to change result count.[/]"
    )


def cmd_info():
    """Show index statistics."""
    loaded = load_index()
    if loaded is None:
        console.print("[yellow]No index found. Run 'python3 main.py index' first.[/]")
        return

    index, meta = loaded
    console.print(Panel(f"[bold]{APP_NAME}[/] — Index Info", expand=False))
    console.print(f"  • Index path: [bold]{INDEX_PATH}[/]")
    console.print(f"  • Metadata path: [bold]{META_PATH}[/]")
    console.print(f"  • Vector count: [bold]{index.ntotal}[/]")
    console.print(f"  • Vector dimension: [bold]{index.d}[/]")
    console.print(f"  • Data directory size: {sum(f.stat().st_size for f in DATA_DIR.iterdir() if f.is_file()) / 1024:.1f} KB")

    # Show sample courses
    sample = meta[:5]
    console.print("\n[bold]Sample indexed courses:[/]")
    for entry in sample:
        console.print(f"  • [green]{entry['title']}[/]")


def main():
    if len(sys.argv) < 2:
        console.print(f"[bold]{APP_NAME}[/] — {APP_DESC}")
        console.print("\nUsage:")
        console.print("  python3 main.py index           Fetch & build index")
        console.print("  python3 main.py search <query>  Search courses")
        console.print("  python3 main.py info            Show index stats")
        sys.exit(1)

    command = sys.argv[1]

    if command == "index":
        cmd_index()
    elif command == "search":
        if len(sys.argv) < 3:
            console.print("[red]Error:[/] Provide a search query.\n  Usage: python3 main.py search \"your query\"")
            sys.exit(1)
        query = " ".join(sys.argv[2:])
        cmd_search(query)
    elif command == "info":
        cmd_info()
    else:
        console.print(f"[red]Unknown command: {command}[/]")
        console.print("Available: index, search, info")
        sys.exit(1)


if __name__ == "__main__":
    main()
