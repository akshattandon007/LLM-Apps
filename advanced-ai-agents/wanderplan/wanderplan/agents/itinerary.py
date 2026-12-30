"""Itinerary Agent — schedules POIs into a realistic day itinerary."""

from math import cos, radians
from wanderplan.models import Preferences, WeatherForecast, PointOfInterest, TimeSlot, Itinerary


class ItineraryAgent:
    """Builds an optimized day itinerary from preferences, weather, and POIs."""

    # Average walking speed: 5 km/h → 1 km in 12 min
    WALKING_SPEED_KMPH = 5.0
    # Public transit speed estimate
    TRANSIT_SPEED_KMPH = 20.0
    # Buffer between activities (travel + transition time)
    BUFFER_MIN = 10

    def build(
        self,
        prefs: Preferences,
        weather: WeatherForecast,
        pois: list[PointOfInterest],
    ) -> Itinerary:
        """Build an itinerary accounting for weather and preferences."""
        itinerary = Itinerary(
            destination=prefs.destination,
            date=prefs.date,
            weather_notes=weather.warnings.copy(),
        )

        if not pois:
            itinerary.weather_notes.append("No POIs found — try a broader search.")
            return itinerary

        start_h, start_m = map(int, prefs.start_time.split(":"))
        end_h, end_m = map(int, prefs.end_time.split(":"))
        total_minutes = (end_h * 60 + end_m) - (start_h * 60 + start_m)

        if total_minutes <= 0:
            total_minutes = 660  # default 11 hours

        # Classify weather windows
        wet_hours = set()
        for h in weather.hourly:
            if h["is_wet"] or h["precip_pct"] > 50:
                try:
                    hour_num = int(h["hour"].split(":")[0])
                    wet_hours.add(hour_num)
                except (ValueError, IndexError):
                    pass

        # Sort POIs: indoor ones during wet hours, outdoor in dry
        indoor_pois = [p for p in pois if p.indoor]
        outdoor_pois = [p for p in pois if not p.indoor]

        # Strategy: place outdoor POIs in dry windows, indoor in wet
        slots: list[TimeSlot] = []
        current_min = start_h * 60 + start_m

        # Morning (first 3 hours) — start with a highlight outdoor if weather permits
        morning_end = current_min + 180
        morning_wet = any(
            h in wet_hours for h in range(start_h, start_h + 3)
        )

        if morning_wet and indoor_pois:
            # Start with an indoor attraction
            poi = indoor_pois.pop(0)
            duration = min(poi.estimated_duration_min, 120)
            slot_end = current_min + duration
            slots.append(self._make_slot(current_min, slot_end, poi))
            current_min = slot_end + self.BUFFER_MIN
        elif outdoor_pois:
            poi = outdoor_pois.pop(0)
            duration = min(poi.estimated_duration_min, 120)
            slot_end = current_min + duration
            slots.append(self._make_slot(current_min, slot_end, poi))
            current_min = slot_end + self.BUFFER_MIN

        # Mid-day — lunch (around 12:30)
        lunch_target = 12 * 60 + 30
        if current_min < lunch_target - 30:
            # Add another activity before lunch
            poi = self._pick_next(outdoor_pois, indoor_pois, current_min, wet_hours)
            if poi:
                duration = min(poi.estimated_duration_min, 90)
                slot_end = current_min + duration
                slots.append(self._make_slot(current_min, slot_end, poi))
                current_min = slot_end + self.BUFFER_MIN

        # Lunch
        lunch_poi = self._find_restaurant(pois)
        if lunch_poi:
            lunch_start = max(current_min, lunch_target)
            lunch_end = lunch_start + 60
            slots.append(
                TimeSlot(
                    start_time=self._min_to_time(lunch_start),
                    end_time=self._min_to_time(lunch_end),
                    poi=lunch_poi,
                    note="Lunch break",
                )
            )
            current_min = lunch_end + self.BUFFER_MIN
        else:
            current_min = max(current_min, lunch_target)

        # Afternoon — 2-3 activities based on pace
        afternoon_end = min(current_min + 300, end_h * 60 + end_m - 60)

        pace_multiplier = {"relaxed": 0.5, "moderate": 1.0, "packed": 1.5}
        max_afternoon_slots = max(1, int(pace_multiplier.get(prefs.pace, 1.0) * 3))

        for _ in range(max_afternoon_slots):
            if current_min >= afternoon_end:
                break

            poi = self._pick_next(outdoor_pois, indoor_pois, current_min, wet_hours)
            if not poi:
                break

            duration = min(poi.estimated_duration_min, 120)
            slot_end = current_min + duration
            if slot_end > afternoon_end:
                duration = afternoon_end - current_min
                slot_end = afternoon_end
            if duration < 30:
                break

            slots.append(self._make_slot(current_min, slot_end, poi))
            current_min = slot_end + self.BUFFER_MIN

        # Evening — dinner / evening activity
        evening_start = max(current_min, 18 * 60)
        if evening_start < end_h * 60 + end_m - 60:
            evening_poi = self._find_dinner(pois)
            if not evening_poi and outdoor_pois:
                evening_poi = outdoor_pois.pop(0)
            if not evening_poi and indoor_pois:
                evening_poi = indoor_pois.pop(0)

            if evening_poi:
                dinner_end = evening_start + 90
                slots.append(
                    TimeSlot(
                        start_time=self._min_to_time(evening_start),
                        end_time=self._min_to_time(min(dinner_end, end_h * 60 + end_m)),
                        poi=evening_poi,
                        note="Evening activity" if "restaurant" not in evening_poi.category.lower() and "food" not in evening_poi.category.lower() else "Dinner",
                    )
                )

        itinerary.slots = slots
        return itinerary

    def _pick_next(
        self,
        outdoor: list[PointOfInterest],
        indoor: list[PointOfInterest],
        current_min: int,
        wet_hours: set,
    ) -> PointOfInterest | None:
        """Pick the next POI, preferring indoor during wet hours."""
        current_hour = current_min // 60
        if current_hour in wet_hours and indoor:
            return indoor.pop(0)
        if outdoor:
            return outdoor.pop(0)
        if indoor:
            return indoor.pop(0)
        return None

    def _find_restaurant(self, pois: list[PointOfInterest]) -> PointOfInterest | None:
        """Find a food-related POI for lunch."""
        for p in pois:
            if p.category.lower() in ("food", "restaurant", "cafe"):
                return p
        return None

    def _find_dinner(self, pois: list[PointOfInterest]) -> PointOfInterest | None:
        """Find a suitable dinner POI."""
        for p in pois:
            if p.category.lower() == "restaurant":
                return p
        for p in pois:
            if p.category.lower() in ("food", "cafe"):
                return p
        return None

    def _make_slot(
        self, start_min: int, end_min: int, poi: PointOfInterest
    ) -> TimeSlot:
        """Create a time slot from minute-based times."""
        return TimeSlot(
            start_time=self._min_to_time(start_min),
            end_time=self._min_to_time(end_min),
            poi=poi,
        )

    def _min_to_time(self, minutes: int) -> str:
        """Convert minutes since midnight to HH:MM string."""
        h = minutes // 60
        m = minutes % 60
        return f"{h:02d}:{m:02d}"
