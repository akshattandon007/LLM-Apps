"""Shared data models for wanderplan agents."""

from dataclasses import dataclass, field
from typing import Optional
from datetime import time


@dataclass
class Preferences:
    """User's trip preferences."""
    destination: str
    date: str  # YYYY-MM-DD
    interests: list[str] = field(default_factory=lambda: ["sightseeing", "food", "nature"])
    pace: str = "moderate"  # relaxed, moderate, packed
    transport: str = "walking"  # walking, public_transit, car
    budget: Optional[str] = None  # low, medium, high
    start_time: str = "09:00"
    end_time: str = "20:00"


@dataclass
class WeatherForecast:
    """Hourly weather for the trip day."""
    date: str
    hourly: list[dict] = field(default_factory=list)  # [{hour, temp, condition, precipitation, wind}]
    summary: str = ""
    warnings: list[str] = field(default_factory=list)


@dataclass
class PointOfInterest:
    """A place to visit."""
    name: str
    category: str  # attraction, museum, park, restaurant, cafe, shop, landmark
    lat: float
    lon: float
    address: str = ""
    description: str = ""
    rating: Optional[float] = None
    opening_hours: str = ""
    estimated_duration_min: int = 60
    tags: list[str] = field(default_factory=list)
    indoor: bool = False  # whether it's weather-dependent


@dataclass
class TimeSlot:
    """A scheduled activity in the itinerary."""
    start_time: str  # HH:MM
    end_time: str
    poi: PointOfInterest
    note: str = ""


@dataclass
class Itinerary:
    """Complete day itinerary."""
    destination: str
    date: str
    slots: list[TimeSlot] = field(default_factory=list)
    total_cost_estimate: str = "N/A"
    weather_notes: list[str] = field(default_factory=list)


@dataclass
class PackingItem:
    """An item to pack."""
    item: str
    category: str  # clothing, essential, activity, weather
    quantity: int = 1
    note: str = ""


@dataclass
class TripPlan:
    """Complete trip plan output."""
    preferences: Preferences
    weather: WeatherForecast
    itinerary: Itinerary
    packing_list: list[PackingItem] = field(default_factory=list)
