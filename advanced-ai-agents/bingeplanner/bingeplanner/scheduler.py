"""Scheduling logic for finding common watch times.

This is a simplified scheduler — it works with user-provided
availability rather than calendar API integration (which would
require OAuth). Users specify their free evenings, and the
scheduler finds overlaps.
"""

from datetime import time

from .models import Episode, TimeSlot

# Default weekday names
WEEKDAYS = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]

# Common free evening slots (users pick from these)
DEFAULT_EVENING_SLOTS = [
    ("18:00", "19:00"),
    ("19:00", "20:00"),
    ("20:00", "21:00"),
    ("21:00", "22:00"),
    ("22:00", "23:00"),
]


def parse_time(t_str: str) -> time:
    """Parse 'HH:MM' string to time object."""
    parts = t_str.split(":")
    return time(int(parts[0]), int(parts[1]))


def find_overlapping_slots(
    availability: dict[str, list[tuple[str, str]]],
    episode_duration_minutes: int = 45,
) -> list[TimeSlot]:
    """Find time slots where all friends are available.

    Args:
        availability: Map of friend_name -> list of (day, start, end) tuples
                      e.g. {"Alice": [("Monday", "20:00", "22:00"), ...]}
        episode_duration_minutes: How long the slot needs to be.

    Returns:
        List of TimeSlot objects sorted by number of available friends (desc).

    """
    # Count friends per day/time
    day_slots: dict[str, dict[str, list[str]]] = {}
    # day -> start_time -> list of friends

    for friend_name, slots in availability.items():
        for slot in slots:
            day, start_str, _end_str = slot
            if day not in day_slots:
                day_slots[day] = {}
            # Use start time as key for the slot
            if start_str not in day_slots[day]:
                day_slots[day][start_str] = []
            day_slots[day][start_str].append(friend_name)

    results = []
    set(availability.keys())

    for day, start_slots in day_slots.items():
        for start_str, friends in start_slots.items():
            start = parse_time(start_str)
            # Estimate end time from duration
            end_hour = start.hour + (episode_duration_minutes // 60)
            end_min = start.minute + (episode_duration_minutes % 60)
            if end_min >= 60:
                end_hour += 1
                end_min -= 60
            end = time(min(end_hour, 23), end_min)

            slot = TimeSlot(
                day=day,
                start_time=start,
                end_time=end,
                friends_available=sorted(friends),
            )
            results.append(slot)

    # Sort: slots with more friends first, then by day order
    results.sort(
        key=lambda s: (
            -len(s.friends_available),
            WEEKDAYS.index(s.day) if s.day in WEEKDAYS else 99,
        )
    )
    return results


def suggest_slots_for_group(
    friend_names: list[str],
    availability: dict[str, list[tuple[str, str]]],
    episode: Episode | None = None,
) -> list[TimeSlot]:
    """Suggest watch slots for a group based on availability."""
    slots = find_overlapping_slots(availability)
    # Attach episode to each slot
    if episode:
        for s in slots:
            s.episode = episode
    return slots
