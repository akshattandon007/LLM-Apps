"""Coordinator — orchestrates the multi-agent pipeline for trip planning."""

import time
from wanderplan.models import TripPlan
from wanderplan.agents.preference import PreferenceAgent
from wanderplan.agents.weather import WeatherAgent
from wanderplan.agents.poi import POIAgent
from wanderplan.agents.itinerary import ItineraryAgent
from wanderplan.agents.packing import PackingAgent


class TripCoordinator:
    """Orchestrates all agents in sequence: preference → weather → POI → itinerary → packing."""

    def __init__(self):
        self.preference_agent = PreferenceAgent()
        self.weather_agent = WeatherAgent()
        self.poi_agent = POIAgent()
        self.itinerary_agent = ItineraryAgent()
        self.packing_agent = PackingAgent()

    def plan(self, user_input: str) -> TripPlan:
        """Run the full multi-agent pipeline."""
        print("=" * 60)
        print("  🌍 WANDERPLAN — Multi-Agent Day Trip Planner")
        print("=" * 60)

        # --- Agent 1: Preference Agent ---
        print("\n🧠 [Agent 1] Preference Agent — parsing your request...")
        prefs = self.preference_agent.parse(user_input)
        print(f"   Destination: {prefs.destination}")
        print(f"   Date:        {prefs.date}")
        print(f"   Interests:   {', '.join(prefs.interests)}")
        print(f"   Pace:        {prefs.pace}")
        print(f"   Transport:   {prefs.transport}")
        print(f"   Time window: {prefs.start_time} – {prefs.end_time}")
        time.sleep(0.5)

        # --- Agent 2: Weather Agent ---
        print(f"\n🌤️  [Agent 2] Weather Agent — checking forecast for {prefs.destination}...")
        coords = self.poi_agent.geocode(prefs.destination)
        if coords:
            print(f"   📍 Geocoded: {coords[0]:.4f}, {coords[1]:.4f}")
            weather = self.weather_agent.fetch(coords[0], coords[1], prefs.date)
            print(f"   🌡️  {weather.summary}")
            for w in weather.warnings[:3]:
                print(f"   ⚠  {w}")
        else:
            print("   ⚠  Could not geocode destination — weather unavailable")
            weather = self.weather_agent.fetch(48.8566, 2.3522, prefs.date)  # Paris fallback
        time.sleep(0.5)

        # --- Agent 3: POI Agent ---
        print(f"\n📍 [Agent 3] POI Agent — finding things to do in {prefs.destination}...")
        if coords:
            pois = self.poi_agent.find_pois(coords[0], coords[1], prefs.interests)
        else:
            pois = self.poi_agent.find_pois(48.8566, 2.3522, prefs.interests)
        print(f"   Found {len(pois)} points of interest")
        if pois:
            for p in pois[:5]:
                indoor_label = "🏠" if p.indoor else "🌳"
                print(f"   {indoor_label} {p.name} ({p.category})")
        time.sleep(0.5)

        # --- Agent 4: Itinerary Agent ---
        print(f"\n📋 [Agent 4] Itinerary Agent — building your day schedule...")
        itinerary = self.itinerary_agent.build(prefs, weather, pois)
        print(f"   Created {len(itinerary.slots)} time slots")
        for slot in itinerary.slots:
            note = f" — {slot.note}" if slot.note else ""
            indoor_label = "🏠" if slot.poi.indoor else "🌳"
            print(f"   {slot.start_time}–{slot.end_time}  {indoor_label} {slot.poi.name}{note}")
        time.sleep(0.5)

        # --- Agent 5: Packing Agent ---
        print(f"\n🎒 [Agent 5] Packing Agent — generating packing checklist...")
        packing = self.packing_agent.generate(prefs, weather, itinerary)
        print(f"   {len(packing)} items suggested")
        time.sleep(0.3)

        # --- Done ---
        print(f"\n{'=' * 60}")
        print(f"  ✅ Trip plan ready for {prefs.destination} on {prefs.date}!")
        print(f"{'=' * 60}")

        return TripPlan(
            preferences=prefs,
            weather=weather,
            itinerary=itinerary,
            packing_list=packing,
        )
