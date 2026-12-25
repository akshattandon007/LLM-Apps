"""Multi-agent coordinator — orchestrates show data, friend progress, and scheduling.

The coordinator acts as the central agent that:
1. Fetches show/episode data from TVMaze
2. Reads/writes friend progress from local storage
3. Identifies the next unwatched episode for each friend
4. Finds the common next episode for the group (safe zone)
5. Generates recaps for anyone behind
6. Suggests watch slots based on availability
"""

from typing import Optional

from .models import Show, Episode, Friend, WatchGroup, WatchPlan, TimeSlot
from . import show_service
from . import tracker
from . import recap as recap_module
from . import scheduler


class BingeCoordinator:
    """Central coordinator agent for BingePlanner."""

    def search_show(self, query: str) -> list[Show]:
        """Search for a show by name."""
        return show_service.search_shows(query)

    def get_show_info(self, show_id: int) -> Optional[Show]:
        """Get detailed show info."""
        return show_service.get_show(show_id)

    def get_episodes(self, show_id: int) -> list[Episode]:
        """Get all episodes for a show."""
        return show_service.get_episodes(show_id)

    def get_group(self, show_name: str) -> Optional[WatchGroup]:
        """Get a watch group by show name."""
        return tracker.find_group(show_name)

    def create_group(self, show_id: int, show_name: str) -> WatchGroup:
        """Create a new watch group."""
        return tracker.create_group(show_id, show_name)

    def add_friend_to_group(self, show_name: str, friend_name: str,
                            season: int = 1, episode: int = 0) -> Optional[WatchGroup]:
        """Add a friend to a group."""
        return tracker.add_friend(show_name, friend_name, season, episode)

    def remove_friend_from_group(self, show_name: str, friend_name: str) -> bool:
        """Remove a friend from a group."""
        return tracker.remove_friend(show_name, friend_name)

    def update_progress(self, show_name: str, friend_name: str,
                        season: int, episode: int) -> bool:
        """Update a friend's watch progress."""
        return tracker.update_progress(show_name, friend_name, season, episode)

    def list_groups(self) -> list[WatchGroup]:
        """List all watch groups."""
        return tracker.list_groups()

    def delete_group(self, show_name: str) -> bool:
        """Delete a watch group."""
        return tracker.delete_group(show_name)

    def get_next_group_episode(self, group: WatchGroup) -> Optional[Episode]:
        """Get the next episode the group should watch together.

        The safe episode is the one AFTER the least-watched friend's current
        position. This ensures no one gets spoiled.
        """
        min_s, min_ep = group.min_watched()
        # If the least-watched friend hasn't started (episode=0), start at S01E01
        if min_ep == 0 and min_s == 1:
            next_ep = show_service.get_next_episode(group.show_id, 0, 0)
        else:
            next_ep = show_service.get_next_episode(group.show_id, min_s, min_ep)
        return next_ep

    def generate_plan(self, show_name: str,
                      availability: Optional[dict[str, list[tuple[str, str]]]] = None) -> Optional[WatchPlan]:
        """Generate a complete watch plan for a group.

        Args:
            show_name: The show name to plan for.
            availability: Optional dict of friend_name -> list of (day, start, end) slots.
        Returns:
            A WatchPlan or None if the group doesn't exist.
        """
        group = tracker.find_group(show_name)
        if not group:
            return None

        if not group.friends:
            return WatchPlan(
                show_name=group.show_name,
                episode=None,
                participants=[],
                spoiler_warning=False,
            )

        next_ep = self.get_next_group_episode(group)
        if not next_ep:
            return WatchPlan(
                show_name=group.show_name,
                episode=None,
                participants=[f.name for f in group.friends],
                spoiler_warning=False,
            )

        plan = WatchPlan(
            show_name=group.show_name,
            episode=next_ep,
            participants=[f.name for f in group.friends],
            spoiler_warning=False,
        )

        # If availability was provided, suggest time slots
        if availability:
            friend_names = [f.name for f in group.friends]
            plan.suggested_slots = scheduler.suggest_slots_for_group(
                friend_names, availability, next_ep
            )

        return plan

    def get_recap_for_friend(self, show_name: str, friend_name: str) -> Optional[str]:
        """Generate a spoiler-safe recap for a friend to catch up.

        Only covers episodes up to and including what they've watched.
        """
        group = tracker.find_group(show_name)
        if not group:
            return None

        friend = None
        for f in group.friends:
            if f.name.lower() == friend_name.lower():
                friend = f
                break

        if not friend:
            return f"Friend '{friend_name}' not found in group '{show_name}'."

        if friend.current_episode == 0 and friend.current_season == 1:
            return f"{friend.name} hasn't started watching yet! The journey begins..."

        # Get all episodes up to their current position
        episodes = show_service.get_episodes_up_to(
            group.show_id, friend.current_season, friend.current_episode
        )

        last_ep = episodes[-1] if episodes else None
        return recap_module.generate_recap(episodes, last_ep)

    def check_spoiler_risk(self, show_name: str, social_media_day: str = "Monday") -> str:
        """Check if anyone in the group is at risk of spoilers.

        Alerts if one friend is N+ episodes ahead of another.
        """
        group = tracker.find_group(show_name)
        if not group:
            return "Group not found."

        if len(group.friends) < 2:
            return "Add more friends to check spoiler risk!"

        max_f = max(group.friends, key=lambda f: (f.current_season, f.current_episode))
        min_f = min(group.friends, key=lambda f: (f.current_season, f.current_episode))

        # Estimate total episodes: assume ~10 episodes per season as baseline
        # This gives a reasonable gap estimate without an API call
        max_total = (max_f.current_season - 1) * 10 + max_f.current_episode
        min_total = (min_f.current_season - 1) * 10 + min_f.current_episode
        gap = max_total - min_total

        if gap == 0:
            return "🎉 Everyone is caught up! No spoiler risk."
        elif gap <= 2:
            return f"⚠️ Mild gap: {max_f.name} is {gap} episode(s) ahead of {min_f.name}. Be careful on {social_media_day}."
        elif gap <= 5:
            return f"🔴 Spoiler risk! {max_f.name} is {gap} episodes ahead of {min_f.name}. Avoid show talk on {social_media_day}."
        else:
            return f"🚨 HIGH SPOILER RISK! {max_f.name} is {gap} episodes ahead of {min_f.name}. Suggest a catch-up session before {social_media_day}."
