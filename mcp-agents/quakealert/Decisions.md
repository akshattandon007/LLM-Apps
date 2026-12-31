# Decisions Log — QuakeAlert MCP

## Overview
QuakeAlert is an MCP server that provides real-time earthquake information, monitoring, and safety guidance using the USGS Earthquake API. This document records the key architectural and design decisions made during development.

---

### 1. MCP Server Framework: FastMCP vs Raw Server

**Chosen:** FastMCP (from `mcp.server.fastmcp`)
**Rejected:** Raw `mcp.server.Server` + manual tool registration, Flask/FastAPI wrapper

FastMCP provides decorator-based tool registration (`@mcp.tool()`) with automatic JSON Schema generation from type hints. Raw server requires manual tool schema construction and result formatting. FastMCP also handles stdio transport setup automatically. The rejected alternatives would add boilerplate without benefit — this server is pure tool-based (no resources, no prompts), so FastMCP's tool-focused API is the right fit.

---

### 2. Transport: stdio-only

**Chosen:** stdio transport (standard input/output)
**Rejected:** HTTP/SSE transport

All MCP servers in the LLM-Apps repo use stdio transport, and the FastMCP default is stdio. HTTP transport would add a dependency on uvicorn/asgi and complicate deployment. The MCP ecosystem convention is stdio for local tools.

---

### 3. API Client: httpx vs requests

**Chosen:** `httpx`
**Rejected:** `requests`, `urllib.request`

`httpx` is already installed in the environment and provides a modern async-compatible API. While the current implementation is synchronous, using httpx keeps the option open for async endpoints later without changing the HTTP client. The USGS API returns JSON over HTTPS — no binary streaming or chunked responses needed — so either library would work, but httpx's connection pooling is slightly more efficient for repeated queries.

---

### 4. API Data Source: USGS Earthquake Hazards Program

**Chosen:** USGS FDSN Event API (`earthquake.usgs.gov/fdsnws/event/1/`)
**Rejected:** EMSC (European-Mediterranean Seismological Centre), IRIS, Geoscience Australia

USGS is the authoritative source for global earthquake data, used by news agencies and emergency services worldwide. It requires **zero authentication** and has generous rate limits. EMSC provides similar data but is Europe-focused and has less detailed metadata. IRIS is more research-oriented. USGS's GeoJSON format is well-documented and includes all the fields needed (magnitude, location, depth, felt reports, tsunami flag).

---

### 5. Location Resolution Strategy

**Chosen:** Multi-layered fallback (lat/lon literal → known-city dict → Open-Meteo Geocoding API → default)
**Rejected:** Single geocoding provider, no fallback

Users might provide "34.05,-118.25" (coordinates), "Tokyo" (known city), or "Reykjavik" (unknown city). The strategy:
1. Try parsing as "lat,lon" coordinates directly (fast, no API call)
2. Check the built-in city dictionary (fast, no API call)
3. Call Open-Meteo Geocoding API (free, zero-auth, covers any named location)
4. Fall back to Los Angeles (seismically active area) as a sensible default

This avoids failing on typos while still supporting precise coordinate queries. The alternative (require coordinates only) would be user-hostile.

---

### 6. Safety Information: Bundled vs Fetched

**Chosen:** Bundled static content in `safety.py`
**Rejected:** Fetching from USGS/Ready.gov API, LLM-generated content

Earthquake safety guidance changes very slowly and the authoritative sources (USGS, Ready.gov, Red Cross) don't have convenient APIs for structured tips. Bundling the content means zero API calls for safety queries — the server works even if offline. The alternative (LLM-generated tips) could produce inconsistent or incorrect advice. Bundled content is curated and verified.

---

### 7. Tool Surface Design: 7 Focused Tools vs 2-3 Broad Tools

**Chosen:** 7 focused tools (nearby_quakes, quake_details, significant_quakes, quake_stats, quake_safety_tips, tsunami_risk, list_supported_locations)
**Rejected:** 2-3 broad "query_earthquake" tools with complex parameters

Smaller, single-purpose tools are easier for LLMs to discover and use correctly. Each tool has a clear purpose and sensible defaults. The alternative (fewer but more parameter-heavy tools) increases the chance of the LLM passing incorrect parameters. The 7-tool design also makes the server's capabilities more discoverable via MCP's `listTools`.

---

### 8. Response Format: Rich Markdown with Emoji

**Chosen:** Formatted Markdown strings with emoji indicators
**Rejected:** Raw JSON, plain text

MCP tools return `TextContent` which is rendered by the LLM. Rich Markdown with emoji (🔴🟠🟡 for magnitude levels, 🌊 for tsunami, 📊 for stats) makes the output immediately scannable and visually informative. JSON would require the LLM to format the response, potentially adding latency. The formatting is handled server-side so every client gets consistent output.

---

### 9. Error Handling: Graceful Messages vs Exceptions

**Chosen:** Catch exceptions and return descriptive error messages
**Rejected:** Let exceptions propagate to the MCP framework

When the USGS API is unreachable or returns an error, the server catches the exception and returns a user-friendly message ("Error fetching earthquake data: ..."). The alternative (unhandled exception → MCP error response) would be less informative and harder for the LLM to explain to the user. The pattern is consistent across all tools.

---

### 10. Test Strategy: Mocked HTTP + Unit Tests

**Chosen:** Mock httpx responses for deterministic tests + direct tool function calls
**Rejected:** Live API integration tests, end-to-end stdio tests

Mocking the HTTP layer means tests run without network access, are deterministic, and complete in milliseconds. Each test verifies a specific code path. Direct calls to tool functions (bypassing FastMCP's invocation layer) test the actual logic without needing to spin up an MCP server. The alternative (live API tests) would be flaky and rate-limited.

---

### 11. Project Structure: Flat vs Namespace Package

**Chosen:** Flat modules (`server.py`, `usgs_client.py`, `safety.py`) at package root
**Rejected:** `src/` layout, deep nesting

The server has only 3 source modules + tests. A flat structure keeps imports simple (`from usgs_client import USGSClient`) and avoids unnecessary directory nesting. The `src/` layout is better for distributable packages but QuakeAlert is deployed as a local MCP server, not published to PyPI.

---

### 12. Singleton Client Pattern

**Chosen:** Module-level singleton (`get_client()`)
**Rejected:** Create a new client per tool call, dependency injection

Creating a new `httpx.Client` per tool call would waste file descriptors and add latency (connection establishment). A singleton client reuses the connection pool across calls. The `get_client()` function lazy-initializes so the first call pays the setup cost. The rejected alternative (dependency injection) would add complexity without benefit — the server has a single dependency (USGS API) with no need for interchangeable backends.

---

### 13. Minimum Magnitude Defaults

**Chosen:** Tool-specific sensible defaults (2.5 for nearby, 4.5 for significant, 6.0 for tsunami)
**Rejected:** Single global default

Different query types have different use cases. A user asking about nearby quakes wants to know about small tremors too (M2.5+). A user asking about "significant" quakes wants notable events (M4.5+). Tsunami risk is only relevant for large quakes (M6.0+). Single default would either miss small quakes or flood significant-quake results with noise.

---

### 14. Result Limit Bounds

**Chosen:** Explicit min/max clamping (limit: min(limit, 50), days: min(days, 30))
**Rejected:** Pass user values directly to API

Clamping prevents accidentally requesting 20000 results (USGS max) which would be slow and wasteful. The limits (50 for display tools, 20000 for stats) are chosen to balance completeness with response time. The LLM user experience is degraded by excessively long responses.
