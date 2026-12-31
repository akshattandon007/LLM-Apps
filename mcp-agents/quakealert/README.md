# 🌍 QuakeAlert MCP — Real-Time Earthquake Information

> **Know what the ground is doing.** QuakeAlert is an MCP server that gives LLMs access to real-time earthquake data from the USGS Earthquake Hazards Program — recent quakes near any location, event details, statistical summaries, tsunami risk assessments, and life-saving safety guidance.

## Features

| Tool | Description |
|------|-------------|
| `nearby_quakes` | Find recent earthquakes near a city or coordinates |
| `quake_details` | Detailed information on a specific earthquake event |
| `significant_quakes` | List significant earthquakes worldwide (M4.5+) |
| `quake_stats` | Statistical summary of earthquake activity in a region |
| `quake_safety_tips` | Earthquake preparedness and safety guidance (5 topics) |
| `tsunami_risk` | Check if recent quakes triggered tsunami warnings |
| `list_supported_locations` | List cities with built-in coordinate lookup |

## Quick Start

### Prerequisites
- Python 3.10+
- `mcp` package (installed via pip)

### Install

```bash
cd /data/LLM-Apps/mcp-agents/quakealert
pip install -r requirements.txt
```

### Run

```bash
python server.py
```

The server runs on **stdio transport** — it's designed to be spawned by an MCP host (Claude Desktop, Hermes, etc.).

### Test

```bash
pytest tests/ -v
```

## Example Queries

Once connected to an MCP host, you can ask:

> *"Were there any earthquakes near Tokyo this week?"*
> → `nearby_quakes("Tokyo", days=7)`

> *"Tell me about the M6.2 quake near San Francisco yesterday."*
> → `nearby_quakes("San Francisco", days=1, min_magnitude=5.0)`

> *"What should I do during an earthquake?"*
> → `quake_safety_tips("during_indoors")`

> *"Any tsunami risk right now?"*
> → `tsunami_risk(days=7)`

> *"Show me significant earthquakes in the last month."*
> → `significant_quakes(days=30)`

> *"What's the earthquake activity like around Los Angeles?"*
> → `quake_stats("Los Angeles", days=90)`

## API Source

All earthquake data comes from the **USGS Earthquake Hazards Program**:
- API: [earthquake.usgs.gov/fdsnws/event/1/](https://earthquake.usgs.gov/fdsnws/event/1/)
- Feed: [USGS Latest Earthquakes](https://earthquake.usgs.gov/earthquakes/map/)
- **Free, zero authentication required**

Location resolution uses **Open-Meteo Geocoding API** (free, zero-auth).

## Safety Content

Safety tips are sourced from USGS, Ready.gov, and the American Red Cross. Topics covered:
- **Before** an earthquake — preparation and planning
- **During** (indoors) — Drop, Cover, and Hold On
- **During** (outdoors) — open areas, driving, coastal safety
- **After** — aftershocks, gas leaks, tsunami awareness
- **Mythbusters** — common earthquake misconceptions debunked

## Architecture

```
quakealert/
├── server.py          # FastMCP server — tool definitions and entry point
├── usgs_client.py     # USGS API client — HTTP layer and data models
├── safety.py          # Bundled safety guidance content
├── tests/
│   ├── __init__.py
│   └── test_server.py # 30+ tests with mocked HTTP
├── Decisions.md       # Architecture decision record (14 decisions)
├── Flow.md            # Execution flow documentation
└── requirements.txt   # Python dependencies
```

## Data Flow

```
User Query → LLM → MCP Tool Call → server.py
  ├── _resolve_location() → lat/lon (via Open-Meteo if needed)
  ├── usgs_client.query() → USGS API → GeoJSON
  ├── EarthquakeEvent.from_geojson() → parsed dataclass
  ├── _event_to_text() → formatted Markdown
  └── TextContent → LLM → User Response
```
