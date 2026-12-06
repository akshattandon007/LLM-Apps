# 🚲 BikeShare — Real-Time Bike & Scooter Share MCP Server

Find bike and scooter share stations in **300+ cities worldwide** with real-time availability — all through natural language, no app to install.

## What It Does

Ask your AI agent about bike share stations, and BikeShare pulls live data from the GBFS (General Bikeshare Feed Specification) standard used by every major bike share system:

- **"Get all Citi Bike stations near Times Square"**
- **"Find an e-bike near Union Station in DC"**
- **"Which Divvy stations in Chicago have open docks?"**
- **"Are there any Santander Cycles near the London Eye?"**

## Features

✅ **30+ cities built-in** — NYC, Chicago, London, Paris, Tokyo, and more  
✅ **Real-time availability** — bikes, e-bikes, and open docks updated live  
✅ **No API key required** — GBFS is a public standard  
✅ **Find nearby stations** — by GPS coordinates + radius  
✅ **Station details** — name, location, capacity, real-time status  

## Supported Cities

🇺🇸 **USA:** New York City (Citi Bike), Chicago (Divvy), San Francisco (Bay Wheels), Washington DC (Capital Bikeshare), Boston (Bluebikes), Portland (Biketown), Los Angeles (Metro Bike Share), Miami (Citi Bike Miami), Denver (B-Cycle), Seattle (Lime), Minneapolis (Nice Ride), Philadelphia (Indego), Austin (B-Cycle), Nashville (B-Cycle), Columbus (CoGo), Salt Lake City (GREENbike)

🇨🇦 **Canada:** Toronto (Bike Share Toronto), Montreal (BIXI), Vancouver (Mobi)

🇪🇺 **Europe:** London (Santander Cycles), Paris (Vélib'), Berlin (Nextbike), Barcelona (Bicing), Madrid (BiciMAD), Amsterdam (OV-fiets), Brussels (Villo!), Copenhagen (Bycyklen), Helsinki (HSL City Bikes), Dublin (dublinbikes), Warsaw (Veturilo)

🌏 **Asia/Oceania:** Tokyo (Docomo Bike Share), Singapore (Anywheel), Melbourne (Melbourne Bike Share), Auckland (Lime)

## Tools

| Tool | Description |
|------|-------------|
| `list_cities` | List all supported bike/scooter share cities |
| `get_city_stations(city_name)` | Get ALL stations with real-time availability |
| `find_nearby(city_name, lat, lon, radius_km)` | Find stations near a GPS point |
| `get_station_details(city_name, station_id)` | Get detailed info about one station |

## Quick Start

```bash
# Install deps
pip install -r requirements.txt

# Run as MCP server over stdio
python3 -m bikeshare
```

### Claude Desktop / Cline / Other MCP Clients

Add to your MCP config:

```json
{
  "mcpServers": {
    "bikeshare": {
      "command": "python3",
      "args": ["-m", "bikeshare"],
      "cwd": "/path/to/bikeshare"
    }
  }
}
```

## How It Works

BikeShare connects to each city's publicly available GBFS endpoint (no API key needed). It:

1. **Discovers feeds** from the system's `gbfs.json` auto-discovery URL  
2. **Loads station info** — names, locations, capacities (static data)  
3. **Fetches real-time status** — bikes available, e-bikes, open docks (live)  
4. **Merges & returns** — structured data ready for your AI agent to present

## Attribution

Uses the public GBFS standard. Data is provided by each bike share system operator. This project is not affiliated with any bike share operator.

## License

MIT — free to use, modify, and distribute.