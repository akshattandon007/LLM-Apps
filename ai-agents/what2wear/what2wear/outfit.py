"""High-level outfit service — geocode → weather → outfit suggestion."""

from .models import OutfitSuggestion, WeatherData
from .rules import generate_outfit
from .weather import geocode, fetch_weather, weather_description


def get_outfit_for_location(location_name: str) -> dict:
    """Get a full outfit suggestion for a city name.

    Orchestrates: geocode → fetch weather → generate outfit → return dict.
    """
    # Step 1: Geocode the location
    geo = geocode(location_name)
    if geo is None:
        raise RuntimeError(
            f"Could not find location '{location_name}'. "
            "Try a larger city or check the spelling."
        )

    # Step 2: Fetch current weather
    weather = fetch_weather(geo.latitude, geo.longitude)
    weather.location_name = geo.name

    # Step 3: Generate outfit
    outfit = generate_outfit(weather)

    # Step 4: Build the weather summary
    desc = weather_description(weather.weather_code)
    feels = weather.apparent_temperature_c
    location_str = f"{geo.name}, {geo.admin1}" if geo.admin1 else geo.name

    return {
        "location": location_str,
        "temperature_c": weather.temperature_c,
        "feels_like_c": feels,
        "conditions": desc,
        "weather_summary": (
            f"{location_str} — {desc}, "
            f"{weather.temperature_c:.0f}°C (feels like {feels:.0f}°C), "
            f"humidity {weather.humidity_pct:.0f}%, "
            f"wind {weather.wind_speed_kmh:.0f} km/h, "
            f"UV {weather.uv_index}"
        ),
        "top": outfit.top,
        "bottom": outfit.bottom,
        "footwear": outfit.footwear,
        "outerwear": outfit.outerwear,
        "accessories": outfit.accessories,
        "notes": outfit.notes,
        "source": "live",
    }
