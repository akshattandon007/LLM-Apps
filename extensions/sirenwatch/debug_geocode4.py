#!/usr/bin/env python3
"""Test _rate_limited_request directly."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from geocode import _rate_limited_request, NOMINATIM_URL
import urllib.parse

# Reset the internal state
import geocode
geocode._last_request = 0.0

params = urllib.parse.urlencode({
    "q": "90210",
    "format": "json",
    "limit": 1,
    "countrycodes": "US",
    "addressdetails": "0",
})
url = f"{NOMINATIM_URL}?{params}"
print(f"URL: {url}")
print(f"_last_request before: {geocode._last_request}")

data = _rate_limited_request(url)
print(f"_last_request after: {geocode._last_request}")
print(f"Data: {data}")
