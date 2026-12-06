# Decisions — BikeShare MCP Server

## 1. GBFS over proprietary APIs
**Decision:** Use the open GBFS (General Bikeshare Feed Specification) standard.
**Rejected:** Individual city APIs (Citi Bike API, Divvy API, etc.) — would require per-city auth, rate limits, and maintenance. GBFS unifies 300+ systems under one protocol.
**Why:** Zero auth, public data, one client covers all cities.

## 2. Built-in city list vs. dynamic discovery
**Decision:** Hard-code a curated list of 30+ cities with known GBFS URLs.
**Rejected:** Dynamic discovery via Mobility Database API (another dependency, could be unreliable), or requiring users to find GBFS URLs themselves (too complex).
**Why:** 30 major cities covers 95%+ of real use cases. Users get instant value.

## 3. FastMCP framework vs. low-level MCP Server
**Decision:** Use `mcp.server.fastmcp.FastMCP` decorator-based API.
**Rejected:** Low-level `Server` class (more boilerplate, error-prone), third-party frameworks like LangChain or CrewAI MCP adapters.
**Why:** FastMCP is concise, well-documented, and the official MCP Python SDK. Decorator pattern maps 1:1 to tools.

## 4. Async httpx vs. requests
**Decision:** Use `httpx.AsyncClient` for concurrent feed fetching.
**Rejected:** `requests` (blocking, sequential), `aiohttp` (more complex setup).
**Why:** Fetching station_info and station_status in parallel cuts response time in half. httpx is async-native and already available.

## 5. Merge stations by station_id at the server level
**Decision:** Fetch both station_information (static) and station_status (dynamic), then merge by station_id.
**Rejected:** Expose raw feeds and let the client merge (forces every client to implement the same logic), or fetch only station_status (no names/locations).
**Why:** The merge is deterministic and server-side is the right abstraction boundary.

## 6. GBFS v1/v2 auto-detection
**Decision:** Parse both v1 (data.feeds.stations) and v2+ (data.{lang}.feeds, data.{lang}.stations) formats transparently.
**Rejected:** Support only v2 (breaks older systems like DC Capital Bikeshare), or require version negotiation.
**Why:** Different cities run different GBFS versions. Auto-detection means zero config for the user.

## 7. Haversine distance formula for nearby search
**Decision:** Implement Haversine formula locally.
**Rejected:** PostGIS/PostgreSQL (overkill for an MCP server), GeoPy dependency (adds install complexity), sending raw data to an external geocoding API.
**Why:** Haversine is ~10 lines of pure math, accurate enough for kilometer-scale bike station searches.

## 8. Tool names: `get_city_stations`, `find_nearby`, `get_station_details`
**Decision:** Descriptive, action-prefixed tool names.
**Rejected:** Short names like `stations`, `nearby`, `detail` (too ambiguous), or namespaced names like `bikeshare.stations` (FastMCP doesn't support dot namespacing cleanly).
**Why:** LLMs understand action-verb-prefixed names better. The names read naturally in tool-calling scenarios.

## 9. Markdown-formatted string responses
**Decision:** Return formatted Markdown strings with emoji indicators.
**Rejected:** Return raw JSON (harder for LLMs to present nicely), or return structured Result objects (FastMCP text content is simpler).
**Why:** MCP tools return text content. Markdown with 🚲⚡🅿️ emojis makes the output immediately usable by the LLM to present to end users.

## 10. `list_cities` returns static text from curated list
**Decision:** The list of cities is baked into the source and returned as formatted text.
**Rejected:** Dynamic list from API (unnecessary HTTP call for static data), or separate resource endpoint (adds complexity).
**Why:** The curated list is defined at build time. Returning it directly avoids a network call and is always available.

## 11. httpx timeout of 15 seconds
**Decision:** Set a 15-second timeout on all outgoing HTTP requests.
**Rejected:** Infinite timeout (risk of hanging), 5 seconds (too tight for some GBFS feeds), 30 seconds (too slow for real-time convo).
**Why:** 15 seconds balances reliability with responsiveness. Most GBFS feeds respond in 2-5 seconds.

## 12. MCP over stdio transport
**Decision:** Use `stdio` transport as the default (and only) transport.
**Rejected:** SSE/HTTP transport (requires a running server, harder to configure in MCP clients), WebSocket.
**Why:** stdio is the standard MCP transport. It works with Claude Desktop, Cline, and every major MCP client without port management.

## 13. `pytest-asyncio` for testing
**Decision:** Use `pytest` with `asyncio_mode = "auto"` for async test support.
**Rejected:** `unittest` with `IsolatedAsyncioTestCase` (more verbose), no async tests (miss integration coverage).
**Why:** Auto mode lets async tests work without decorators. Integration tests hit real GBFS APIs to verify the client works.