"""Diagnosis engine — generates plant care advice using LLM via OpenRouter."""

import json
import os
import urllib.request
from typing import Any

from plantpal.weather import _wmo_condition


OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
# Default API key from environment
DEFAULT_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")


def diagnose(
    plant_name: str,
    symptoms: str,
    light_conditions: str = "unknown",
    weather: dict[str, Any] | None = None,
    soil: str = "unknown",
    watering: str = "unknown",
    model: str = "deepseek/deepseek-v4-flash",
    api_key: str | None = None,
) -> str:
    """Generate a plant diagnosis using an LLM via OpenRouter.

    Args:
        plant_name: Name/type of plant.
        symptoms: Description of the symptoms.
        light_conditions: Light exposure description.
        weather: Weather data dict from get_weather(), or None.
        soil: Soil type or last repot info.
        watering: Watering schedule.
        model: OpenRouter model identifier.
        api_key: OpenRouter API key. Falls back to OPENROUTER_API_KEY env var.

    Returns:
        Formatted diagnosis markdown string.

    Raises:
        ValueError: If no API key is available.
        urllib.error.URLError: On API failure.
    """
    key = api_key or DEFAULT_API_KEY
    if not key:
        raise ValueError(
            "No OpenRouter API key found. Set OPENROUTER_API_KEY environment "
            "variable or pass api_key explicitly."
        )

    # Build context from weather data
    weather_context = ""
    if weather and weather.get("temperature_c") is not None:
        temp = weather["temperature_c"]
        humidity = weather.get("humidity_pct")
        uv = weather.get("uv_index")
        condition = weather.get("condition", "unknown")

        weather_context = (
            f"\n## Local Conditions (real-time)\n"
            f"- Temperature: {temp}°C\n"
            f"- Humidity: {humidity}%{' (ideal for most houseplants: 40-60%)' if humidity else ''}\n"
            f"- UV Index: {uv} (affects plants near windows)\n"
            f"- Weather: {condition}\n"
        )

    system_prompt = """You are Plant Pal, an expert houseplant diagnostician with deep knowledge of botany, plant pathology, and indoor gardening.

For every diagnosis, follow this structure:

## Diagnosis
**Likely issue:** [one-line summary]
**Confidence:** [High/Medium/Low — with reasoning]

## Symptoms Analysis
[Explain each symptom and what it typically indicates]

## Root Causes
1. [Cause 1] — [why]
2. [Cause 2] — [why]
3. [Cause 3] — [why, if applicable]

## Treatment Plan
1. **Immediate action** — [what to do today]
2. **Short-term care** — [next 1-2 weeks]
3. **Long-term prevention** — [ongoing]

## Watering & Soil Advice
[Specific recommendations based on the plant type, symptoms, and conditions]

## Light & Environment
[Assessment of light conditions and any adjustments needed]

## Prognosis
[Outlook — how long to recovery, signs of improvement to watch for]

Be specific and actionable. If the symptoms are ambiguous, list the most likely possibilities and how to differentiate them. Include warning signs of when to seek more help (e.g., pests, root rot advanced stage).

NEVER recommend chemical treatments without also mentioning organic alternatives. Always consider the plant's specific species needs."""

    user_prompt = (
        f"## Plant Profile\n"
        f"- **Plant:** {plant_name}\n"
        f"- **Symptoms:** {symptoms}\n"
        f"- **Light Conditions:** {light_conditions}\n"
        f"- **Soil:** {soil}\n"
        f"- **Watering:** {watering}\n"
        f"{weather_context}\n"
        f"Please provide a detailed diagnosis and treatment plan for this plant."
    )

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.7,
        "max_tokens": 2048,
    }

    req = urllib.request.Request(
        OPENROUTER_URL,
        data=json.dumps(payload).encode(),
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/akshattandon007/LLM-Apps",
            "X-Title": "Plant Pal",
        },
    )

    with urllib.request.urlopen(req, timeout=60) as resp:
        response_data = json.loads(resp.read().decode())

    choices = response_data.get("choices", [])
    if not choices:
        raise ValueError(
            f"OpenRouter returned no choices: {response_data.get('error', 'unknown')}"
        )

    return choices[0]["message"]["content"].strip()
