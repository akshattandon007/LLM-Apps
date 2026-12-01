# Flow — TrailSmart

## Architecture overview

```
┌──────────────────────────────────────────────────────┐
│                   MCP Client                          │
│         (Claude Desktop / Cline / inspector)          │
└───────────────┬──────────────────────────────────────┘
                │  stdio (JSON-RPC over stdin/stdout)
                ▼
┌──────────────────────────────────────────────────────┐
│               server.py  (MCP Server)                 │
│                                                       │
│  @list_tools()   → tool definitions + schemas         │
│  @call_tool()    → dispatch to handler                │
│  @list_prompts() → prompt templates                   │
│  @get_prompt()   → generate prompt                    │
│                                                       │
│  Tool handlers:                                       │
│  ┌──────────────┐ ┌──────────────┐ ┌───────────────┐  │
│  │ _search_parks│ │_get_park_    │ │_get_park_     │  │
│  │              │ │details       │ │alerts         │  │
│  └──────┬───────┘ └──────┬───────┘ └───────┬───────┘  │
│  ┌──────────────┐ ┌──────────────┐ ┌───────────────┐  │
│  │_find_camp-   │ │_get_park_    │ │_list_         │  │
│  │grounds       │ │events        │ │activities     │  │
│  └──────┬───────┘ └──────┬───────┘ └───────┬───────┘  │
└─────────┼─────────────────┼──────────────────┼────────┘
          │                 │                  │
          ▼                 ▼                  ▼
┌──────────────────────────────────────────────────────┐
│               src/nps.py  (NPSClient)                  │
│                                                       │
│  NPSClient (async context manager)                    │
│  ┌──────────────────────────────────────────────────┐ │
│  │  __init__()          → load api_key from env      │ │
│  │  __aenter__()        → return self               │ │
│  │  __aexit__()         → close client              │ │
│  │                                                    │ │
│  │  _get(path, params)  → HTTP GET → parse → return  │ │
│  │                          │                        │ │
│  │  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌─────────┐ │ │
│  │  │search│ │get_  │ │get_  │ │get_  │ │get_     │ │ │
│  │  │parks │ │park_ │ │alerts│ │camp- │ │activities│ │ │
│  │  │      │ │details│ │      │ │grounds│ │events   │ │ │
│  │  └──────┘ └──────┘ └──────┘ └──────┘ └─────────┘ │ │
│  └──────────────────────────────────────────────────┘ │
│                              │                        │
└──────────────────────────────┼────────────────────────┘
                               │ HTTPS
                               ▼
┌──────────────────────────────────────────────────────┐
│            National Park Service API                   │
│    https://developer.nps.gov/api/v1/                   │
│  ┌────────┐ ┌────────┐ ┌──────────┐ ┌──────┐ ┌────┐  │
│  │ /parks │ │/alerts │ │/camp-    │ │/events│ │/acti│  │
│  │        │ │        │ │grounds   │ │       │ │vities│  │
│  └────────┘ └────────┘ └──────────┘ └──────┘ └────┘  │
└──────────────────────────────────────────────────────┘
```

## Execution flow: `search_parks` tool call

```
MCP Client
  │  JSON-RPC: {"method": "tools/call", "params": {"name": "search_parks", "arguments": {"query": "yellowstone", "state_code": "WY"}}}
  ▼
server.py::call_tool(name="search_parks", arguments)
  │  route to _search_parks(query="yellowstone", state_code="WY")
  ▼
server.py::_search_parks(query, state_code, limit=20)
  │  async with NPSClient() as client:
  ▼
src/nps.py::NPSClient.__init__()          → api_key = "DEMO_KEY" (or from env)
src/nps.py::NPSClient.__aenter__()        → self (no-op, lazy client)
  │
  │  await client.search_parks(query="yellowstone", state_code="WY", limit=20)
  ▼
src/nps.py::NPSClient.search_parks()
  │  params = {"q": "yellowstone", "stateCode": "WY", "limit": "20", "api_key": "DEMO_KEY"}
  │  await self._get("/parks", params)
  ▼
src/nps.py::NPSClient._get()
  │  await client.get("/parks", params=params)     ← httpx.AsyncClient
  │  resp.raise_for_status()
  │  resp.json() → {"data": [...], "total": "5", ...}
  ▼
  │  [Park(**item) for item in data["data"]]
  ▼
src/models.py::Park.model_validate(item)
  │  Field aliases: parkCode→park_code, fullName→full_name, latLong→lat_long, etc.
  ▼
  │  Park(id="...", park_code="yell", full_name="Yellowstone National Park", ...)
  ▼
  return [list of Park objects]
  │
server.py::_search_parks()
  │  _park_to_text(park) formatting:
  │    **Yellowstone National Park** (National Park)
  │    📍 WY · 🌐 [yell](https://www.nps.gov/yell/index.htm)
  │    ...
  │    🎯 Activities: Hiking · Camping · Wildlife Watching · ...
  ────────────────────
  │  Join all parks with "---" separators
  ▼
  return [TextContent(type="text", text="...")]
```

## Execution flow: `get_park_details` tool call

```
MCP Client
  │  tools/call: {name: "get_park_details", arguments: {park_code: "grca"}}
  ▼
server.py::call_tool(name="get_park_details", arguments)
  │  → _get_park_details("grca")
  ▼
server.py::_get_park_details("grca")
  │  NPSClient → get_park_details("grca")
  ▼
src/nps.py::client.get_park_details()
  │  _get("/parks", {"parkCode": "grca", "limit": "1"})
  ▼
  │  Park(**items[0]) → Grand Canyon National Park
  ▼
  │  Format: description, directions, weather, fees, hours, activities, topics
  ▼
  return "## Description\n...### Entrance Fees\n- **Vehicle**: $35\n..."
```

## Execution flow: `get_alerts` tool call

```
MCP Client
  │  tools/call: {name: "get_alerts", arguments: {park_code: "jotr"}}
  ▼
server.py::call_tool() → _get_park_alerts("jotr", 20)
  ▼
src/nps.py::client.get_alerts("jotr", 20)
  │  _get("/alerts", {"parkCode": "jotr", "limit": "20"})
  ▼
  │  [ParkAlert(...), ...]
  ▼
  │  Format: 🔒 **Cholla Cactus Garden Full Closure**
  │           Category: Park Closure
  │           Description...
```

## Execution flow: `find_campgrounds` tool call

```
MCP Client
  │  tools/call: {name: "find_campgrounds", arguments: {park_code: "grca"}}
  ▼
server.py::call_tool() → _find_campgrounds("grca", 20)
  ▼
src/nps.py::client.get_campgrounds("grca", 20)
  │  _get("/campgrounds", {"parkCode": "grca", "limit": "20"})
  ▼
  │  [Campground(...), ...]
  ▼
  │  Format: 🏕️ **Mather Campground**
  │           💰 Nightly Fee: $18
  │           🔗 Reserve link
  │           🚻 Toilets: Flush · 🚰 Water: Potable
```

## Data flow

```
User Query
   │
   ▼
┌──────────────────────────────────┐
│   MCP Client (JSON-RPC)          │
│   "What's happening at Yell?"   │
└──────────────┬───────────────────┘
               │
               ▼
┌──────────────────────────────────┐
│   server.py / call_tool()        │
│   → dispatch by tool name        │
└──────────────┬───────────────────┘
               │
               ▼
┌──────────────────────────────────┐
│   NPSClient._get()               │
│   → HTTPS GET → NPS API          │
│   → JSON response                │
└──────────────┬───────────────────┘
               │
               ▼
┌──────────────────────────────────┐
│   Pydantic model validation      │
│   → Park / ParkAlert / Campground│
└──────────────┬───────────────────┘
               │
               ▼
┌──────────────────────────────────┐
│   _formatting functions          │
│   → Markdown + emoji text        │
└──────────────┬───────────────────┘
               │
               ▼
┌──────────────────────────────────┐
│   TextContent response           │
│   → back to MCP Client           │
└──────────────────────────────────┘
               │
               ▼
User sees: ⚠️ Current alerts for YELL:
           ⚠️ Trail closures...
           📅 Upcoming events...
```

## Module dependency graph

```
server.py
  ├── src/nps.py
  │     ├── src/models.py
  │     └── httpx (stdlib + external)
  ├── src/models.py
  ├── mcp.server (external)
  │     └── mcp.types
  └── dotenv (external)

tests/test_trailsmart.py
  ├── server.py
  ├── src/nps.py
  └── pytest + pytest-asyncio
```

## Key paths

| Entry point → endpoint | Tools called | API endpoints hit |
|---|---|---|
| `search_parks` | `_search_parks` → `NPSClient.search_parks` | `GET /parks?q=&stateCode=` |
| `get_park_details` | `_get_park_details` → `NPSClient.get_park_details` | `GET /parks?parkCode=` |
| `get_alerts` | `_get_park_alerts` → `NPSClient.get_alerts` | `GET /alerts?parkCode=` |
| `find_campgrounds` | `_find_campgrounds` → `NPSClient.get_campgrounds` | `GET /campgrounds?parkCode=` |
| `get_park_events` | `_get_park_events` → `NPSClient.get_events` | `GET /events?parkCode=` |
| `list_activities` | `_list_activities` → `NPSClient.get_activities` | `GET /activities` |