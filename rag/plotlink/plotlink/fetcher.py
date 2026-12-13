"""TVmaze API client — fetch shows and episodes.

TVmaze API is free, requires no authentication.
Rate limit: 20 requests per 10 seconds (we stay well under that).
"""

import json
import time
import urllib.parse
import urllib.request
import urllib.error
from typing import Optional

from .models import Show, Episode

BASE_URL = "https://api.tvmaze.com"
_USER_AGENT = "PlotLink/1.0 (RAG TV episode finder)"
_CACHE: dict[str, tuple[float, list]] = {}  # simple in-memory cache, 5 min TTL
_CACHE_TTL = 300

# Rate limiting — one request per 0.3s = ~3/s, well under 20/10s limit
_last_request = 0.0


def _rate_limit():
    global _last_request
    now = time.time()
    if now - _last_request < 0.3:
        time.sleep(0.3 - (now - _last_request))
    _last_request = time.time()


def _fetch(url: str) -> Optional[dict | list]:
    """Fetch JSON from TVmaze with rate limiting and caching."""
    cache_key = url
    now = time.time()
    if cache_key in _CACHE:
        ts, data = _CACHE[cache_key]
        if now - ts < _CACHE_TTL:
            return data

    _rate_limit()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode())
            _CACHE[cache_key] = (time.time(), data)
            return data
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    except urllib.error.URLError as e:
        print(f"[!] Network error fetching {url}: {e.reason}")
        return None


def search_shows(query: str) -> list[Show]:
    """Search for shows by name. Returns up to 10 matches."""
    url = f"{BASE_URL}/search/shows?q={urllib.parse.quote(query)}"
    data = _fetch(url)
    if not data:
        return []
    results = []
    for item in data:
        s = item.get("show", item)
        show = Show(
            id=s.get("id", 0),
            name=s.get("name", "Unknown"),
            summary=_strip_html(s.get("summary") or ""),
            premiered=s.get("premiered"),
            status=s.get("status"),
            genres=s.get("genres", []),
        )
        results.append(show)
    return results


def get_episodes(show_id: int, show_name: str) -> list[Episode]:
    """Fetch all episodes for a show. Returns Episode objects."""
    url = f"{BASE_URL}/shows/{show_id}/episodes"
    data = _fetch(url)
    if not data:
        return []
    episodes = []
    for ep in data:
        # Only regular episodes (skip specials without season/number)
        season = ep.get("season")
        number = ep.get("number")
        if season is None or number is None:
            continue
        episode = Episode(
            id=ep.get("id", 0),
            show_name=show_name,
            show_id=show_id,
            season=season,
            number=number,
            name=ep.get("name", f"Episode {number}"),
            summary=_strip_html(ep.get("summary") or "No summary available."),
            air_date=ep.get("airdate"),
            runtime=ep.get("runtime"),
        )
        episodes.append(episode)
    return episodes


def get_show_by_id(show_id: int) -> Optional[Show]:
    """Fetch a single show by its TVmaze ID."""
    url = f"{BASE_URL}/shows/{show_id}"
    data = _fetch(url)
    if not data:
        return None
    return Show(
        id=data.get("id", 0),
        name=data.get("name", "Unknown"),
        summary=_strip_html(data.get("summary", "")),
        premiered=data.get("premiered"),
        status=data.get("status"),
        genres=data.get("genres", []),
    )


def _strip_html(text: str) -> str:
    """Remove HTML tags from TVmaze summary text."""
    if not text:
        return ""
    import re
    clean = re.sub(r"<[^>]+>", "", text)
    # Decode common entities
    clean = clean.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    clean = clean.replace("&quot;", '"').replace("&#39;", "'")
    return clean.strip()


