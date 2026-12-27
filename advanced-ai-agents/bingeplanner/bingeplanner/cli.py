"""CLI entry point for BingePlanner."""

import argparse
import sys

from . import __version__
from .coordinator import BingeCoordinator
from .models import Show


def _print_show(show: Show):
    """Pretty-print a show."""
    genres = ", ".join(show.genres) if show.genres else "N/A"
    print(f"\n📺 {show.name}")
    print(
        f"   ID: {show.id} | Status: {show.status} | Premiered: {show.premiered or 'N/A'}"
    )
    print(f"   Genres: {genres}")
    if show.summary:
        # Truncate long summaries
        summary = (
            show.summary[:200] + "..." if len(show.summary) > 200 else show.summary
        )
        print(f"   Summary: {summary}")


def _print_episode(ep, show_name: str = ""):
    """Pretty-print an episode."""
    marker = "📽️"
    print(f"   {marker} S{ep.season:02d}E{ep.number:02d} — {ep.title}")
    if ep.air_date:
        print(f"       Air date: {ep.air_date}")
    if ep.summary:
        s = ep.summary[:150] + "..." if len(ep.summary) > 150 else ep.summary
        print(f"       {s}")


def cmd_search(args, coord: BingeCoordinator):
    """Search for a show."""
    results = coord.search_show(args.query)
    if not results:
        print(f"No shows found for '{args.query}'.")
        return
    print(f"\nFound {len(results)} show(s):")
    for show in results:
        _print_show(show)


def cmd_show(args, coord: BingeCoordinator):
    """Show details and episodes."""
    show = coord.get_show_info(args.show_id)
    if not show:
        print(f"Show with ID {args.show_id} not found.")
        return

    _print_show(show)

    if args.episodes:
        episodes = coord.get_episodes(args.show_id)
        if not episodes:
            print("\n   No episode data available.")
        else:
            print(f"\n   📋 Episodes ({len(episodes)} total):")
            for ep in episodes[:50]:  # Limit display
                _print_episode(ep, show.name)
            if len(episodes) > 50:
                print(f"   ... and {len(episodes) - 50} more episodes.")


def cmd_group_create(args, coord: BingeCoordinator):
    """Create a new watch group."""
    # Search for the show first
    results = coord.search_show(args.show)
    if not results:
        print(f"Show '{args.show}' not found. Try a more specific search.")
        return

    if len(results) > 1:
        print(f"Multiple shows found for '{args.show}':")
        for s in results:
            print(f"   {s.id}: {s.name} ({s.status})")
        print(f"\nUsing first result: {results[0].name}")
        show = results[0]
    else:
        show = results[0]

    existing = coord.get_group(show.name)
    if existing:
        print(
            f"Group '{show.name}' already exists with {len(existing.friends)} friend(s)."
        )
        return

    coord.create_group(show.id, show.name)
    print(f"✅ Created watch group for '{show.name}' (ID: {show.id}).")
    print(
        f'   Add friends with: bingeplanner group add "{show.name}" --name "Friend" --season 1 --episode 0'
    )


def cmd_group_add(args, coord: BingeCoordinator):
    """Add a friend to a group."""
    group = coord.get_group(args.show)
    if not group:
        print(f"No watch group for '{args.show}'. Create one first with:")
        print(f'   bingeplanner group create "{args.show}"')
        return

    coord.add_friend_to_group(args.show, args.name, args.season, args.episode)
    print(
        f"✅ Added {args.name} (S{args.season:02d}E{args.episode:02d}) to '{args.show}'."
    )


def cmd_group_remove(args, coord: BingeCoordinator):
    """Remove a friend from a group."""
    if coord.remove_friend_from_group(args.show, args.name):
        print(f"✅ Removed {args.name} from '{args.show}'.")
    else:
        print(f"Friend '{args.name}' not found in '{args.show}'.")


def cmd_group_list(args, coord: BingeCoordinator):
    """List all groups and their friends."""
    groups = coord.list_groups()
    if not groups:
        print("No watch groups yet. Create one with:")
        print('   bingeplanner group create "Show Name"')
        return

    for g in groups:
        print(f"\n📺 {g.show_name}")
        if not g.friends:
            print("   No friends added yet.")
        else:
            for f in g.friends:
                progress = (
                    f"S{f.current_season:02d}E{f.current_episode:02d}"
                    if f.current_episode > 0
                    else "Not started"
                )
                print(f"   👤 {f.name}: {progress}")


def cmd_group_delete(args, coord: BingeCoordinator):
    """Delete a group."""
    if coord.delete_group(args.show):
        print(f"✅ Deleted group '{args.show}'.")
    else:
        print(f"Group '{args.show}' not found.")


def cmd_progress(args, coord: BingeCoordinator):
    """Update a friend's watch progress."""
    if coord.update_progress(args.show, args.name, args.season, args.episode):
        print(
            f"✅ Updated {args.name} to S{args.season:02d}E{args.episode:02d} on '{args.show}'."
        )
    else:
        print("Could not update. Check that the group and friend exist.")


def cmd_plan(args, coord: BingeCoordinator):
    """Generate a watch plan for the group."""
    plan = coord.generate_plan(args.show)
    if plan is None:
        print(f"No watch group found for '{args.show}'. Create one first.")
        return

    if not plan.participants:
        print(f"Group '{args.show}' has no friends. Add some first!")
        return

    if plan.episode is None:
        print("Could not determine next episode. Check the show ID is correct.")
        return

    print(f"\n📋 Watch Plan for '{plan.show_name}'")
    print(f"   Participants: {', '.join(plan.participants)}")
    print(f"\n   📽️ Next group watch: {plan.episode.label}")
    if plan.episode.air_date:
        print(f"      Air date: {plan.episode.air_date}")
    if plan.episode.summary:
        s = (
            plan.episode.summary[:200] + "..."
            if len(plan.episode.summary) > 200
            else plan.episode.summary
        )
        print(f"      {s}")

    # Show who's ahead/behind
    group = coord.get_group(args.show)
    if group:
        max_f = max(group.friends, key=lambda f: (f.current_season, f.current_episode))
        min_f = min(group.friends, key=lambda f: (f.current_season, f.current_episode))
        print("\n   📊 Progress Gap:")
        print(
            f"      Furthest: {max_f.name} (S{max_f.current_season:02d}E{max_f.current_episode:02d})"
        )
        print(
            f"      Behind:   {min_f.name} (S{min_f.current_season:02d}E{min_f.current_episode:02d})"
        )
        if plan.suggested_slots:
            print("\n   🕐 Suggested Times:")
            for slot in plan.suggested_slots[:3]:
                names = ", ".join(slot.friends_available)
                print(
                    f"      {slot.day} {slot.start_time.strftime('%H:%M')}-{slot.end_time.strftime('%H:%M')} — {names}"
                )


def cmd_recap(args, coord: BingeCoordinator):
    """Generate a catch-up recap for a friend."""
    recap_text = coord.get_recap_for_friend(args.show, args.name)
    if recap_text is None:
        print(f"Group '{args.show}' not found.")
        return
    print(recap_text)


def cmd_spoiler(args, coord: BingeCoordinator):
    """Check spoiler risk for the group."""
    risk = coord.check_spoiler_risk(args.show, args.day)
    print(risk)


def cmd_episodes(args, coord: BingeCoordinator):
    """List episodes for a show (by name lookup)."""
    results = coord.search_show(args.show)
    if not results:
        print(f"Show '{args.show}' not found.")
        return
    show = results[0]
    episodes = coord.get_episodes(show.id)
    if not episodes:
        print(f"No episode data for '{show.name}'.")
        return
    print(f"\n📋 Episodes for '{show.name}' ({len(episodes)} total):")
    for ep in episodes[: args.limit]:
        _print_episode(ep, show.name)
    if len(episodes) > args.limit:
        print(f"\n... and {len(episodes) - args.limit} more. Use --limit to show more.")


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser."""
    parser = argparse.ArgumentParser(
        prog="bingeplanner",
        description="Multi-Agent Watch Party Coordinator — coordinate group TV watching across different paces.",
        epilog="Examples:\n"
        '  bingeplanner search "Severance"\n'
        "  bingeplanner show 456 --episodes\n"
        '  bingeplanner group create "Severance"\n'
        '  bingeplanner group add "Severance" --name Alice --season 1 --episode 3\n'
        '  bingeplanner plan "Severance"\n'
        '  bingeplanner recap "Severance" --name Alice\n'
        '  bingeplanner spoiler "Severance" --day Wednesday',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--version", action="version", version=f"BingePlanner v{__version__}"
    )

    sub = parser.add_subparsers(dest="command", help="Available commands")

    # search
    p_search = sub.add_parser("search", help="Search for a TV show")
    p_search.add_argument("query", help="Show name to search for")

    # show
    p_show = sub.add_parser("show", help="Get show details and episodes")
    p_show.add_argument("show_id", type=int, help="TVMaze show ID")
    p_show.add_argument("--episodes", "-e", action="store_true", help="List episodes")

    # group
    p_group = sub.add_parser("group", help="Manage watch groups")
    group_sub = p_group.add_subparsers(dest="group_command", help="Group sub-commands")

    p_gc = group_sub.add_parser("create", help="Create a new watch group")
    p_gc.add_argument("show", help="Show name to create group for")

    p_ga = group_sub.add_parser("add", help="Add a friend to a group")
    p_ga.add_argument("show", help="Show name")
    p_ga.add_argument("--name", "-n", required=True, help="Friend's name")
    p_ga.add_argument("--season", "-s", type=int, default=1, help="Current season")
    p_ga.add_argument(
        "--episode", "-e", type=int, default=0, help="Current episode (0 = not started)"
    )

    p_gr = group_sub.add_parser("remove", help="Remove a friend from a group")
    p_gr.add_argument("show", help="Show name")
    p_gr.add_argument("--name", "-n", required=True, help="Friend's name")

    group_sub.add_parser("list", help="List all groups and their friends")

    p_gd = group_sub.add_parser("delete", help="Delete a watch group")
    p_gd.add_argument("show", help="Show name to delete")

    # progress
    p_prog = sub.add_parser("progress", help="Update a friend's watch progress")
    p_prog.add_argument("show", help="Show name")
    p_prog.add_argument("--name", "-n", required=True, help="Friend's name")
    p_prog.add_argument(
        "--season", "-s", type=int, required=True, help="Current season"
    )
    p_prog.add_argument(
        "--episode", "-e", type=int, required=True, help="Current episode"
    )

    # plan
    p_plan = sub.add_parser("plan", help="Generate a watch plan for the group")
    p_plan.add_argument("show", help="Show name")

    # recap
    p_recap = sub.add_parser("recap", help="Generate a spoiler-safe catch-up recap")
    p_recap.add_argument("show", help="Show name")
    p_recap.add_argument("--name", "-n", required=True, help="Friend's name")

    # spoiler
    p_spoil = sub.add_parser("spoiler", help="Check spoiler risk for the group")
    p_spoil.add_argument("show", help="Show name")
    p_spoil.add_argument(
        "--day", "-d", default="Monday", help="Social media day to watch out for"
    )

    # episodes
    p_eps = sub.add_parser("episodes", help="List episodes for a show by name")
    p_eps.add_argument("show", help="Show name")
    p_eps.add_argument(
        "--limit", "-l", type=int, default=20, help="Max episodes to show"
    )

    return parser


def cmd_group(args, coord: BingeCoordinator):
    """Dispatch group subcommands."""
    sub_map = {
        "create": cmd_group_create,
        "add": cmd_group_add,
        "remove": cmd_group_remove,
        "list": cmd_group_list,
        "delete": cmd_group_delete,
    }
    handler = sub_map.get(args.group_command)
    if handler:
        handler(args, coord)
    else:
        print("Unknown group command. Use: create, add, remove, list, delete")


COMMAND_MAP = {
    "search": cmd_search,
    "show": cmd_show,
    "group": cmd_group,
    "progress": cmd_progress,
    "plan": cmd_plan,
    "recap": cmd_recap,
    "spoiler": cmd_spoiler,
    "episodes": cmd_episodes,
}


def main(argv: list[str] | None = None) -> int:
    """Main entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return 0

    coord = BingeCoordinator()
    handler = COMMAND_MAP.get(args.command)
    if handler:
        handler(args, coord)
    else:
        parser.print_help()

    return 0


if __name__ == "__main__":
    sys.exit(main())
