"""
TrackerAgent — Manages user's watch progress state.

Responsibilities:
- Load/save watch progress from config JSON
- Add new shows to tracking
- Mark episodes as watched
- Query what's been watched for spoiler checking
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Optional


DEFAULT_CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.json")


class TrackerAgent:
    """Stateful agent that maintains a user's TV show watch progress."""

    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path or DEFAULT_CONFIG_PATH
        self.data: Dict = self._load()

    # ── Persistence ──────────────────────────────────────────────

    def _load(self) -> Dict:
        """Load watch progress from JSON config file."""
        if not os.path.exists(self.config_path):
            return {"shows": {}}
        try:
            with open(self.config_path, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return {"shows": {}}

    def _save(self) -> None:
        """Persist current watch progress to JSON config file."""
        with open(self.config_path, "w") as f:
            json.dump(self.data, f, indent=2)

    # ── Commands ─────────────────────────────────────────────────

    def add_show(self, name: str, total_seasons: int = 1) -> Dict:
        """
        Add a new show to tracking.

        Args:
            name: Show name (will be lowercased for lookups).
            total_seasons: How many seasons exist (default 1).

        Returns:
            The show entry dict.
        """
        key = name.strip().lower()
        if key in self.data["shows"]:
            return self.data["shows"][key]

        entry = {
            "name": name.strip(),
            "total_seasons": total_seasons,
            "watched_episodes": {},
            "last_watched": None,
        }
        self.data["shows"][key] = entry
        self._save()
        return entry

    def mark_watched(self, name: str, season: int, episode: int) -> bool:
        """
        Mark a specific episode as watched.

        Args:
            name: Show name.
            season: Season number (1-indexed).
            episode: Episode number (1-indexed).

        Returns:
            True if marked, False if show not found.
        """
        key = name.strip().lower()
        show = self.data["shows"].get(key)
        if show is None:
            return False

        season_key = str(season)
        if season_key not in show["watched_episodes"]:
            show["watched_episodes"][season_key] = []

        if episode not in show["watched_episodes"][season_key]:
            show["watched_episodes"][season_key].append(episode)

        show["last_watched"] = datetime.now().isoformat()
        self._save()
        return True

    def remove_show(self, name: str) -> bool:
        """Remove a show from tracking. Returns True if found."""
        key = name.strip().lower()
        if key in self.data["shows"]:
            del self.data["shows"][key]
            self._save()
            return True
        return False

    # ── Queries ──────────────────────────────────────────────────

    def get_watched_info(self, name: str) -> Optional[Dict]:
        """
        Get watch info for a specific show.

        Returns:
            Dict with show details, or None if not tracked.
        """
        key = name.strip().lower()
        return self.data["shows"].get(key)

    def get_all_shows(self) -> Dict[str, Dict]:
        """Get all tracked shows."""
        return dict(self.data["shows"])

    def is_episode_watched(self, name: str, season: int, episode: int) -> bool:
        """Check if a specific episode has been watched."""
        key = name.strip().lower()
        show = self.data["shows"].get(key)
        if show is None:
            return False
        season_key = str(season)
        watched = show.get("watched_episodes", {}).get(season_key, [])
        return episode in watched

    def get_unwatched_seasons(self, name: str) -> List[int]:
        """
        Get list of season numbers that have ANY unwatched episodes.
        If a season has no watched_episodes entry at all, it's fully unwatched.
        """
        key = name.strip().lower()
        show = self.data["shows"].get(key)
        if show is None:
            return []

        total = show.get("total_seasons", 1)
        watched = show.get("watched_episodes", {})
        unwatched = []
        for s in range(1, total + 1):
            s_key = str(s)
            if s_key not in watched or len(watched[s_key]) == 0:
                unwatched.append(s)
        return unwatched

    def show_summary(self) -> str:
        """Return a human-readable summary of all tracked shows."""
        if not self.data["shows"]:
            return "No shows tracked yet. Use 'spoilerfree add <show-name>' to start."

        lines = ["📺 Tracked Shows:\n"]
        for key, show in sorted(self.data["shows"].items()):
            name = show.get("name", key)
            total = show.get("total_seasons", "?")
            watched = show.get("watched_episodes", {})
            ep_count = sum(len(eps) for eps in watched.values())
            last = show.get("last_watched", "never")
            if last and last != "never":
                last = last[:10]  # date only
            lines.append(f"  • {name} ({total} seasons, {ep_count} eps watched, last: {last})")
        return "\n".join(lines)
