"""Weather Agent — fetches forecast data from Open-Meteo."""

import json
import urllib.request
import urllib.parse
from datetime import datetime
from wanderplan.models import WeatherForecast

# Condition mapping based on Open-Meteo weather codes
# https://open-meteo.com/en/docs#weathervariables
WEATHER_CODES: dict[int, tuple[str, bool]] = {
    0: ("Clear sky", False),
    1: ("Mainly clear", False),
    2: ("Partly cloudy", False),
    3: ("Overcast", False),
    45: ("Foggy", False),
    48: ("Depositing rime fog", False),
    51: ("Light drizzle", True),
    53: ("Moderate drizzle", True),
    55: ("Dense drizzle", True),
    56: ("Light freezing drizzle", True),
    57: ("Dense freezing drizzle", True),
    61: ("Slight rain", True),
    63: ("Moderate rain", True),
    65: ("Heavy rain", True),
    66: ("Light freezing rain", True),
    67: ("Heavy freezing rain", True),
    71: ("Slight snowfall", True),
    73: ("Moderate snowfall", True),
    75: ("Heavy snowfall", True),
    77: ("Snow grains", True),
    80: ("Slight rain showers", True),
    81: ("Moderate rain showers", True),
    82: ("Violent rain showers", True),
    85: ("Slight snow showers", True),
    86: ("Heavy snow showers", True),
    95: ("Thunderstorm", True),
    96: ("Thunderstorm with slight hail", True),
    99: ("Thunderstorm with heavy hail", True),
}


class WeatherAgent:
    """Fetches hourly weather forecast using Open-Meteo (free, no key)."""

    BASE_URL = "https://api.open-meteo.com/v1/forecast"

    def fetch(self, lat: float, lon: float, date: str) -> WeatherForecast:
        """Get hourly forecast for a specific date at the given coordinates."""
        params = {
            "latitude": lat,
            "longitude": lon,
            "hourly": "temperature_2m,precipitation_probability,weather_code,wind_speed_10m",
            "timezone": "auto",
            "forecast_days": 7,
        }
        url = f"{self.BASE_URL}?{urllib.parse.urlencode(params)}"

        try:
            req = urllib.request.Request(url, headers={"User-Agent": "wanderplan/1.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode())
        except Exception as e:
            return WeatherForecast(
                date=date,
                summary=f"Could not fetch weather: {e}",
                warnings=["Weather data unavailable — proceeding without it."],
            )

        return self._parse_forecast(data, date)

    def _parse_forecast(self, data: dict, date: str) -> WeatherForecast:
        """Parse Open-Meteo JSON response into our model."""
        hourly = data.get("hourly", {})
        times = hourly.get("time", [])
        temps = hourly.get("temperature_2m", [])
        precip = hourly.get("precipitation_probability", [])
        codes = hourly.get("weather_code", [])
        winds = hourly.get("wind_speed_10m", [])

        forecast = WeatherForecast(date=date)

        for i, time_str in enumerate(times):
            if not time_str.startswith(date):
                continue

            hour_str = time_str.split("T")[1] if "T" in time_str else time_str
            code = int(codes[i]) if i < len(codes) else 0
            condition, is_wet = WEATHER_CODES.get(code, ("Unknown", False))

            hour_data = {
                "hour": hour_str[:5],
                "temp_c": round(temps[i], 1) if i < len(temps) else None,
                "condition": condition,
                "precip_pct": precip[i] if i < len(precip) else 0,
                "wind_kmh": round(winds[i], 1) if i < len(winds) else 0,
                "is_wet": is_wet,
            }
            forecast.hourly.append(hour_data)

        # Generate summary
        wet_hours = [h for h in forecast.hourly if h["is_wet"]]
        high_precip = [h for h in forecast.hourly if h["precip_pct"] > 50]

        if wet_hours:
            forecast.warnings.append(
                f"Rain expected around {wet_hours[0]['hour']}–{wet_hours[-1]['hour']}"
            )
        if high_precip:
            forecast.warnings.append(
                f"High precipitation probability ({high_precip[0]['precip_pct']}%) at {high_precip[0]['hour']}"
            )

        # Temp range
        temps_filtered = [h["temp_c"] for h in forecast.hourly if h["temp_c"] is not None]
        if temps_filtered:
            low = min(temps_filtered)
            high = max(temps_filtered)
            forecast.summary = f"{low:.0f}°C – {high:.0f}°C"
            if low < 5:
                forecast.warnings.append("Cold day — pack warm layers")
            if high > 30:
                forecast.warnings.append("Hot day — stay hydrated and wear sunscreen")

        if not forecast.warnings:
            forecast.warnings.append("No weather concerns — good day for exploring!")

        return forecast
