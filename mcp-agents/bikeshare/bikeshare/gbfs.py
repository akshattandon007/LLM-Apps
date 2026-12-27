#!/usr/bin/env python3
"""bikeshare/gbfs.py — GBFS API client.

Fetches station information and real-time status from any GBFS-compliant system.
No API key required.
"""

from typing import Any

import httpx


async def fetch_city_stations(gbfs_url: str) -> list[dict[str, Any]]:
    """Fetch ALL stations with merged real-time availability for a city.

    1. Load gbfs.json -> discover feed URLs
    2. Load station_information -> get static details (name, lat, lon, capacity)
    3. Load station_status -> get real-time availability (bikes, docks)
    4. Merge by station_id
    """
    async with httpx.AsyncClient(timeout=15.0) as client:
        # Step 1: Discover feeds
        gbfs_resp = await _fetch_json(client, gbfs_url)
        feeds = _extract_feeds(gbfs_resp)

        info_url = feeds.get("station_information")
        status_url = feeds.get("station_status")

        if not info_url or not status_url:
            # Some systems use english variants
            info_url = info_url or feeds.get("station_information.en")
            status_url = status_url or feeds.get("station_status.en")

        if not info_url or not status_url:
            raise ValueError(
                "GBFS feed missing required 'station_information' and 'station_status' feeds. "
                f"Available: {list(feeds.keys())}",
            )

        # Step 2 & 3: Fetch both in parallel
        info_task = _fetch_json(client, info_url)
        status_task = _fetch_json(client, status_url)
        info_data, status_data = await info_task, await status_task

    # Step 4: Merge
    stations_info = _extract_stations(info_data)
    stations_status = _extract_stations(status_data)

    # Build a lookup by station_id
    status_by_id = {s["station_id"]: s for s in stations_status if "station_id" in s}

    merged = []
    for info in stations_info:
        sid = info.get("station_id")
        if not sid:
            continue
        status = status_by_id.get(sid, {})
        merged.append(
            {
                "station_id": sid,
                "name": info.get("name", "Unknown"),
                "short_name": info.get("short_name"),
                "lat": info.get("lat"),
                "lon": info.get("lon"),
                "capacity": info.get("capacity"),
                "address": info.get("address"),
                "region_id": info.get("region_id"),
                **{
                    k: status.get(k)
                    for k in [
                        "num_bikes_available",
                        "num_ebikes_available",
                        "num_bikes_disabled",
                        "num_docks_available",
                        "num_docks_disabled",
                        "is_installed",
                        "is_renting",
                        "is_returning",
                        "last_reported",
                    ]
                },
            }
        )

    return merged


# ── Internal helpers ──────────────────────────────────────


async def _fetch_json(client: httpx.AsyncClient, url: str) -> dict:
    """Fetch a JSON payload from a URL."""
    resp = await client.get(url, headers={"User-Agent": "BikeShare-MCP/1.0"})
    resp.raise_for_status()
    return resp.json()


def _extract_feeds(gbfs_data: dict) -> dict[str, str]:
    """Extract feed URLs from a GBFS gbfs.json response.

    GBFS v1.0: data. feeds -> list of {name, url}
    GBFS v2.0+: data.{lang}.feeds -> list of {name, url}
    Returns a dict of feed_name -> url.
    """
    data = gbfs_data.get("data", {})
    feeds = {}

    if "feeds" in data:
        # GBFS v1.0: direct feeds list
        feed_list = data["feeds"]
    else:
        # GBFS v2.0+: language-keyed
        for key in data:
            if isinstance(data[key], dict) and "feeds" in data[key]:
                feed_list = data[key]["feeds"]
                break
        else:
            return feeds

    for feed in feed_list:
        if "name" in feed and "url" in feed:
            feeds[feed["name"]] = feed["url"]

    return feeds


def _extract_stations(data: dict) -> list[dict]:
    """Extract station list from a station_information or station_status response.

    GBFS v1.0: data.stations
    GBFS v2.0+: data.{lang}.stations
    """
    payload = data.get("data", {})
    if "stations" in payload:
        return payload["stations"]
    for key in payload:
        if isinstance(payload[key], dict) and "stations" in payload[key]:
            return payload[key]["stations"]
    return []
