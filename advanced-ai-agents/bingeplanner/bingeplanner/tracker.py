"""Local JSON-based progress tracking for friends and watch groups."""

import json
import os

from .models import Friend, WatchGroup

DEFAULT_DATA_DIR = os.path.expanduser("~/.bingeplanner")
DATA_FILE = os.path.join(DEFAULT_DATA_DIR, "groups.json")


def _ensure_dir():
    os.makedirs(DEFAULT_DATA_DIR, exist_ok=True)


def _load_all() -> dict:
    """Load all groups from disk."""
    _ensure_dir()
    if not os.path.exists(DATA_FILE):
        return {"groups": []}
    try:
        with open(DATA_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {"groups": []}


def _save_all(data: dict):
    """Save all groups to disk."""
    _ensure_dir()
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def list_groups() -> list[WatchGroup]:
    """List all saved watch groups."""
    data = _load_all()
    groups = []
    for g in data.get("groups", []):
        friends = [Friend(**f) for f in g.get("friends", [])]
        groups.append(
            WatchGroup(
                show_id=g["show_id"],
                show_name=g["show_name"],
                friends=friends,
            )
        )
    return groups


def find_group(show_name: str) -> WatchGroup | None:
    """Find a group by show name (case-insensitive)."""
    for g in list_groups():
        if g.show_name.lower() == show_name.lower():
            return g
    return None


def find_group_by_id(show_id: int) -> WatchGroup | None:
    """Find a group by TVMaze show ID."""
    for g in list_groups():
        if g.show_id == show_id:
            return g
    return None


def create_group(show_id: int, show_name: str) -> WatchGroup:
    """Create a new watch group."""
    data = _load_all()
    group = WatchGroup(show_id=show_id, show_name=show_name)
    data["groups"].append(
        {
            "show_id": group.show_id,
            "show_name": group.show_name,
            "friends": [],
        }
    )
    _save_all(data)
    return group


def add_friend(
    show_name: str, friend_name: str, season: int = 1, episode: int = 0
) -> WatchGroup | None:
    """Add a friend to a watch group, or create the group if it doesn't exist."""
    group = find_group(show_name)
    if not group:
        # Need show_id — search TVMaze
        return None
    # Remove existing friend with same name
    group.friends = [f for f in group.friends if f.name.lower() != friend_name.lower()]
    group.friends.append(
        Friend(
            name=friend_name,
            current_season=season,
            current_episode=episode,
        )
    )
    _update_group(group)
    return group


def remove_friend(show_name: str, friend_name: str) -> bool:
    """Remove a friend from a group. Returns True if found and removed."""
    group = find_group(show_name)
    if not group:
        return False
    before = len(group.friends)
    group.friends = [f for f in group.friends if f.name.lower() != friend_name.lower()]
    if len(group.friends) == before:
        return False
    _update_group(group)
    return True


def update_progress(
    show_name: str, friend_name: str, season: int, episode: int
) -> bool:
    """Update a friend's watch progress."""
    group = find_group(show_name)
    if not group:
        return False
    for f in group.friends:
        if f.name.lower() == friend_name.lower():
            f.current_season = season
            f.current_episode = episode
            _update_group(group)
            return True
    return False


def delete_group(show_name: str) -> bool:
    """Delete a watch group and all its data."""
    data = _load_all()
    before = len(data["groups"])
    data["groups"] = [
        g for g in data["groups"] if g["show_name"].lower() != show_name.lower()
    ]
    if len(data["groups"]) == before:
        return False
    _save_all(data)
    return True


def _update_group(group: WatchGroup):
    """Replace a group in storage with updated data."""
    data = _load_all()
    for i, g in enumerate(data["groups"]):
        if g["show_id"] == group.show_id:
            data["groups"][i] = {
                "show_id": group.show_id,
                "show_name": group.show_name,
                "friends": [
                    {
                        "name": f.name,
                        "current_season": f.current_season,
                        "current_episode": f.current_episode,
                        "timezone": f.timezone,
                    }
                    for f in group.friends
                ],
            }
            _save_all(data)
            return
    # Group not found — add it
    data["groups"].append(
        {
            "show_id": group.show_id,
            "show_name": group.show_name,
            "friends": [
                {
                    "name": f.name,
                    "current_season": f.current_season,
                    "current_episode": f.current_episode,
                    "timezone": f.timezone,
                }
                for f in group.friends
            ],
        }
    )
    _save_all(data)
