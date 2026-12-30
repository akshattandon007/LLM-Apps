"""Preference Agent — parses natural-language trip preferences into structured data."""

import re
from wanderplan.models import Preferences


class PreferenceAgent:
    """Extracts structured preferences from free-text user input."""

    INTEREST_KEYWORDS = {
        "sightseeing": ["sightseeing", "landmarks", "architecture", "historic", "monuments", "view"],
        "food": ["food", "restaurant", "eating", "cuisine", "dining", "gastronomy", "street food"],
        "nature": ["nature", "park", "garden", "outdoor", "hiking", "beach", "mountain", "lake"],
        "shopping": ["shopping", "markets", "mall", "boutique", "souvenir"],
        "culture": ["culture", "museum", "gallery", "art", "exhibition", "theatre", "music"],
        "nightlife": ["nightlife", "bar", "club", "pub", "evening", "party"],
        "adventure": ["adventure", "thrill", "extreme", "sport", "activity"],
        "relaxation": ["relax", "spa", "wellness", "chill", "leisure", "quiet"],
    }

    PACE_KEYWORDS = {
        "relaxed": ["relaxed", "slow", "leisurely", "easy", "gentle", "chill"],
        "moderate": ["moderate", "normal", "medium", "balanced", "casual"],
        "packed": ["packed", "busy", "fast", "intensive", "full", "max", "everything"],
    }

    TRANSPORT_KEYWORDS = {
        "walking": ["walk", "walking", "foot", "pedestrian"],
        "public_transit": ["transit", "bus", "train", "metro", "subway", "public transport"],
        "car": ["car", "drive", "driving", "uber", "taxi", "ride"],
    }

    def parse(self, text: str) -> Preferences:
        """Parse free-text trip description into a Preferences object."""
        lines = [l.strip() for l in text.strip().split("\n") if l.strip()]

        destination = self._extract_destination(lines, text)
        date = self._extract_date(lines, text)
        interests = self._extract_interests(text)
        pace = self._extract_pace(text)
        transport = self._extract_transport(text)
        budget = self._extract_budget(text)
        start_time, end_time = self._extract_time_range(text)

        return Preferences(
            destination=destination,
            date=date,
            interests=interests,
            pace=pace,
            transport=transport,
            budget=budget,
            start_time=start_time,
            end_time=end_time,
        )

    def _extract_destination(self, lines: list[str], text: str) -> str:
        """Try to find the destination from text patterns."""
        # Look for "in <City>" pattern
        match = re.search(r'\bin\s+([A-Z][a-zA-Z\s\-]+?)(?:\s+(?:on|for|with|\d|$))', text)
        if match:
            return match.group(1).strip()
        # Look for "<City> tomorrow" or "<City> next" or "<City> on <date>" or "<City> this weekend"
        match = re.search(
            r'^([A-Z][a-zA-Z\s\-]+?)(?:\s+(?:tomorrow|next|this|on\s+\d))',
            text.strip()
        )
        if match:
            return match.group(1).strip()
        # Look for "<City>," at the start
        match = re.match(r'^([A-Z][a-zA-Z\s\-]+?),', text.strip())
        if match:
            return match.group(1).strip()
        # First meaningful line that looks like a place
        for line in lines:
            line_clean = line.lstrip("-#* ")
            if line_clean and len(line_clean) > 2 and line_clean[0].isupper():
                return line_clean.split(",")[0].strip()
        return "Paris"  # sensible default

    def _extract_date(self, lines: list[str], text: str) -> str:
        """Extract a date in YYYY-MM-DD or natural language."""
        # Look for YYYY-MM-DD
        match = re.search(r'(\d{4}-\d{2}-\d{2})', text)
        if match:
            return match.group(1)

        # Look for "tomorrow" or "next <day>"
        from datetime import datetime, timedelta
        today = datetime.now()

        if re.search(r'\btomorrow\b', text, re.IGNORECASE):
            return (today + timedelta(days=1)).strftime("%Y-%m-%d")
        if re.search(r'\bnext\s+week\b', text, re.IGNORECASE):
            return (today + timedelta(days=7)).strftime("%Y-%m-%d")
        if re.search(r'\bthis\s+weekend\b', text, re.IGNORECASE):
            # Next Saturday
            days_ahead = 5 - today.weekday()  # Saturday=5
            if days_ahead <= 0:
                days_ahead += 7
            return (today + timedelta(days=days_ahead)).strftime("%Y-%m-%d")

        # Default: tomorrow
        return (today + timedelta(days=1)).strftime("%Y-%m-%d")

    def _extract_interests(self, text: str) -> list[str]:
        """Detect mentioned interests from keywords."""
        text_lower = text.lower()
        found = []
        for interest, keywords in self.INTEREST_KEYWORDS.items():
            for kw in keywords:
                if kw in text_lower:
                    found.append(interest)
                    break
        return found if found else ["sightseeing", "food"]

    def _extract_pace(self, text: str) -> str:
        """Detect preferred pace."""
        text_lower = text.lower()
        for pace, keywords in self.PACE_KEYWORDS.items():
            for kw in keywords:
                if kw in text_lower:
                    return pace
        return "moderate"

    def _extract_transport(self, text: str) -> str:
        """Detect preferred transport mode."""
        text_lower = text.lower()
        for mode, keywords in self.TRANSPORT_KEYWORDS.items():
            for kw in keywords:
                if kw in text_lower:
                    return mode
        return "walking"

    def _extract_budget(self, text: str) -> str | None:
        """Detect budget level."""
        text_lower = text.lower()
        if re.search(r'\b(budget|cheap|budget.friendly|low.cost|affordable)\b', text_lower):
            return "low"
        if re.search(r'\b(mid.range|moderate|medium)\b', text_lower):
            return "medium"
        if re.search(r'\b(luxury|premium|high.end|fancy|expensive)\b', text_lower):
            return "high"
        return None

    def _extract_time_range(self, text: str) -> tuple[str, str]:
        """Extract start and end times from patterns like 10am, 6pm, 09:00, 10:30am."""
        # Match times like: 10am, 6pm, 09:00, 10:30am, 10:30 AM
        times = re.findall(
            r'(\d{1,2})(?::(\d{2}))?\s*(am|pm|AM|PM)?',
            text
        )
        parsed_times = []
        for hour_str, min_str, ampm in times:
            hour = int(hour_str)
            minute = int(min_str) if min_str else 0
            if ampm:
                ampm = ampm.lower()
                if ampm == "pm" and hour < 12:
                    hour += 12
                elif ampm == "am" and hour == 12:
                    hour = 0
            parsed_times.append(f"{hour:02d}:{minute:02d}")

        start = "09:00"
        end = "20:00"
        if parsed_times:
            start = parsed_times[0]
            if len(parsed_times) > 1:
                end = parsed_times[-1]
        return start, end
