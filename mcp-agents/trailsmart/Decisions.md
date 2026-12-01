# Decisions — TrailSmart

## Why was this project started?
The rota hit MCP Agents day. National parks are a universally loved topic, the NPS API is free and feature-rich, and no existing agent in the repo covers outdoor recreation or public lands. It solves a real problem: planning a national park visit involves up to 5 websites (alerts, campgrounds, fees, events, directions). TrailSmart unifies it all under one conversational interface.

---

## Decision 1: MCP server over CLI or web app
**Chosen:** MCP server (stdio transport).  
**Rejected:** CLI tool, Flask/FastAPI web app, Discord bot.  
**Why:** The directive says "MCP Agents" for today's rota slot. MCP servers integrate with any MCP-aware client (Claude Desktop, Cline, custom tools) — broader reach than a standalone CLI. A web app would add UI complexity with no MCP benefit.

## Decision 2: Single-file server vs modular package
**Chosen:** Modular package (`server.py` + `src/nps.py` + `src/models.py`).  
**Rejected:** Monolithic `server.py`, or split-everything-into-10-files.  
**Why:** MCP tool definitions change infrequently; the API client and models change with API evolution. Three files keep the mental model clean: 1) MCP surface, 2) API integration, 3) type definitions. Fewer than 3 modules would bundle concerns; more would over-split for a 500-line project.

## Decision 3: NPS API with DEMO_KEY support
**Chosen:** Free tier (DEMO_KEY, 1,000 req/hr) baked in as default.  
**Rejected:** Requiring users to register for a key; using a paid API.  
**Why:** Zero-friction first run. The NPS API is one of the few government APIs that doesn't rate-limit DEMO_KEY aggressively (60 req/min). For personal/LLM use, 1,000 req/hr is generous. Power users can set `NPS_API_KEY` in `.env`.

## Decision 4: httpx over aiohttp or requests
**Chosen:** `httpx.AsyncClient`.  
**Rejected:** `aiohttp` (heavier dep, different API), `requests` (blocking — blocks the MCP event loop).  
**Why:** httpx is already in the Python ecosystem, has an async API that mirrors requests, and is the established pattern in the repo (used by WhatToWatch, FoodScope, etc.).

## Decision 5: Text-only tool output over structured JSON
**Chosen:** Rich markdown text with emojis.  
**Rejected:** Returning raw JSON/dict; returning HTML.  
**Why:** MCP clients display `TextContent` as-is. Markdown with emojis (🏕️, ⚠️, 📅) is human-readable in chat and structured enough for LLMs to parse. Raw JSON would require clients/LLMs to pretty-print. HTML is overkill and not portable.

## Decision 6: Async context manager (`async with NPSClient()`)
**Chosen:** NPSClient implements `__aenter__`/`__aexit__`.  
**Rejected:** Manual `client = NPSClient()` / `client.close()` everywhere.  
**Why:** Every tool handler opens a fresh client per request (ensuring no cross-request state leaks). Context managers are idiomatic and prevent close-due-to-exception leaks. The trade-off is one TCP connection per request instead of connection pooling — acceptable since NPS calls are <200ms.

## Decision 7: Pydantic models with field aliases over raw dicts
**Chosen:** Full Pydantic models (`Park`, `Alert`, `Campground`, etc.) with `alias` mappings.  
**Rejected:** Using raw `dict[str, Any]` responses; using dataclasses.  
**Why:** Pydantic validates and transforms API snake_case → Python snake_case automatically. Raw dicts would require caller-side key lookups and lack type safety. Dataclasses lack validation and serialization hooks. Some response fields are optional or missing — Pydantic handles that gracefully.

## Decision 8: Prompt template for trip planning
**Chosen:** One built-in prompt (`plan_park_visit`) that chains multiple tools.  
**Rejected:** No prompts; separate prompts per tool.  
**Why:** The prompt shows users how to combine tools (details + alerts + campgrounds + events) into a coherent trip plan. It's both a feature and a usage example. One prompt keeps complexity low — users who want granular control just call tools directly.

## Decision 9: ParkEvent fields typed as `str | list`
**Chosen:** `times: str | list`, `tags: str | list`.  
**Rejected:** Strict `str` type; forcing model-level preprocessing.  
**Why:** The NPS API returns `times` and `tags` as lists in some responses but strings in others. A union type lets Pydantic accept both without data loss. Strict `str` would fail validation on the first list-value response (discovered during testing).

## Decision 10: 5 tools instead of 8
**Chosen:** 5 atomic data tools + 1 listing tool = 6 tools.  
**Rejected:** Splitting `get_park_details` into 3 tools (description/fees/hours); merging everything into 2 tools.  
**Why:** 6 tools is the sweet spot — each does one thing the user would logically ask for ("What's the weather?", "Are there alerts?", "Where can I camp?"). More would overwhelm the tool list; fewer would force multi-step workflows.

## Decision 11: Test with live API (not mocks)
**Chosen:** Integration tests hitting the real NPS API.  
**Rejected:** Mocking HTTP responses; requiring a test key.  
**Why:** The NPS API with DEMO_KEY is free and fast (~200ms per call). Mock tests catch code bugs but not API changes (field renames, new required fields). Live tests caught `ParkEvent` requiring `str | list` types — mocks would have hidden that. Trade-off: tests are slightly slower (13s for 20 tests) and need internet.

## Decision 12: No local caching layer
**Chosen:** Every tool call fetches fresh data from the NPS API.  
**Rejected:** In-memory cache, disk cache, or SQLite intermediary.  
**Why:** Park alerts change hourly; campground availability is real-time. Caching would serve stale data for a marginal speed gain (NPS API responds in <200ms). If latency becomes an issue, a TTL cache can be added later without API changes.

## Decision 13: Repo structure under `mcp-agents/trailsmart/`
**Chosen:** Standalone directory matching the repo convention.  
**Rejected:** Adding to `ai-agents/` or `extensions/`; splitting across multiple packages.  
**Why:** It's an MCP server serving NPS data — `mcp-agents/` is the correct category. The directory structure mirrors existing agents (`what-to-watch/`, `foodscope/`, `gradpath/`): flat `server.py` + `src/` + `tests/`.

## Decision 14: `dotenv` for optional env vars
**Chosen:** `python-dotenv` loaded if `.env` exists.  
**Rejected:** Hard-coded API key; env vars only.  
**Why:** It's the repo convention (all existing MCP agents use this pattern). `load_dotenv()` with `exists()` check means no crash if `.env` is absent — the DEMO_KEY default works without any config.

---

**Total: 14 decisions documented**