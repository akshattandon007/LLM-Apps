# Goldenglow 🌅

**Golden hour & outdoor planning intelligence — right when you need it.**

Goldenglow is an MCP agent that tells you exactly when the sun will be perfect for your next outdoor activity. Photographers, gardeners, runners, and weekend planners: no more checking three different apps to figure out when golden hour starts or whether it'll rain on your picnic.

## ✨ What it does

- **Sun times** — Sunrise, sunset, solar noon, and day length for any location and date
- **Golden hour windows** — Precise morning and evening golden hour start/end times, calculated from actual twilight data
- **Weather forecast** — Temperature, precipitation chance, UV index, and conditions up to 7 days
- **Activity plans** — Combines sun + weather + tailored advice for 10 common outdoor activities

## 🛠 Tools

| Tool | Description |
|------|-------------|
| `get_sun_times` | Sunrise, sunset, twilight, and golden hour for any lat/lon + date |
| `get_weather` | Weather forecast (temp, precipitation, UV, conditions) |
| `plan_outdoor_activity` | Complete plan combining sun times, weather, and activity-specific advice |

### Supported activities

📸 photography · 🏃 running · 🌱 gardening · 🚶 walking · 🚴 cycling  
🧺 picnic · 🏖️ beach · ☀️ sunbathing · 🐦 birdwatching · 🌟 stargazing

## 🔌 Data Sources (zero-auth, free)

- **[Sunrise Sunset API](https://sunrise-sunset.org/api)** — No API key required, returns precise sun positions and twilight times
- **[Open-Meteo](https://open-meteo.com/)** — Free weather forecasts, no API key, no rate limits for reasonable use

## 🚀 Usage

Add to your MCP client config:

```json
{
  "mcpServers": {
    "goldenglow": {
      "command": "python",
      "args": ["/path/to/goldenglow/server.py"]
    }
  }
}
```

Then ask your AI assistant:

> *"I'm planning a photography session in London tomorrow. What time is golden hour and will the weather cooperate?"*

> *"When should I water the garden in Tokyo this week — morning or evening?"*

> *"What's the best time for a beach day in Sydney on Christmas?"*

## 🧪 Running Tests

```bash
cd /path/to/goldenglow
pip install -r requirements.txt pytest
python -m pytest tests/ -v
```

## 📁 Project Structure

```
goldenglow/
├── server.py          # MCP server with all tools
├── requirements.txt   # Python dependencies
├── tests/
│   ├── __init__.py
│   └── test_goldenglow.py  # Integration tests with real APIs
├── Decisions.md       # Design decisions with rejected alternatives
├── Flow.md            # Execution flow and module dependency graph
└── README.md          # This file
```
