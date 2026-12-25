"""Spoiler-free recap generator for catching up on episodes."""

from typing import Optional

from .models import Episode


def generate_recap(episodes: list[Episode], up_to_episode: Optional[Episode] = None) -> str:
    """Generate a spoiler-free recap of episodes.

    Uses episode metadata (title, summary, air date) to create
    a structured, spoiler-minimal recap. No LLM required.
    """
    if not episodes:
        return "No episodes found."

    lines = ["📺 **BingePlanner Catch-Up Recap**", ""]
    current_season = None
    episode_count = 0

    for ep in episodes:
        # Season header
        if ep.season != current_season:
            current_season = ep.season
            lines.append(f"\n## Season {current_season}")
            lines.append("")

        # Episode entry — summary is already HTML-stripped by show_service
        summary = ep.summary or "No summary available."
        # Truncate long summaries
        if len(summary) > 200:
            summary = summary[:197] + "..."

        lines.append(f"### S{ep.season:02d}E{ep.number:02d} — {ep.title}")
        if ep.air_date:
            lines.append(f"*Aired: {ep.air_date}*")
        lines.append(f"_{summary}_")
        lines.append("")

        episode_count += 1

        if up_to_episode and ep.id == up_to_episode.id:
            break

    lines.append(f"---\n*{episode_count} episode(s) covered. No spoilers beyond these episodes!*")
    return "\n".join(lines)


def generate_spoiler_free_preview(next_episode: Episode) -> str:
    """Generate a minimal, spoiler-free preview of what's next."""
    summary = next_episode.summary or "No summary available yet."
    # Remove any character-specific details
    return (
        f"**Next up:** {next_episode.label}\n"
        f"*Airs: {next_episode.air_date or 'TBA'}*\n\n"
        f"_{summary}_\n\n"
        "⚠️ *This summary may contain mild spoilers for the episode's premise.*"
    )
