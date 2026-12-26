# Decisions.md — brewfinder

## 1. Use Open Brewery DB as the data source
**Decision:** Use the free Open Brewery DB API (api.openbrewerydb.org) as the sole data source.
**Rejected:** USDA Farmers Market API (requires API key application process); TheCocktailDB (requires API key); Ticketmaster Discovery API (requires key, rate-limited). Open Brewery DB requires zero authentication and has generous rate limits.
**Why:** Zero-auth, no API key needed, well-documented, stable REST API with good coverage of US breweries.

## 2. Build as an MCP server using the `mcp` Python package
**Decision:** Use the official `mcp` Python SDK to implement the server with stdio transport.
**Rejected:** Build as a standalone CLI tool (wouldn't integrate with AI agents); build as a FastAPI HTTP server (adds deployment complexity for no benefit since MCP handles transport). The stdio transport makes it immediately compatible with any MCP client.
**Why:** The `mcp` package provides the standard protocol implementation, making the server instantly usable by any MCP-compatible AI agent.

## 3. Expose 5 tools covering the main search dimensions
**Decision:** Provide `find_breweries_by_city`, `find_breweries_by_zip`, `search_breweries`, `get_brewery_by_id`, and `find_breweries_near_coordinates`.
**Rejected:** Single "search" tool with complex parameter combinations (harder for LLMs to use correctly); exposing raw API CRUD (unnecessary complexity). 5 orthogonal tools cover every likely user request path.
**Why:** Each tool maps to a natural language query pattern users actually ask ("find breweries in Portland", "what's near me?", "look up this brewery I heard about").

## 4. Client-side coordinate filtering for proximity search
**Decision:** Fetch a large batch of breweries and filter by Haversine distance client-side.
**Rejected:** Implementing a PostGIS or spatial database dependency (massive overhead for a simple lookup); relying on an external geocoding API (latency, key requirements). The Haversine formula is mathematically exact enough for sub-50-mile radii and requires zero infrastructure.
**Why:** Open Brewery DB doesn't natively support coordinate-based queries. Fetching 200 breweries and filtering in Python is fast (<500ms) and requires no extra services.

## 5. Markdown-formatted output for agent consumption
**Decision:** Return formatted Markdown text with brewery name, type, address, phone, website, and OpenStreetMap link.
**Rejected:** Returning raw JSON (harder for the agent to read and present); returning HTML (not standard MCP content type). Markdown renders well in both text and rich UIs.
**Why:** Agents can present Markdown directly to users, and the structured format makes key details easy to extract.

## 6. Async HTTP with httpx
**Decision:** Use `httpx.AsyncClient` for all API calls.
**Rejected:** `requests` library (blocking, would stall the async MCP event loop); `aiohttp` (more complex API, less widespread). httpx provides async with a familiar requests-like API.
**Why:** MCP servers are async-native. httpx keeps the code simple while properly integrating with the event loop.

## 7. Brewery dataclass for structured representation
**Decision:** Define a `Brewery` dataclass with a `from_dict` factory and `summary()` formatter.
**Rejected:** Using raw dicts throughout (no type safety, scattered formatting logic); using Pydantic models (heavy dependency for a simple data shape). Dataclass is lightweight and self-documenting.
**Why:** A dataclass enforces schema, centralizes formatting, and makes the code easier to reason about.

## 8. Self-contained single-file server
**Decision:** Keep the entire server in one `server.py` file.
**Rejected:** Splitting into multiple modules (api/, models/, tools/) — over-engineering for a ~400-line server. A single file is easier to deploy, audit, and modify.
**Why:** Until the server grows beyond ~800 lines, a single file reduces cognitive overhead and simplifies packaging.

## 9. Limit parameter capped at 50
**Decision:** Cap user-provided `limit` at 50 to avoid excessive API calls.
**Rejected:** No limit (risk of pulling 200+ results per query, slow responses); hard-coded at 10 (inflexible for users wanting more results). 50 is the API's own max per_page, and keeps response time under 1 second.
**Why:** Prevents abuse while giving users enough results for a meaningful search.

## 10. Brewery type labels humanized
**Decision:** Convert raw API values like "micro", "regional", "brewpub" to title-cased readable form ("Micro", "Regional", "Brewpub").
**Rejected:** Displaying raw API values (confusing for end users); mapping to emoji icons (not all platforms render consistently). Simple title-case transformation with underscore replacement is clean and universal.
**Why:** The API's snake_case types are developer-facing. Title-case makes them immediately understandable to end users.