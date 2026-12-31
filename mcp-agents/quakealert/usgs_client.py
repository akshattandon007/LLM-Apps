"""
USGS Earthquake API client.

Wraps the USGS Earthquake Hazards Program REST API:
  https://earthquake.usgs.gov/fdsnws/event/1/

All endpoints are free and require no authentication.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

import httpx

BASE_URL = "https://earthquake.usgs.gov/fdsnws/event/1"

# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------


@dataclass
class EarthquakeEvent:
    """A single earthquake event returned by the USGS API."""

    id: str
    magnitude: float
    place: str
    time: int  # Unix timestamp (ms)
    updated: int  # Unix timestamp (ms)
    latitude: float
    longitude: float
    depth_km: float
    url: str  # USGS detail page
    detail_url: str  # USGS GeoJSON detail URL
    tsunami_warning: bool
    felt_reports: int | None = None
    cdi: float | None = None  # Community determined intensity
    mmi: float | None = None  # Maximum estimated intensity
    alert_level: str | None = None  # "green", "yellow", "orange", "red"
    significance: int = 0  # "sig" — a number from 0-1000
    status: str = "automatic"  # "automatic", "reviewed"

    @property
    def time_formatted(self) -> str:
        """Return human-readable UTC time string."""
        return time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(self.time / 1000))

    @property
    def magnitude_label(self) -> str:
        """Descriptive magnitude category."""
        mag = self.magnitude
        if mag < 2.5:
            return "Micro"
        if mag < 4.0:
            return "Minor"
        if mag < 5.0:
            return "Light"
        if mag < 6.0:
            return "Moderate"
        if mag < 7.0:
            return "Strong"
        if mag < 8.0:
            return "Major"
        return "Great"

    @staticmethod
    def from_geojson(feature: dict[str, Any]) -> "EarthquakeEvent":
        """Parse a GeoJSON feature into an EarthquakeEvent."""
        props = feature.get("properties", {})
        coords = feature.get("geometry", {}).get("coordinates", [0, 0, 0])
        return EarthquakeEvent(
            id=feature.get("id", ""),
            magnitude=props.get("mag", 0.0),
            place=props.get("place", "Unknown location"),
            time=props.get("time", 0),
            updated=props.get("updated", 0),
            latitude=coords[1],
            longitude=coords[0],
            depth_km=coords[2],
            url=props.get("url", ""),
            detail_url=props.get("detail", ""),
            tsunami_warning=props.get("tsunami", 0) == 1,
            felt_reports=props.get("felt"),
            cdi=props.get("cdi"),
            mmi=props.get("mmi"),
            alert_level=props.get("alert"),
            significance=props.get("sig", 0),
            status=props.get("status", "automatic"),
        )


@dataclass
class EarthquakeStats:
    """Summary statistics for a set of earthquakes."""

    total: int
    min_magnitude: float
    max_magnitude: float
    avg_magnitude: float
    largest_event: EarthquakeEvent | None = None
    with_tsunami_warning: int = 0
    time_range_hours: float = 24.0


# ---------------------------------------------------------------------------
# API client
# ---------------------------------------------------------------------------


class USGSClient:
    """HTTP client for the USGS Earthquake API."""

    def __init__(self, timeout: float = 15.0) -> None:
        self._client = httpx.Client(timeout=httpx.Timeout(timeout))

    def close(self) -> None:
        self._client.close()

    # -- Public helpers ----------------------------------------------------

    def get_event(self, event_id: str) -> EarthquakeEvent | None:
        """Fetch a single event by its USGS ID (e.g. 'us7000n0z1')."""
        resp = self._client.get(f"{BASE_URL}/query", params={"eventid": event_id, "format": "geojson"})
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        data = resp.json()
        if "features" not in data or len(data["features"]) == 0:
            return None
        return EarthquakeEvent.from_geojson(data["features"][0])

    def query(
        self,
        latitude: float | None = None,
        longitude: float | None = None,
        max_radius_km: float | None = None,
        min_magnitude: float = 0,
        max_magnitude: float | None = None,
        start_time: str | None = None,
        end_time: str | None = None,
        limit: int = 20,
        order_by: str = "time",
    ) -> list[EarthquakeEvent]:
        """
        Query earthquake events with flexible filters.

        Parameters
        ----------
        latitude, longitude : float, optional
            Centre point for a geographic search.
        max_radius_km : float, optional
            Search radius in km (required if lat/lon given).
        min_magnitude : float
            Minimum magnitude filter (default 0).
        max_magnitude : float, optional
            Maximum magnitude filter.
        start_time, end_time : str, optional
            ISO-8601 time range (e.g. "2026-01-01").
        limit : int
            Max results (default 20, max 20000).
        order_by : str
            Sort field: "time" (default), "magnitude", "significance".
        """
        params: dict[str, Any] = {
            "format": "geojson",
            "minmagnitude": min_magnitude,
            "limit": min(limit, 20000),
            "orderby": order_by,
        }

        if latitude is not None and longitude is not None:
            params["latitude"] = latitude
            params["longitude"] = longitude
            if max_radius_km is not None:
                params["maxradiuskm"] = max_radius_km

        if max_magnitude is not None:
            params["maxmagnitude"] = max_magnitude
        if start_time:
            params["starttime"] = start_time
        if end_time:
            params["endtime"] = end_time

        resp = self._client.get(f"{BASE_URL}/query", params=params)
        resp.raise_for_status()
        data = resp.json()
        return [EarthquakeEvent.from_geojson(f) for f in data.get("features", [])]

    def recent_quakes(
        self,
        latitude: float | None = None,
        longitude: float | None = None,
        radius_km: float = 200,
        min_magnitude: float = 2.5,
        days: int = 1,
        limit: int = 20,
    ) -> list[EarthquakeEvent]:
        """
        Convenience: recent earthquakes near a location or globally.

        If lat/lon omitted, returns global results.
        """
        import datetime

        start = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)).strftime(
            "%Y-%m-%d"
        )
        return self.query(
            latitude=latitude,
            longitude=longitude,
            max_radius_km=radius_km if latitude is not None else None,
            min_magnitude=min_magnitude,
            start_time=start,
            limit=limit,
            order_by="magnitude",
        )

    def significant_quakes(self, days: int = 7) -> list[EarthquakeEvent]:
        """Fetch 'significant' earthquakes (typically M4.5+ or felt events)."""
        return self.recent_quakes(min_magnitude=4.5, days=days, limit=50)

    def compute_stats(self, events: list[EarthquakeEvent]) -> EarthquakeStats:
        """Compute summary statistics for a list of events."""
        if not events:
            return EarthquakeStats(total=0, min_magnitude=0, max_magnitude=0, avg_magnitude=0)

        magnitudes = [e.magnitude for e in events]
        tsunami_count = sum(1 for e in events if e.tsunami_warning)
        largest = max(events, key=lambda e: e.magnitude)

        return EarthquakeStats(
            total=len(events),
            min_magnitude=min(magnitudes),
            max_magnitude=max(magnitudes),
            avg_magnitude=sum(magnitudes) / len(magnitudes),
            largest_event=largest,
            with_tsunami_warning=tsunami_count,
        )


# Module-level singleton (for convenience)
_default_client: USGSClient | None = None


def get_client() -> USGSClient:
    global _default_client
    if _default_client is None:
        _default_client = USGSClient()
    return _default_client
