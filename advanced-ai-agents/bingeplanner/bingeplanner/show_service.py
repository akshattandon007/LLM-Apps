"""TVMaze API service — zero-auth, free show/episode data."""

import json
import re
import urllib.error
import urllib.request

from .models import Episode, Show

API_BASE = "https://api.tvmaze.com"
TIMEOUT = 15


def _strip_html(text: str | None) -> str | None:
    """Remove HTML tags from TVMaze summary text."""
    if not text:
        return None
    clean = re.sub(r"<[^>]+>", "", text)
    clean = re.sub(r"\s+", " ", clean).strip()
    return clean or None


def _request(path: str) -> dict | list | None:
    """Make a GET request to TVMaze API."""
    url = f"{API_BASE}{path}"
    req = urllib.request.Request(url, headers={"User-Agent": "BingePlanner/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:  # nosec
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    except (urllib.error.URLError, json.JSONDecodeError, OSError) as e:
        raise RuntimeError(f"TVMaze API error: {e}") from e


def search_shows(query: str) -> list[Show]:
    """Search for shows by name. Returns up to 10 results."""
    import urllib.parse

    path = f"/search/shows?q={urllib.parse.quote(query)}"
    data = _request(path)
    if not data:
        return []
    results = []
    for item in data if isinstance(data, list) else []:
        s = item.get("show", item)
        results.append(
            Show(
                id=s["id"],
                name=s.get("name", "Unknown"),
                status=s.get("status", "Unknown"),
                premiered=s.get("premiered"),
                genres=s.get("genres", []),
                summary=_strip_html(s.get("summary")),
                image_url=s.get("image", {}).get("medium") if s.get("image") else None,
            )
        )
    return results


def get_show(show_id: int) -> Show | None:
    """Get a single show by TVMaze ID."""
    data = _request(f"/shows/{show_id}")
    if not data:
        return None
    return Show(
        id=data["id"],
        name=data.get("name", "Unknown"),
        status=data.get("status", "Unknown"),
        premiered=data.get("premiered"),
        genres=data.get("genres", []),
        summary=_strip_html(data.get("summary")),
        image_url=data.get("image", {}).get("medium") if data.get("image") else None,
    )


def get_episodes(show_id: int) -> list[Episode]:
    """Get all episodes for a show, ordered by season then number."""
    data = _request(f"/shows/{show_id}/episodes")
    if not data:
        return []
    episodes = []
    for ep in data if isinstance(data, list) else []:
        episodes.append(
            Episode(
                id=ep["id"],
                season=ep.get("season", 0),
                number=ep.get("number", 0),
                title=ep.get("name", "Untitled"),
                air_date=ep.get("airdate"),
                summary=_strip_html(ep.get("summary")),
                image_url=ep.get("image", {}).get("medium")
                if ep.get("image")
                else None,
            )
        )
    return episodes


def get_next_episode(show_id: int, season: int, episode: int) -> Episode | None:
    """Get the next episode after a given (season, episode)."""
    all_eps = get_episodes(show_id)
    found = False
    for ep in all_eps:
        if ep.season == season and ep.number == episode:
            found = True
            continue
        if found:
            return ep
    return None


def get_episodes_up_to(show_id: int, season: int, episode: int) -> list[Episode]:
    """Get all episodes up to and including the given point (for catching up)."""
    all_eps = get_episodes(show_id)
    result = []
    for ep in all_eps:
        result.append(ep)
        if ep.season == season and ep.number == episode:
            break
    return result
