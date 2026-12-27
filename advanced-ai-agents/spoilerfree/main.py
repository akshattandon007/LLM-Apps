#!/usr/bin/env python3
"""SpoilerFree — Multi-Agent Spoiler Detection & Redaction System.

A CLI tool that coordinates three specialized agents to protect you
from spoilers about TV shows and movies you haven't finished yet.

Agents:
  - TrackerAgent:  Manages your watch progress (what you've seen)
  - ScannerAgent:  Analyzes text against TVMaze data for spoiler content
  - SpoilerGuardAgent:  Makes safety judgments and redacts spoilers

Usage:
  spoilerfree add "Show Name" [--seasons N]    Add a show to track
  spoilerfree watched "Show" S E                Mark episode as watched
  spoilerfree status                            Show watch progress
  spoilerfree list                              List all tracked shows
  spoilerfree remove "Show"                     Remove a show
  spoilerfree check --text "..."                Check text for spoilers
  spoilerfree check --url URL                   Check webpage for spoilers
"""

import argparse
import os
import sys

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agents.guard import SpoilerGuardAgent
from agents.scanner import ScannerAgent
from agents.tracker import TrackerAgent


def cmd_add(args, tracker):
    """Add a show to tracking."""
    tracker.add_show(args.name, args.seasons)
    print(f"✅ Added '{args.name}' ({args.seasons} season(s)) to tracking.")
    print(
        f"   Use 'spoilerfree watched \"{args.name}\" S E' to mark episodes as watched."
    )


def cmd_watched(args, tracker):
    """Mark an episode as watched."""
    success = tracker.mark_watched(args.name, args.season, args.episode)
    if success:
        print(f"✅ Marked {args.name} S{args.season}E{args.episode} as watched.")
    else:
        print(
            f"❌ Show '{args.name}' not found. Add it first with 'spoilerfree add \"{args.name}\"'."
        )


def cmd_status(args, tracker):
    """Show watch progress."""
    print(tracker.show_summary())


def cmd_list(args, tracker):
    """Alias for status."""
    cmd_status(args, tracker)


def cmd_remove(args, tracker):
    """Remove a show."""
    success = tracker.remove_show(args.name)
    if success:
        print(f"✅ Removed '{args.name}' from tracking.")
    else:
        print(f"❌ Show '{args.name}' not found.")


def cmd_check(args, tracker):
    """Check text/URL for spoilers."""
    text = args.text
    if not text and args.url:
        # Fetch URL content
        try:
            import urllib.request

            req = urllib.request.Request(
                args.url, headers={"User-Agent": "SpoilerFree/1.0"}
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                content = resp.read().decode("utf-8", errors="replace")
            # Extract text content (strip HTML tags)
            import re

            text = re.sub(r"<[^>]+>", " ", content)
            text = re.sub(r"\s+", " ", text).strip()
            print(f"📄 Fetched {len(text)} characters from {args.url}\n")
        except Exception as e:  # ruff: ignore[catch-exception-or-base-exception]  # noqa: BLE001
            print(f"❌ Failed to fetch URL: {e}")
            sys.exit(1)

    if not text:
        # Read from stdin
        print("📝 Paste the text to check (Ctrl+D when done):")
        text = sys.stdin.read().strip()

    if not text:
        print("❌ No text provided.")
        sys.exit(1)

    print("🔍 Scanning for spoilers...")
    print("   (This fetches show data from TVMaze — may take a moment)\n")

    # Initialize scanner
    scanner = ScannerAgent(tracker)

    # Build spoiler database from TVMaze
    spoiler_db = scanner.build_spoiler_db()

    # Check if we have any shows with data
    found_shows = {k: v for k, v in spoiler_db.items() if v.get("found")}
    if not found_shows:
        print("⚠️  No tracked shows found on TVMaze.")
        print("   Add shows with 'spoilerfree add \"Show Name\"' first.")
        print("   Make sure the name matches TVMaze's listing.\n")
        print("✅ No spoiler analysis possible — text returned as-is:")
        print(text)
        return

    # Scan text
    findings = scanner.scan(text, spoiler_db)

    # Classify and redact
    guard = SpoilerGuardAgent(strictness=getattr(args, "strictness", "normal"))
    classified = guard.classify(findings)
    redacted_text, report = guard.redact(text, classified)

    # Print report
    print(guard.generate_report_text(report))

    # Print redacted text
    if report:
        print("\n" + "=" * 60)
        print("📖 REDACTED TEXT:")
        print("=" * 60)
        print(redacted_text)

        # Save to file for convenience
        output_path = "spoilerfree_output.txt"
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(redacted_text)
        print(f"\n💾 Full redacted text saved to {output_path}")
    else:
        print("\n📖 Original text is safe — no redactions needed.")


def main():
    parser = argparse.ArgumentParser(
        description="SpoilerFree — Multi-agent spoiler detection & redaction",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  spoilerfree add "Stranger Things" --seasons 4
  spoilerfree watched "Stranger Things" 4 8
  spoilerfree check --text "I can't believe that character died!"
  spoilerfree check --url https://example.com/tv-recap
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # add
    p_add = subparsers.add_parser("add", help="Add a show to tracking")
    p_add.add_argument("name", help="Show name (e.g. 'Stranger Things')")
    p_add.add_argument(
        "--seasons", type=int, default=1, help="Total seasons (default: 1)"
    )

    # watched
    p_watched = subparsers.add_parser("watched", help="Mark episode as watched")
    p_watched.add_argument("name", help="Show name")
    p_watched.add_argument("season", type=int, help="Season number")
    p_watched.add_argument("episode", type=int, help="Episode number")

    # status
    subparsers.add_parser("status", help="Show watch progress")

    # list (alias)
    subparsers.add_parser("list", help="List tracked shows")

    # remove
    p_remove = subparsers.add_parser("remove", help="Remove a show")
    p_remove.add_argument("name", help="Show name to remove")

    # check
    p_check = subparsers.add_parser("check", help="Check text for spoilers")
    text_group = p_check.add_mutually_exclusive_group()
    text_group.add_argument("--text", help="Text to check for spoilers")
    text_group.add_argument("--url", help="URL to check for spoilers")
    p_check.add_argument(
        "--strictness",
        choices=["relaxed", "normal", "strict"],
        default="normal",
        help="Spoiler detection strictness",
    )

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(1)

    # Initialize tracker (shared state)
    tracker = TrackerAgent()

    # Route commands
    commands = {
        "add": cmd_add,
        "watched": cmd_watched,
        "status": cmd_status,
        "list": cmd_list,
        "remove": cmd_remove,
        "check": cmd_check,
    }

    cmd_fn = commands.get(args.command)
    if cmd_fn:
        cmd_fn(args, tracker)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
