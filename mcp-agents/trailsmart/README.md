# 🏞️ TrailSmart — National Parks MCP Agent

**Your AI ranger for America's national parks.** TrailSmart is a Model Context Protocol (MCP) server that gives LLMs access to the National Park Service's complete data — 475+ parks, alerts, campgrounds, events, and activities.

> 🏕️ Plan trips, check conditions, find campgrounds, discover ranger programs — all through conversation.

## ✨ Features

- **🔍 Search Parks** — Find parks by name, state, or keyword
- **📋 Park Details** — Full profiles: description, directions, weather, fees, hours
- **⚠️ Alerts & Closures** — Real-time safety notices, trail closures, cautions
- **🏕️ Campgrounds** — Find campsites with fees, amenities, reservation links
- **📅 Events** — Ranger programs, talks, educational activities
- **🎯 Activities** — Browse all 45+ activity categories (hiking, stargazing, wildlife, etc.)

## 🔧 Tools

| Tool | What it does |
|------|-------------|
| `search_parks` | Search parks by name, keyword, or state code |
| `get_park_details` | Full info on one park (description, fees, hours, weather, activities) |
| `get_alerts` | Current closures, cautions, danger alerts |
| `find_campgrounds` | Find campgrounds with fees, amenities, reservation links |
| `get_park_events` | Upcoming ranger programs and events |
| `list_activities` | All recognised park activity categories |

## 📦 Install

```bash
git clone https://github.com/akshattandon007/LLM-Apps
cd LLM-Apps/mcp-agents/trailsmart
pip install -r requirements.txt
```

### Configuration

Create a `.env` file (optional — works out of the box with NPS demo key):

```env
# Get a free API key at https://www.nps.gov/subjects/developer/api-documentation.htm
NPS_API_KEY=your_api_key
```

Without a key, the server uses `DEMO_KEY` (1,000 req/hr — fine for personal use).

## 🎮 Usage

### With an MCP client (Claude Desktop, etc.)

Add to your MCP config:

```json
{
  "mcpServers": {
    "trailsmart": {
      "command": "python3",
      "args": ["path/to/trailsmart/server.py"],
      "env": {
        "NPS_API_KEY": "your_key_here"
      }
    }
  }
}
```

### Standalone

```bash
python3 server.py
```

The server speaks MCP over stdio — pipe it into an MCP inspector or client.

## 🧪 Tests

```bash
pip install pytest pytest-asyncio
cd mcp-agents/trailsmart
python3 -m pytest tests/ -v
```

Tests cover:
- 📦 Model construction from API data
- 🔧 Tool schema validation  
- 🌐 Live API calls (search, details, alerts, campgrounds, events, activities)
- ⚙️ End-to-end tool handler output

---

*Powered by the [NPS Developer API](https://www.nps.gov/subjects/developer/api-documentation.htm). Data provided by the National Park Service.*