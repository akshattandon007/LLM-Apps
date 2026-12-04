"""Data models for What2Wear."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class WeatherData:
    """Current weather conditions from Open-Meteo."""
    temperature_c: float
    apparent_temperature_c: float
    humidity_pct: float
    precipitation_mm: float
    weather_code: int
    cloud_cover_pct: float
    wind_speed_kmh: float
    uv_index: float
    is_rain: bool = False
    is_snow: bool = False
    is_precipitation: bool = False
    location_name: str = "Unknown"
    source: str = "live"


@dataclass
class OutfitSuggestion:
    """A complete outfit recommendation."""
    top: str = ""
    bottom: str = ""
    footwear: str = ""
    outerwear: str = ""
    accessories: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    weather_summary: str = ""


@dataclass
class GeocodingResult:
    """Geocoding lookup result."""
    name: str
    latitude: float
    longitude: float
    country: str = ""
    admin1: str = ""  # State/province/region
