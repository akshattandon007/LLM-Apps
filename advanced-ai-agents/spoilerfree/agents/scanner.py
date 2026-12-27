"""ScannerAgent — Analyzes text for potential spoiler content.

Responsibilities:
- Fetch show metadata from TVMaze API (episodes, cast)
- Build a spoiler database from user's watch progress
- Scan input text for character names, episode titles, plot keywords
- Return structured findings with severity estimates
"""

import json
import re
import urllib.parse
import urllib.request

# Re-export from tracker for convenience
from agents.tracker import TrackerAgent

# TVMaze API base URL
TVMAZE_SEARCH = "https://api.tvmaze.com/search/shows?q={}"
TVMAZE_EPISODES = "https://api.tvmaze.com/shows/{}/episodes"
TVMAZE_CAST = "https://api.tvmaze.com/shows/{}/cast"


class ScannerAgent:
    """Analyzes text for spoiler content against user's watch progress."""

    def __init__(self, tracker: TrackerAgent):
        self.tracker = tracker
        self._cache: dict = {}  # Simple in-memory cache for API responses

    # ── API Helpers ──────────────────────────────────────────────

    def _fetch_json(self, url: str) -> dict | None:
        """Fetch JSON from a URL with caching."""
        if url in self._cache:
            return self._cache[url]
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "SpoilerFree/1.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:  # nosec
                data = json.loads(resp.read().decode("utf-8"))
                self._cache[url] = data
                return data
        except (
            urllib.error.URLError,
            urllib.error.HTTPError,
            json.JSONDecodeError,
            OSError,
        ):
            return None

    def search_show(self, name: str) -> dict | None:
        """Search TVMaze for a show by name. Returns first match."""
        url = TVMAZE_SEARCH.format(urllib.parse.quote(name))
        data = self._fetch_json(url)
        if data and len(data) > 0:
            return data[0]["show"]
        return None

    def get_episodes(self, show_id: int) -> list[dict]:
        """Get all episodes for a show from TVMaze."""
        url = TVMAZE_EPISODES.format(show_id)
        data = self._fetch_json(url)
        return data if isinstance(data, list) else []

    def get_cast(self, show_id: int) -> list[dict]:
        """Get cast for a show from TVMaze."""
        url = TVMAZE_CAST.format(show_id)
        data = self._fetch_json(url)
        return data if isinstance(data, list) else []

    # ── Spoiler Database ─────────────────────────────────────────

    def build_spoiler_db(self) -> dict[str, dict]:
        """Build a spoiler database for all tracked shows.

        Returns:
            Dict mapping show key -> {
                "characters": [character names],
                "unwatched_episodes": [episode titles],
                "unwatched_summaries": [episode summaries stripped of HTML],
                "show_name": display name
            }

        """
        db = {}
        shows = self.tracker.get_all_shows()

        for key, show_info in shows.items():
            display_name = show_info.get("name", key)
            tv_data = self.search_show(display_name)
            if tv_data is None:
                # Can't find on TVMaze — skip but note it
                db[key] = {
                    "characters": [],
                    "unwatched_episodes": [],
                    "unwatched_summaries": [],
                    "show_name": display_name,
                    "found": False,
                }
                continue

            show_id = tv_data["id"]
            show_name = tv_data.get("name", display_name)

            # Fetch episodes and cast
            episodes = self.get_episodes(show_id)
            cast = self.get_cast(show_id)

            # Extract character names
            characters = []
            for member in cast:
                char = member.get("character", {})
                char_name = char.get("name", "")
                if char_name:
                    characters.append(char_name)
                person = member.get("person", {})
                person_name = person.get("name", "")
                if person_name:
                    characters.append(person_name)

            # Filter to unwatched episodes
            watched_eps = show_info.get("watched_episodes", {})
            unwatched_titles = []
            unwatched_summaries = []

            for ep in episodes:
                season = ep.get("season", 0)
                number = ep.get("number", 0)
                s_key = str(season)

                # Check if this episode is unwatched
                is_watched = False
                if s_key in watched_eps:
                    is_watched = number in watched_eps[s_key]

                if not is_watched:
                    title = ep.get("name", "")
                    if title:
                        unwatched_titles.append(title)
                    summary = ep.get("summary", "") or ""
                    # Strip HTML tags from summary
                    clean = re.sub(r"<[^>]+>", "", summary).strip()
                    if clean:
                        unwatched_summaries.append(clean)

            db[key] = {
                "characters": list(set(characters)),  # deduplicate
                "unwatched_episodes": unwatched_titles,
                "unwatched_summaries": unwatched_summaries,
                "show_name": show_name,
                "found": True,
            }

        return db

    # ── Text Scanning ────────────────────────────────────────────

    def scan(self, text: str, spoiler_db: dict[str, dict]) -> list[dict]:
        """Scan text for potential spoiler content.

        Args:
            text: The text to analyze.
            spoiler_db: Output from build_spoiler_db().

        Returns:
            List of finding dicts, each with:
                show: show name
                type: "character" | "episode_title" | "plot_summary" | "season_ref"
                match: the matched text
                severity: "major" | "mild"
                context: surrounding sentence

        """
        findings = []
        text_lower = text.lower()

        for db_entry in spoiler_db.values():
            show_name = db_entry["show_name"]
            found = db_entry.get("found", True)
            if not found:
                continue

            # Check for show name itself (mild — could be general discussion)
            # Only flag if it's a significant mention

            # ── Check for unwatched episode titles ──
            for title in db_entry["unwatched_episodes"]:
                if title.lower() in text_lower:
                    context = self._extract_context(text, title)
                    findings.append(
                        {
                            "show": show_name,
                            "type": "episode_title",
                            "match": title,
                            "severity": "major",
                            "context": context,
                        }
                    )

            # ── Check for character names ──
            for char in db_entry["characters"]:
                if char.lower() in text_lower:
                    # Check if character mention is near death/kill words → major
                    context = self._extract_context(text, char)
                    severity = self._assess_character_severity(
                        context, text_lower, char
                    )
                    findings.append(
                        {
                            "show": show_name,
                            "type": "character",
                            "match": char,
                            "severity": severity,
                            "context": context,
                        }
                    )

            # ── Check for plot summary fragments ──
            for summary in db_entry["unwatched_summaries"]:
                # Use key phrases (first 40 chars of summary)
                phrases = self._extract_key_phrases(summary)
                for phrase in phrases:
                    if phrase.lower() in text_lower and len(phrase) > 10:
                        context = self._extract_context(text, phrase)
                        findings.append(
                            {
                                "show": show_name,
                                "type": "plot_summary",
                                "match": phrase[:60],
                                "severity": "major",
                                "context": context,
                            }
                        )

        # Deduplicate findings (same show + same type + similar match)
        return self._deduplicate(findings)

    # ── Helpers ──────────────────────────────────────────────────

    def _extract_context(self, text: str, match: str, window: int = 80) -> str:
        """Extract the sentence or surrounding context around a match."""
        idx = text.lower().find(match.lower())
        if idx == -1:
            return ""

        start = max(0, idx - window)
        end = min(len(text), idx + len(match) + window)

        # Try to expand to sentence boundaries
        if start > 0:
            # Find previous sentence end
            prev_period = text.rfind(".", 0, idx)
            prev_newline = text.rfind("\n", 0, idx)
            start = max(
                prev_period + 1 if prev_period > start else start,
                prev_newline + 1 if prev_newline > start else start,
            )

        if end < len(text):
            next_period = text.find(".", idx + len(match))
            next_newline = text.find("\n", idx + len(match))
            end = min(
                next_period + 1 if next_period > end and next_period != -1 else end,
                next_newline if next_newline > end and next_newline != -1 else end,
            )

        return text[start:end].strip()

    def _assess_character_severity(
        self, context: str, text_lower: str, char: str
    ) -> str:
        """Assess if a character mention is major (death/kill context) or mild."""
        death_keywords = [
            "dies",
            "died",
            "dead",
            "death",
            "killed",
            "kills",
            "killing",
            "murder",
            "murdered",
            "murders",
            "fatal",
            "fate",
            "sacrifice",
            "betray",
            "betrayed",
            "betrayal",
            "poison",
            "stab",
            "shot",
        ]
        context_lower = context.lower()
        for kw in death_keywords:
            if kw in context_lower:
                return "major"
        return "mild"

    def _extract_key_phrases(self, summary: str, max_phrases: int = 4) -> list[str]:
        """Extract key phrases from a summary for matching.

        Returns short (20-40 char) overlapping fragments to catch partial
        references in user text.
        """
        sentences = re.split(r"[.!?]+", summary)
        phrases = []
        for s in sentences:
            s = s.strip()
            words = s.split()
            # Generate shorter overlapping phrases
            for i in range(0, len(words), 3):
                chunk = " ".join(words[i : i + 8])  # ~8 words = ~40-50 chars
                if 15 < len(chunk) < 65:
                    phrases.append(chunk)
                    if len(phrases) >= max_phrases:
                        return phrases
            # Fallback: take first 40 chars if no chunks were long enough
            if len(s) > 15 and not phrases:
                phrases.append(s[:40])
        return phrases

    def _deduplicate(self, findings: list[dict]) -> list[dict]:
        """Remove duplicate findings."""
        seen = set()
        unique = []
        for f in findings:
            key = (f["show"], f["type"], f["match"][:30])
            if key not in seen:
                seen.add(key)
                unique.append(f)
        return unique
