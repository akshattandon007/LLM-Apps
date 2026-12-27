#!/usr/bin/env python3
"""Debug the geocode module - catch the actual exception."""
import sys, os, time, urllib.request, json
sys.path.insert(0, os.path.dirname(__file__))

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
_USER_AGENT = "SirenWatch/1.0 (debug)"

url = "https://nominatim.openstreetmap.org/search?q=90210&format=json&limit=1&countrycodes=US&addressdetails=0"
req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
try:
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        print(f"Success: {data}")
except Exception as e:
    print(f"Exception: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
