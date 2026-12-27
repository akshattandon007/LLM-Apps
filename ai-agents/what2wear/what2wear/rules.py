"""Outfit rules engine for What2Wear.

Pure algorithmic rule system that maps weather conditions to clothing
recommendations. No LLM calls — deterministic, fast, and auditable.
"""

from dataclasses import dataclass, field

from .models import OutfitSuggestion, WeatherData


@dataclass
class TemperatureBand:
    """A temperature range with base clothing recommendations."""

    min_c: float
    max_c: float
    label: str
    top: str
    bottom: str
    footwear: str
    outerwear: str = ""
    accessories_default: list[str] = field(default_factory=list)
    notes_default: list[str] = field(default_factory=list)


# Temperature bands — the core outfit logic
TEMPERATURE_BANDS: list[TemperatureBand] = [
    TemperatureBand(
        min_c=-999,
        max_c=-5,
        label="Bitter cold",
        top="Thermal base layer + heavy sweater or fleece",
        bottom="Insulated pants or heavy jeans with thermal long underwear",
        footwear="Insulated winter boots (rated to -20°C or lower)",
        outerwear="Extreme cold parka with windproof shell",
        accessories_default=[
            "wool beanie or trapper hat",
            "insulated gloves or mittens",
            "thick wool scarf",
            "thermal sock liners",
        ],
        notes_default=[
            "Exposed skin can freeze in minutes — cover everything",
            "Hand warmers recommended if outdoors >30 min",
        ],
    ),
    TemperatureBand(
        min_c=-5,
        max_c=4,
        label="Freezing",
        top="Long-sleeve shirt + medium-weight sweater or fleece",
        bottom="Jeans or warm trousers",
        footwear="Insulated winter boots or waterproof boots with thick socks",
        outerwear="Winter coat or down jacket (insulated)",
        accessories_default=["beanie or warm hat", "gloves", "scarf"],
        notes_default=["Wind chill can make it feel much colder — check apparent temp"],
    ),
    TemperatureBand(
        min_c=4,
        max_c=10,
        label="Cold",
        top="Long-sleeve shirt or light sweater",
        bottom="Jeans or trousers",
        footwear="Closed-toe shoes or boots with medium socks",
        outerwear="Mid-weight jacket or puffer vest",
        accessories_default=["light scarf (optional)", "gloves if windy"],
        notes_default=[],
    ),
    TemperatureBand(
        min_c=10,
        max_c=16,
        label="Cool",
        top="Long-sleeve shirt or t-shirt + cardigan",
        bottom="Jeans, chinos, or thick trousers",
        footwear="Sneakers or closed-toe shoes",
        outerwear="Light jacket, denim jacket, or hoodie",
        accessories_default=[],
        notes_default=["Layering is key — you'll warm up as the day goes"],
    ),
    TemperatureBand(
        min_c=16,
        max_c=22,
        label="Mild",
        top="T-shirt or light blouse",
        bottom="Jeans, chinos, or casual pants",
        footwear="Sneakers, loafers, or canvas shoes",
        outerwear="Optional: light cardigan or unbuttoned shirt",
        accessories_default=[],
        notes_default=["Perfect weather — dress for comfort"],
    ),
    TemperatureBand(
        min_c=22,
        max_c=28,
        label="Warm",
        top="T-shirt, tank top, or short-sleeve shirt",
        bottom="Shorts, skirt, or light trousers",
        footwear="Sandals, espadrilles, or breathable sneakers",
        outerwear="",
        accessories_default=["sunglasses"],
        notes_default=["Light, breathable fabrics (cotton, linen)"],
    ),
    TemperatureBand(
        min_c=28,
        max_c=35,
        label="Hot",
        top="Tank top, sleeveless, or loose linen shirt",
        bottom="Shorts, loose skirt, or linen pants",
        footwear="Sandals or open-toe shoes",
        outerwear="",
        accessories_default=["sunglasses", "sun hat or cap"],
        notes_default=[
            "Avoid dark colours — they absorb heat",
            "Loose fit helps air circulation",
        ],
    ),
    TemperatureBand(
        min_c=35,
        max_c=999,
        label="Extreme heat",
        top="Minimal loose-fitting light-coloured top (linen/cotton)",
        bottom="Light shorts or loose skirt",
        footwear="Open sandals (no socks)",
        outerwear="",
        accessories_default=["wide-brim sun hat", "sunglasses"],
        notes_default=[
            "Stay indoors during peak heat if possible",
            "Light colours reflect sunlight",
            "Consider a portable fan or cooling towel",
        ],
    ),
]


def find_band(temp_c: float) -> TemperatureBand:
    """Find the temperature band for a given temperature."""
    for band in TEMPERATURE_BANDS:
        if band.min_c <= temp_c < band.max_c:
            return band
    return TEMPERATURE_BANDS[-1]  # Fallback to extreme heat


def _adjust_for_rain(
    suggestion: OutfitSuggestion,
    weather: WeatherData,
    band: TemperatureBand,
) -> None:
    """Apply rain/wet-weather modifiers."""
    if not weather.is_rain and weather.precipitation_mm < 0.5:
        return

    # Outerwear override
    if band.max_c > 20:
        suggestion.outerwear = "Light waterproof jacket or rain shell"
    elif band.min_c < 10:
        suggestion.outerwear = "Waterproof winter coat or insulated rain jacket"
    else:
        suggestion.outerwear = "Waterproof rain jacket"

    # Footwear upgrade
    if weather.temperature_c > 10:
        suggestion.footwear = "Waterproof shoes or boots"
    else:
        suggestion.footwear = "Waterproof insulated boots"

    suggestion.notes.append("🌧 Rain expected — bring an umbrella")
    if "umbrella" not in suggestion.accessories:
        suggestion.accessories.append("umbrella")


def _adjust_for_snow(
    suggestion: OutfitSuggestion,
    weather: WeatherData,
) -> None:
    """Apply snow/ice modifiers."""
    if not weather.is_snow:
        return

    suggestion.footwear = "Waterproof insulated boots with good traction"
    if "ice grip" not in str(suggestion.accessories).lower():
        suggestion.notes.append("❄️ Snow/ice — walk carefully, consider traction aids")
    if "warm socks" not in str(suggestion.notes).lower():
        suggestion.notes.append("Wear wool or thermal socks")


def _adjust_for_wind(
    suggestion: OutfitSuggestion,
    weather: WeatherData,
) -> None:
    """Apply wind modifiers."""
    if weather.wind_speed_kmh < 25:
        return

    if 25 <= weather.wind_speed_kmh < 40:
        suggestion.notes.append(
            f"💨 Windy ({weather.wind_speed_kmh:.0f} km/h) — secure loose items, avoid floppy hats"
        )
        # Add wind layer if outerwear is missing
        if not suggestion.outerwear and weather.temperature_c < 20:
            suggestion.outerwear = "Windbreaker or wind-resistant jacket"
    else:
        suggestion.notes.append(
            f"🌪 Very windy ({weather.wind_speed_kmh:.0f} km/h) — windproof outer layer essential"
        )
        suggestion.outerwear = "Windproof jacket or shell"
        if "beanie or hat that stays on" not in suggestion.accessories:
            suggestion.accessories.append("secure-fitting hat or beanie")


def _adjust_for_uv(
    suggestion: OutfitSuggestion,
    weather: WeatherData,
) -> None:
    """Apply high-UV modifiers."""
    if weather.uv_index < 3:
        return

    if 3 <= weather.uv_index < 6:
        suggestion.notes.append(
            f"☀️ Moderate UV ({weather.uv_index}) — sunscreen recommended"
        )
        if "sunglasses" not in suggestion.accessories:
            suggestion.accessories.append("sunglasses")
    elif 6 <= weather.uv_index < 8:
        suggestion.notes.append(
            f"☀️ High UV ({weather.uv_index}) — SPF 30+ sunscreen, sunglasses, seek shade at midday"
        )
        if "sunglasses" not in suggestion.accessories:
            suggestion.accessories.append("sunglasses")
        if "sun hat or cap" not in suggestion.accessories:
            suggestion.accessories.append("sun hat or cap")
    else:
        suggestion.notes.append(
            f"☀️ Very high UV ({weather.uv_index}) — SPF 50+, long sleeves, wide-brim hat, avoid midday sun"
        )
        if "sunglasses" not in suggestion.accessories:
            suggestion.accessories.append("sunglasses")
        if "wide-brim sun hat" not in suggestion.accessories:
            suggestion.accessories.append("wide-brim sun hat")


def _adjust_for_humidity(
    suggestion: OutfitSuggestion,
    weather: WeatherData,
) -> None:
    """Apply high-humidity modifiers."""
    if weather.humidity_pct < 70:
        return

    if weather.temperature_c > 22:
        suggestion.notes.append(
            f"💦 High humidity ({weather.humidity_pct:.0f}%) — choose moisture-wicking fabrics, avoid cotton if active"
        )


def generate_outfit(weather: WeatherData) -> OutfitSuggestion:
    """Generate a complete outfit suggestion from weather data.

    This is the main entry point for the rules engine.
    """
    # Use apparent temperature (feels-like) for the base band
    feels_like = weather.apparent_temperature_c
    band = find_band(feels_like)

    suggestion = OutfitSuggestion(
        top=band.top,
        bottom=band.bottom,
        footwear=band.footwear,
        outerwear=band.outerwear,
        accessories=list(band.accessories_default),
        notes=list(band.notes_default),
        weather_summary=f"{band.label} ({feels_like:.0f}°C feels like)",
    )

    # Apply weather modifiers in order (last wins for outerwear)
    _adjust_for_rain(suggestion, weather, band)
    _adjust_for_snow(suggestion, weather)
    _adjust_for_wind(suggestion, weather)
    _adjust_for_uv(suggestion, weather)
    _adjust_for_humidity(suggestion, weather)

    # Deduplicate accessories and notes while preserving order
    suggestion.accessories = _dedupe_ordered(suggestion.accessories)
    suggestion.notes = _dedupe_ordered(suggestion.notes)

    return suggestion


def _dedupe_ordered(items: list[str]) -> list[str]:
    """Remove duplicates while preserving order."""
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        if item.lower() not in seen:
            seen.add(item.lower())
            result.append(item)
    return result
