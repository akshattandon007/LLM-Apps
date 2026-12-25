"""Data models for BingePlanner."""

from dataclasses import dataclass, field, asdict
from typing import Optional
from datetime import time


@dataclass
class Episode:
    """A single TV episode from TVMaze."""
    id: int
    season: int
    number: int
    title: str
    air_date: Optional[str]
    summary: Optional[str]  # stripped HTML summary
    image_url: Optional[str]

    @property
    def label(self) -> str:
        return f"S{self.season:02d}E{self.number:02d} — {self.title}"


@dataclass
class Show:
    """A TV show from TVMaze."""
    id: int
    name: str
    status: str  # "Running", "Ended", etc.
    premiered: Optional[str]
    genres: list[str] = field(default_factory=list)
    summary: Optional[str] = None
    image_url: Optional[str] = None


@dataclass
class Friend:
    """A friend watching a show."""
    name: str
    current_season: int = 1
    current_episode: int = 0  # 0 = hasn't started
    timezone: str = "UTC"

    @property
    def episode_key(self) -> str:
        return f"{self.current_season:02d}x{self.current_episode:02d}"


@dataclass
class WatchGroup:
    """A group watching a specific show together."""
    show_id: int
    show_name: str
    friends: list[Friend] = field(default_factory=list)

    def max_watched(self) -> tuple[int, int]:
        """Return the (season, episode) of the furthest-along friend."""
        if not self.friends:
            return (1, 0)
        best = max(self.friends, key=lambda f: (f.current_season, f.current_episode))
        return (best.current_season, best.current_episode)

    def min_watched(self) -> tuple[int, int]:
        """Return the (season, episode) of the least-along friend."""
        if not self.friends:
            return (1, 0)
        worst = min(self.friends, key=lambda f: (f.current_season, f.current_episode))
        return (worst.current_season, worst.current_episode)

    def spoiler_safe_episode(self) -> tuple[int, int]:
        """Return the episode that is safe for everyone (the least-watched friend)."""
        return self.min_watched()


@dataclass
class TimeSlot:
    """A suggested time slot for a group watch."""
    day: str  # e.g. "Monday"
    start_time: time
    end_time: time
    friends_available: list[str]  # which friends can make it
    episode: Optional[Episode] = None


@dataclass
class WatchPlan:
    """A complete watch plan for a group."""
    show_name: str
    episode: Episode
    participants: list[str]
    suggested_slots: list[TimeSlot] = field(default_factory=list)
    spoiler_warning: bool = False
