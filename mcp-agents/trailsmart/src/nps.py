"""NPS API client — wraps National Park Service REST API.

API docs: https://www.nps.gov/subjects/developer/api-documentation.htm
Free tier: DEMO_KEY (1,000 req/hr) — set NPS_API_KEY in .env for a real key.
"""

from __future__ import annotations

import logging
import os
from typing import Any, Self

import httpx

from src.models import Campground, Park, ParkAlert, ParkEvent

log = logging.getLogger("trailsmart")

BASE_URL = "https://developer.nps.gov/api/v1"

# 60 req/min for DEMO_KEY, generous but we add a small delay
_DEMO_RATE_LIMIT_DELAY = 0.2  # seconds between calls with DEMO_KEY


class NPSClient:
    """Async HTTP client for the NPS API."""

    def __init__(self) -> None:
        self.api_key = os.getenv("NPS_API_KEY", "DEMO_KEY")
        self._client: httpx.AsyncClient | None = None
        self._is_demo = self.api_key == "DEMO_KEY"

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            headers = {"User-Agent": "TrailSmart-MCP/1.0", "X-Api-Key": self.api_key}
            self._client = httpx.AsyncClient(
                base_url=BASE_URL, headers=headers, timeout=15.0
            )
        return self._client

    async def _get(
        self, path: str, params: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        client = await self._get_client()
        if params is None:
            params = {}
        params["api_key"] = self.api_key
        params["limit"] = params.get("limit", "50")

        log.debug("GET %s %s", path, params)
        resp = await client.get(path, params=params)
        resp.raise_for_status()
        data: dict[str, Any] = resp.json()
        return data

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.close()

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    # ── Parks ──────────────────────────────────────────────────────────

    async def search_parks(
        self,
        query: str | None = None,
        state_code: str | None = None,
        park_code: str | None = None,
        limit: int = 50,
        start: int = 0,
    ) -> list[Park]:
        """Search parks by text query, state, or park code."""
        params: dict[str, Any] = {"limit": str(min(limit, 100)), "start": str(start)}
        if query:
            params["q"] = query
        if state_code:
            params["stateCode"] = state_code.upper()
        if park_code:
            params["parkCode"] = park_code.lower()

        data = await self._get("/parks", params)
        return [Park(**item) for item in data.get("data", [])]

    async def get_park_details(self, park_code: str) -> Park | None:
        """Get full details for a single park by its code (e.g. 'yell')."""
        data = await self._get("/parks", {"parkCode": park_code.lower(), "limit": "1"})
        items = data.get("data", [])
        if not items:
            return None
        return Park(**items[0])

    # ── Alerts ─────────────────────────────────────────────────────────

    async def get_alerts(
        self,
        park_code: str | None = None,
        limit: int = 50,
    ) -> list[ParkAlert]:
        """Get current alerts for a park (or all parks)."""
        params: dict[str, Any] = {"limit": str(min(limit, 100))}
        if park_code:
            params["parkCode"] = park_code.lower()

        data = await self._get("/alerts", params)
        return [ParkAlert(**item) for item in data.get("data", [])]

    # ── Campgrounds ────────────────────────────────────────────────────

    async def get_campgrounds(
        self,
        park_code: str | None = None,
        limit: int = 50,
        start: int = 0,
    ) -> list[Campground]:
        """Get campgrounds, optionally filtered by park code."""
        params: dict[str, Any] = {"limit": str(min(limit, 100)), "start": str(start)}
        if park_code:
            params["parkCode"] = park_code.lower()

        data = await self._get("/campgrounds", params)
        return [Campground(**item) for item in data.get("data", [])]

    # ── Events ─────────────────────────────────────────────────────────

    async def get_events(
        self,
        park_code: str | None = None,
        limit: int = 50,
        start: int = 0,
    ) -> list[ParkEvent]:
        """Get upcoming events at parks."""
        params: dict[str, Any] = {
            "limit": str(min(limit, 100)),
            "start": str(start),
        }
        if park_code:
            params["parkCode"] = park_code.lower()

        data = await self._get("/events", params)
        return [ParkEvent(**item) for item in data.get("data", [])]

    # ── Activity / Topic lookups ───────────────────────────────────────

    async def get_activities(self) -> list[dict[str, str]]:
        """List all recognised activity categories."""
        data = await self._get("/activities", {"limit": "100"})
        return data.get("data", [])

    async def find_parks_by_activity(
        self,
        activity_id: str,
        limit: int = 50,
    ) -> list[Park]:
        """Find parks that offer a specific activity."""
        params: dict[str, Any] = {
            "limit": str(min(limit, 100)),
            "activityCode": [activity_id],
            "q": "",
        }
        data = await self._get("/parks", params)
        return [Park(**item) for item in data.get("data", [])]
