"""Tests for the Itinerary Agent."""

from wanderplan.agents.itinerary import ItineraryAgent
from wanderplan.models import Preferences, WeatherForecast, PointOfInterest


def make_prefs(**kwargs):
    defaults = dict(destination="Paris", date="2026-01-15",
                    interests=["sightseeing", "food"], pace="moderate",
                    transport="walking", start_time="09:00", end_time="20:00")
    defaults.update(kwargs)
    return Preferences(**defaults)


def make_weather():
    hourly = []
    for h in range(8, 22):
        hourly.append({
            "hour": f"{h:02d}:00",
            "temp_c": 12.0,
            "condition": "Clear sky",
            "precip_pct": 5,
            "wind_kmh": 8.0,
            "is_wet": False,
        })
    return WeatherForecast(date="2026-01-15", hourly=hourly,
                           summary="12°C", warnings=["No weather concerns"])


def make_poi(name, cat, indoor=False):
    return PointOfInterest(name=name, category=cat, lat=48.85, lon=2.35,
                           indoor=indoor, estimated_duration_min=60)


def test_empty_pois():
    agent = ItineraryAgent()
    prefs = make_prefs()
    weather = make_weather()
    itinerary = agent.build(prefs, weather, [])
    assert len(itinerary.slots) == 0


def test_basic_itinerary():
    agent = ItineraryAgent()
    prefs = make_prefs()
    weather = make_weather()
    pois = [
        make_poi("Eiffel Tower", "sightseeing"),
        make_poi("Louvre Museum", "culture", indoor=True),
        make_poi("Le Bon Café", "food", indoor=True),
    ]
    itinerary = agent.build(prefs, weather, pois)
    assert len(itinerary.slots) > 0
    assert itinerary.destination == "Paris"


def test_relaxed_pace():
    agent = ItineraryAgent()
    prefs = make_prefs(pace="relaxed")
    weather = make_weather()
    pois = [make_poi(f"POI {i}", "sightseeing") for i in range(10)]
    itinerary = agent.build(prefs, weather, pois)
    # Relaxed should have fewer slots than packed
    relaxed_count = len(itinerary.slots)

    prefs_packed = make_prefs(pace="packed")
    itinerary_packed = agent.build(prefs_packed, weather, pois)
    packed_count = len(itinerary_packed.slots)

    assert relaxed_count <= packed_count


def test_wet_weather_indoor_preference():
    agent = ItineraryAgent()
    prefs = make_prefs()
    weather = make_weather()
    # Make midday hours wet
    for h in weather.hourly:
        hour_num = int(h["hour"].split(":")[0])
        if 12 <= hour_num <= 15:
            h["is_wet"] = True
            h["condition"] = "Rain"
            h["precip_pct"] = 80

    outdoor_poi = make_poi("Park", "nature", indoor=False)
    indoor_poi = make_poi("Museum", "culture", indoor=True)
    pois = [outdoor_poi, indoor_poi]

    itinerary = agent.build(prefs, weather, pois)
    # At least one indoor slot should exist
    indoor_slots = [s for s in itinerary.slots if s.poi.indoor]
    assert len(indoor_slots) > 0


def test_time_slot_format():
    agent = ItineraryAgent()
    prefs = make_prefs()
    weather = make_weather()
    pois = [make_poi("Test Place", "sightseeing")]
    itinerary = agent.build(prefs, weather, pois)
    for slot in itinerary.slots:
        assert ":" in slot.start_time
        assert ":" in slot.end_time


def test_min_to_time():
    agent = ItineraryAgent()
    assert agent._min_to_time(0) == "00:00"
    assert agent._min_to_time(540) == "09:00"
    assert agent._min_to_time(720) == "12:00"
    assert agent._min_to_time(130) == "02:10"
