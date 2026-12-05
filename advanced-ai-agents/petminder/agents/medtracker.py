"""MedTracker Agent — builds medication calendars and dosing schedules."""

import json
import os
from datetime import datetime, timedelta
from typing import Optional


class MedTrackerAgent:
    """Manages pet medication schedules and generates reminders."""

    def __init__(self):
        self._load_template_data()

    def _load_template_data(self):
        data_path = os.path.join(os.path.dirname(__file__), "..", "data", "medication_template.json")
        with open(data_path) as f:
            self.templates = json.load(f)

    def get_example_medications(self) -> list:
        return [m["medication"] for m in self.templates["example_entries"]]

    def suggest_medication_info(self, medication_name: str) -> Optional[dict]:
        """Look up a known medication by name (case-insensitive partial match)."""
        name_lower = medication_name.lower()
        for entry in self.templates["example_entries"]:
            if name_lower in entry["medication"].lower():
                return dict(entry)
        return None

    def build_schedule(self, medication: str, frequency: str,
                       start_date: Optional[str] = None,
                       duration_days: int = 30) -> dict:
        """Generate a medication schedule."""
        if start_date:
            start = datetime.strptime(start_date, "%Y-%m-%d")
        else:
            start = datetime.now()

        schedule = []
        freq_map = {
            "daily": timedelta(days=1),
            "twice daily": timedelta(hours=12),
            "weekly": timedelta(days=7),
            "monthly": timedelta(days=30),
            "every 3 months": timedelta(days=90),
        }

        if frequency in freq_map:
            delta = freq_map[frequency]
            # Calculate number of doses based on duration and frequency
            if frequency == "daily":
                max_doses = duration_days
            elif frequency == "twice daily":
                max_doses = duration_days * 2
            elif frequency == "weekly":
                max_doses = max(1, duration_days // 7)
            elif frequency == "monthly":
                max_doses = max(1, duration_days // 30)
            elif frequency == "every 3 months":
                max_doses = max(1, duration_days // 90)
            else:
                max_doses = duration_days
            max_doses = min(max_doses, 120)  # safety cap

            current = start
            for _ in range(max_doses):
                schedule.append(current.strftime("%Y-%m-%d %H:%M"))
                current += delta

            # For twice daily, add second dose per day
            if frequency == "twice daily":
                # Second doses already added by loop (every 12h)
                pass
        elif frequency == "as needed":
            schedule = ["As needed — no fixed schedule. Track doses manually."]

        return {
            "medication": medication,
            "frequency": frequency,
            "start_date": start.strftime("%Y-%m-%d"),
            "duration_days": duration_days,
            "schedule": sorted(set(schedule)),
            "dose_count": len(schedule)
        }

    def check_refill_needed(self, medication_name: str,
                            doses_remaining: int) -> str:
        """Check if a refill is needed based on remaining doses."""
        if doses_remaining <= 0:
            return f"⚠️ CRITICAL: {medication_name} is OUT OF STOCK. Refill immediately!"
        elif doses_remaining <= 3:
            return f"⚠️ {medication_name} — only {doses_remaining} doses left. Order refill soon."
        elif doses_remaining <= 7:
            return f"ℹ️ {medication_name} — {doses_remaining} doses remaining. Consider ordering refill."
        else:
            return f"✅ {medication_name} — {doses_remaining} doses remaining. Stock is healthy."