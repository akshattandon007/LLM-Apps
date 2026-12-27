"""
NWS API client for SirenWatch.

Uses the public National Weather Service API (api.weather.gov).
No API key required — free for non-commercial use.
See: https://www.weather.gov/documentation/services-web-api
"""

import json
import urllib.request
import urllib.error
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


class NWS_APIError(Exception):
    """Raised when the NWS API returns an error or is unreachable."""


@dataclass
class Alert:
    """A single NWS alert."""
    id: str
    event: str
    headline: Optional[str] = None
    description: Optional[str] = None
    instruction: Optional[str] = None
    severity: str = "Unknown"
    area: str = ""
    expires: Optional[str] = None
    sender_name: Optional[str] = None
    response_type: Optional[str] = None
    urgency: Optional[str] = None
    categories: list[str] = field(default_factory=list)

    @classmethod
    def from_nws_dict(cls, feature: dict) -> "Alert":
        props = feature.get("properties", {})
        return cls(
            id=props.get("id", ""),
            event=props.get("event", "Unknown Event"),
            headline=props.get("headline"),
            description=props.get("description"),
            instruction=props.get("instruction"),
            severity=props.get("severity", "Unknown"),
            area=props.get("areaDesc", ""),
            expires=props.get("expires"),
            sender_name=props.get("senderName"),
            response_type=props.get("responseType"),
            urgency=props.get("urgency"),
            categories=props.get("categories", []),
        )


NWS_BASE = "https://api.weather.gov"
_USER_AGENT = "SirenWatch/1.0 (emergency alert checker; sirenwatch@local)"


def _nws_get(path: str, params: Optional[dict] = None) -> dict:
    """Make a GET request to the NWS API."""
    if params:
        qs = "&".join(f"{k}={urllib.parse.quote(str(v))}" for k, v in params.items())
        url = f"{NWS_BASE}{path}?{qs}"
    else:
        url = f"{NWS_BASE}{path}"

    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": _USER_AGENT,
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:500]
        raise NWS_APIError(f"HTTP {e.code} from NWS: {body}") from e
    except urllib.error.URLError as e:
        raise NWS_APIError(f"Network error contacting NWS: {e.reason}") from e
    except json.JSONDecodeError as e:
        raise NWS_APIError(f"Invalid JSON from NWS: {e}") from e


def fetch_alerts_by_point(lat: float, lng: float) -> list[Alert]:
    """
    Fetch active alerts near a geographic point.
    Uses the NWS /alerts/active?point= endpoint.
    """
    data = _nws_get("/alerts/active", params={"point": f"{lat},{lng}"})
    features = data.get("features", [])
    return [Alert.from_nws_dict(f) for f in features]


def fetch_alerts_by_zone(zone_id: str) -> list[Alert]:
    """
    Fetch active alerts for a specific NWS forecast zone.
    Zone IDs look like 'CAZ511' (county/forecast zone).
    """
    data = _nws_get(f"/alerts/active/zone/{zone_id}")
    features = data.get("features", [])
    return [Alert.from_nws_dict(f) for f in features]


def fetch_all_active_alerts() -> list[Alert]:
    """
    Fetch ALL currently active alerts across the US.
    Returns a list of Alert objects.
    """
    data = _nws_get("/alerts/active")
    features = data.get("features", [])
    return [Alert.from_nws_dict(f) for f in features]


def fetch_alert_by_id(alert_id: str) -> Optional[Alert]:
    """
    Fetch a single alert by its NWS ID.
    Returns None if not found.
    """
    try:
        data = _nws_get(f"/alerts/{alert_id}")
        if "properties" in data:
            return Alert.from_nws_dict(data)
    except NWS_APIError:
        pass
    return None
