"""Tests for What2Wear outfit rules engine."""

from what2wear.models import OutfitSuggestion, WeatherData
from what2wear.rules import _adjust_for_rain, _adjust_for_snow, _adjust_for_uv, _adjust_for_wind, find_band, generate_outfit


def test_find_band_freezing():
    """Temperatures around freezing map to the right band."""
    band = find_band(-2)
    assert "Freezing" in band.label

    band = find_band(2)
    assert "Freezing" in band.label or "Cold" in band.label


def test_find_band_warm():
    """Warm temperatures map to Warm band."""
    band = find_band(25)
    assert band.label == "Warm"
    assert "T-shirt" in band.top


def test_find_band_extreme():
    """Extreme temperatures map correctly."""
    band = find_band(40)
    assert "Extreme heat" in band.label
    assert "linen" in band.top.lower() or "light" in band.top.lower()

    band = find_band(-15)
    assert "Bitter cold" in band.label


def test_generate_outfit_clear_mild():
    """A clear mild day gives a simple outfit."""
    weather = WeatherData(
        temperature_c=20.0,
        apparent_temperature_c=19.0,
        humidity_pct=50,
        precipitation_mm=0,
        weather_code=0,
        cloud_cover_pct=10,
        wind_speed_kmh=10,
        uv_index=2,
    )
    outfit = generate_outfit(weather)
    assert outfit.top
    assert outfit.bottom
    assert outfit.footwear
    # No rain accessories
    assert "umbrella" not in outfit.accessories


def test_generate_outfit_rain():
    """Rain triggers outerwear and umbrella."""
    weather = WeatherData(
        temperature_c=12.0,
        apparent_temperature_c=10.0,
        humidity_pct=85,
        precipitation_mm=5.0,
        weather_code=61,
        cloud_cover_pct=100,
        wind_speed_kmh=15,
        uv_index=0.5,
        is_rain=True,
    )
    outfit = generate_outfit(weather)
    assert "umbrella" in outfit.accessories
    assert "rain" in outfit.outerwear.lower() or "waterproof" in outfit.outerwear.lower()


def test_generate_outfit_high_uv():
    """High UV triggers sun protection."""
    weather = WeatherData(
        temperature_c=28.0,
        apparent_temperature_c=30.0,
        humidity_pct=40,
        precipitation_mm=0,
        weather_code=0,
        cloud_cover_pct=0,
        wind_speed_kmh=5,
        uv_index=7.5,
    )
    outfit = generate_outfit(weather)
    assert "sunglasses" in outfit.accessories
    # Check for UV note
    assert any("UV" in note for note in outfit.notes)


def test_generate_outfit_windy():
    """Wind triggers wind notes."""
    weather = WeatherData(
        temperature_c=15.0,
        apparent_temperature_c=12.0,
        humidity_pct=60,
        precipitation_mm=0,
        weather_code=2,
        cloud_cover_pct=40,
        wind_speed_kmh=35,
        uv_index=1,
    )
    outfit = generate_outfit(weather)
    assert any("Wind" in note for note in outfit.notes)


def test_generate_outfit_snow():
    """Snow triggers snow-specific recommendations."""
    weather = WeatherData(
        temperature_c=-3.0,
        apparent_temperature_c=-7.0,
        humidity_pct=80,
        precipitation_mm=2.0,
        weather_code=73,
        cloud_cover_pct=100,
        wind_speed_kmh=10,
        uv_index=0.5,
        is_snow=True,
    )
    outfit = generate_outfit(weather)
    assert any("snow" in n.lower() or "ice" in n.lower() for n in outfit.notes)
    assert "insulated" in outfit.footwear.lower()


def test_deduplication():
    """Accessories and notes are deduplicated."""
    weather = WeatherData(
        temperature_c=10.0,
        apparent_temperature_c=8.0,
        humidity_pct=90,
        precipitation_mm=3.0,
        weather_code=61,
        cloud_cover_pct=100,
        wind_speed_kmh=30,
        uv_index=1,
        is_rain=True,
    )
    outfit = generate_outfit(weather)
    # Check no duplicate entries
    assert len(outfit.accessories) == len(set(a.lower() for a in outfit.accessories))
    assert len(outfit.notes) == len(set(n.lower() for n in outfit.notes))
