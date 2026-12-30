"""Tests for the Packing Agent."""

from wanderplan.agents.packing import PackingAgent
from wanderplan.models import Preferences, WeatherForecast, Itinerary, TimeSlot, PointOfInterest


def make_weather(temps=None):
    if temps is None:
        temps = [12.0] * 14
    hourly = []
    for i, t in enumerate(temps):
        hourly.append({
            "hour": f"{8+i:02d}:00",
            "temp_c": t,
            "condition": "Clear",
            "precip_pct": 5,
            "wind_kmh": 8.0,
            "is_wet": False,
        })
    return WeatherForecast(date="2026-01-15", hourly=hourly, summary="12°C", warnings=[])


def make_simple_itinerary():
    poi = PointOfInterest(name="Park", category="nature", lat=48.85, lon=2.35,
                          indoor=False, tags=["park"])
    slot = TimeSlot(start_time="10:00", end_time="11:00", poi=poi)
    return Itinerary(destination="Paris", date="2026-01-15", slots=[slot])


def test_cold_weather_packing():
    agent = PackingAgent()
    prefs = Preferences(destination="Paris", date="2026-01-15")
    weather = make_weather(temps=[2.0, 3.0, 4.0, 5.0, 3.0, 1.0, 0.0, 2.0,
                                  4.0, 3.0, 2.0, 1.0, 0.0, -1.0])
    itinerary = make_simple_itinerary()
    items = agent.generate(prefs, weather, itinerary)
    item_names = [i.item for i in items]
    assert "Jacket or warm coat" in item_names
    assert "Hat and gloves" in item_names


def test_hot_weather_packing():
    agent = PackingAgent()
    prefs = Preferences(destination="Barcelona", date="2026-07-15")
    weather = make_weather(temps=[28.0, 30.0, 32.0, 33.0, 31.0, 29.0, 27.0, 26.0,
                                  28.0, 30.0, 31.0, 30.0, 28.0, 26.0])
    itinerary = make_simple_itinerary()
    items = agent.generate(prefs, weather, itinerary)
    item_names = [i.item for i in items]
    assert "Sunscreen (SPF 30+)" in item_names
    assert "Water bottle" in item_names
    assert "Light clothing / t-shirts" in item_names


def test_no_duplicates():
    agent = PackingAgent()
    prefs = Preferences(destination="Paris", date="2026-01-15")
    weather = make_weather()
    itinerary = make_simple_itinerary()
    items = agent.generate(prefs, weather, itinerary)
    item_names = [i.item for i in items]
    assert len(item_names) == len(set(item_names)), "Duplicate items found!"


def test_walking_shoes_always():
    agent = PackingAgent()
    prefs = Preferences(destination="Paris", date="2026-01-15")
    weather = make_weather()
    itinerary = make_simple_itinerary()
    items = agent.generate(prefs, weather, itinerary)
    item_names = [i.item for i in items]
    assert "Comfortable walking shoes" in item_names
