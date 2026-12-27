#!/usr/bin/env python3
"""Debug the geocode module step by step."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from geocode import _rate_limited_request, NOMINATIM_URL
import urllib.parse

# Build the URL the same way
params = urllib.parse.urlencode({
    "q": "90210",
    "format": "json",
    "limit": 1,
    "countrycodes": "US",
    "addressdetails": "0",
})
url = f"{NOMINATIM_URL}?{params}"
print(f"URL: {url}")

data = _rate_limited_request(url)
print(f"Data: {data}")
print(f"Type: {type(data)}")
if data:
    print(f"Length: {len(data)}")
    print(f"First: {data[0]}")
else:
    print("data is None or empty")
