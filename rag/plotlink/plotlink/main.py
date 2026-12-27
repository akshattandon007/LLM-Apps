"""PlotLink CLI — entry point with click commands."""

import sys

import click

from .fetcher import get_episodes, search_shows
from .indexer import MovieMemory

# Global indexer instance
_memory: MovieMemory | None = None


def get_memory() -> MovieMemory:
    global _memory
    if _memory is None:
        _memory = MovieMemory()
    return _memory


@click.group()
@click.version_option(version="1.0.0", prog_name="plotlink")
def cli():
    """PlotLink — Scene-Memory TV Episode Finder.

    Describe any scene you half-remember and find the exact TV episode.
    Uses RAG over TVmaze episode summaries.
    """


@cli.command()
@click.argument("query", nargs=-1, required=True)
@click.option(
    "--pick",
    "-p",
    type=int,
    default=None,
    help="Auto-pick the Nth search result (1-indexed) without interactive prompt",
)
def index(query, pick):
    """Index a TV show by name. Fetches all episodes and embeds them for search.

    Examples:
        plotlink index "The Office"

        plotlink index "Brooklyn Nine-Nine" --pick 1

        plotlink index office --pick 1

    """
    query_str = " ".join(query)
    print(f'[*] Searching for "{query_str}"...')

    shows = search_shows(query_str)
    if not shows:
        print("[!] No shows found. Try a different search term.")
        sys.exit(1)

    if len(shows) == 1 or pick is not None:
        selected = shows[0 if pick is None else pick - 1] if pick else shows[0]
    else:
        print("\nMultiple shows found. Select one:")
        for i, show in enumerate(shows, 1):
            genres = ", ".join(show.genres[:3]) if show.genres else "N/A"
            year = f" ({show.premiered[:4]})" if show.premiered else ""
            print(f"  {i}. {show.name}{year} [{genres}]")
        print()
        try:
            choice = click.prompt("Pick a number", type=int)
            selected = shows[choice - 1]
        except (ValueError, IndexError):
            print("[!] Invalid selection.")
            sys.exit(1)

    print(f'\n[*] Fetching all episodes for "{selected.name}"...')
    episodes = get_episodes(selected.id, selected.name)

    if not episodes:
        print("[!] No episodes found for this show.")
        sys.exit(1)

    print(f"[*] Found {len(episodes)} episodes. Indexing with embeddings...")
    memory = get_memory()
    count = memory.index_episodes(episodes)

    print(f'[✓] Indexed {count} episodes from "{selected.name}".')
    info = memory.show_info()
    print(
        f"[i] Vector store now has {info['total_episodes']} episodes across {info['total_shows']} shows."
    )


@cli.command()
@click.argument("description", nargs=-1, required=True)
@click.option(
    "--show",
    "-s",
    type=str,
    default=None,
    help="Limit search to a specific show name (exact or partial match)",
)
@click.option(
    "--top", "-n", type=int, default=10, help="Number of results to show (default: 10)"
)
@click.option(
    "--all-shows",
    "-a",
    is_flag=True,
    default=False,
    help="Search across ALL indexed shows instead of default limited scope",
)
def find(description, show, top, all_shows):
    """Search for episodes by describing a scene.

    Examples:
        plotlink find "a character gets stuck in a freezer"

        plotlink find "wedding where cake gets dropped" -s "The Office"

        plotlink find "someone says thats what she said" -a

    """
    query = " ".join(description)
    memory = get_memory()

    # Filter by show if requested
    show_filter = None
    if show:
        shows = memory.list_shows()
        matching = [s for s in shows if show.lower() in s["show_name"].lower()]
        if not matching:
            print(
                f'[!] No indexed shows matching "{show}". Index it first: plotlink index "{show}"'
            )
            print(f"[i] Indexed shows: {', '.join(s['show_name'] for s in shows)}")
            sys.exit(1)
        if len(matching) > 1:
            print(
                f'[i] Multiple matches for "{show}", using first: {matching[0]["show_name"]}'
            )
        show_filter = matching[0]["show_id"]

    print(f'[*] Searching for: "{query}"')
    if show_filter:
        show_name = next(
            s["show_name"] for s in memory.list_shows() if s["show_id"] == show_filter
        )
        print(f"[*] Within: {show_name}")

    results = memory.search(query, n_results=top, show_id=show_filter)

    if not results:
        print("[!] No matching episodes found.")
        print("[i] Tip: Try a different description or index more shows.")
        sys.exit(1)

    print(f"\nFound {len(results)} matching episode(s):\n")

    for i, r in enumerate(results, 1):
        meta = r["metadata"]
        score = 1.0 - min(r["distance"] / 2.0, 1.0)  # Normalize to 0-1 similarity
        label = f"{meta['show_name']} S{meta['season']:02d}E{meta['number']:02d} — {meta['episode_name']}"
        print(f"  {i}. {label}")
        print(f"     Relevance: {score:.0%}")
        # Show first 200 chars of the matched summary
        doc = r["document"]
        # Extract the summary part (after the label prefix)
        summary_start = doc.find(": ") + 2 if ": " in doc else 0
        summary = doc[summary_start:]
        if len(summary) > 300:
            summary = summary[:297] + "..."
        print(f"     Summary: {summary}")
        print()


@cli.command("list")
def list_shows():
    """List all indexed TV shows with episode counts."""
    memory = get_memory()
    shows = memory.list_shows()

    if not shows:
        print('[i] No shows indexed yet. Index one: plotlink index "Show Name"')
        return

    info = memory.show_info()
    print(
        f"\nIndexed Shows ({info['total_episodes']} episodes across {info['total_shows']} shows):\n"
    )
    for s in sorted(shows, key=lambda x: x["show_name"]):
        print(f"  • {s['show_name']} — {s['episode_count']} episodes")
    print()


@cli.command()
@click.argument("show_name", nargs=-1, required=True)
def remove(show_name):
    """Remove an indexed show and all its episodes."""
    name = " ".join(show_name)
    memory = get_memory()
    shows = memory.list_shows()

    matching = [s for s in shows if name.lower() in s["show_name"].lower()]
    if not matching:
        print(f'[!] No indexed show matching "{name}".')
        return

    for s in matching:
        count = memory.remove_show(s["show_id"])
        print(f'[✓] Removed "{s["show_name"]}" ({count} episodes).')


@cli.command()
def info():
    """Show vector store statistics."""
    memory = get_memory()
    info = memory.show_info()
    shows = memory.list_shows()

    print("\nPlotLink Vector Store")
    print(f"  Episodes indexed: {info['total_episodes']}")
    print(f"  Shows indexed:    {info['total_shows']}")
    print(f"  Storage:          {memory.db_dir}")
    if shows:
        print("\n  Shows:")
        for s in sorted(shows, key=lambda x: x["show_name"]):
            print(f"    • {s['show_name']}")
    print()


@cli.command()
def refresh():
    """Re-index every show with fresh data from TVmaze API."""
    memory = get_memory()
    shows = memory.list_shows()

    if not shows:
        print("[i] No shows to refresh.")
        return

    total = 0
    for s in shows:
        print(f'[*] Refreshing "{s["show_name"]}"...')
        episodes = get_episodes(s["show_id"], s["show_name"])
        if episodes:
            count = memory.index_episodes(episodes)
            total += count
            print(f"[✓] Indexed {count} episodes.")
        else:
            print(f'[!] No episodes found for "{s["show_name"]}".')

    print(f"\n[✓] Refresh complete. Indexed {total} episodes total.")


if __name__ == "__main__":
    cli()
