# 🌊 TideTime — Coastal Tide Predictions

> **An MCP agent that delivers NOAA tide predictions for any US coastal location.** Ask "what time is low tide in Charleston tomorrow?" and get back a clean table of high/low tides, tidal range, and current water levels.

## 🎯 Use Cases

- 🏖️ **Beachgoers** — Plan beach walks, tidepooling, and swimming around low tide
- 🎣 **Anglers** — Know when the tide is running for surf fishing
- 🛶 **Kayakers & Boaters** — Check launch ramp accessibility
- 📸 **Photographers** — Time golden-hour shots with dramatic tides
- 🦀 **Tidepoolers** — Find the best low tide windows

## 🛠️ Tools

| Tool | Description |
|------|-------------|
| `get_tides(location, date_str, days, units)` | Get tide predictions (highs/lows) for a US coastal location |
| `search_locations(query)` | Search for tide stations by city, state, or region |
| `list_stations(region)` | List all stations or filter by region |
| `current_water_level(location, units)` | Get the latest observed water level |

## 📍 Supported Locations

**60+ stations** across all US coastal regions:
- **Northeast:** Boston, Portland, New York, Providence, Nantucket
- **Mid-Atlantic:** Atlantic City, Baltimore, Norfolk, Washington DC
- **Southeast:** Charleston, Savannah, Miami, Key West, Tampa
- **Gulf Coast:** New Orleans, Galveston, Mobile, Corpus Christi
- **West Coast:** San Diego, San Francisco, Seattle, Portland (OR), Monterey
- **Alaska:** Anchorage, Juneau, Kodiak
- **Hawaii:** Honolulu, Hilo, Lahaina
- **Caribbean/Pacific:** San Juan (PR), Charlotte Amalie (VI), Guam

## 🚀 Quick Start

```bash
pip install -r requirements.txt
python server.py
```

Then connect your MCP client to the server. Ask things like:

- "What are today's tides for boston?"
- "Get tides for san francisco for 3 days"
- "What's the current water level in miami?"
- "Find stations near galveston"

## 🔧 Configuration

All parameters are optional with sensible defaults:
- **Date:** Defaults to today
- **Days:** 1 (range 1-7)
- **Units:** English (feet) or metric (meters)
- **Datum:** MLLW (standard tide table datum)

## 📊 Data Source

[NOAA Tides & Currents API](https://api.tidesandcurrents.noaa.gov/api/prod/) — completely free, no API key required.

## 🧪 Tests

```bash
pytest tests/ -v
```

## 🏗️ Architecture

- `server.py` — FastMCP server with tool definitions
- `tide_api.py` — NOAA API client (async httpx)
- `stations.py` — Curated station database (60+ US locations)

## 📄 License

MIT
