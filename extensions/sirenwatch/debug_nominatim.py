#!/usr/bin/env python3
"""Debug Nominatim geocoding."""
import urllib.request, json

url = 'https://nominatim.openstreetmap.org/search?q=90210&format=json&limit=1&countrycodes=US'
req = urllib.request.Request(url, headers={'User-Agent': 'SirenWatch/1.0 (debug)'})
try:
    resp = urllib.request.urlopen(req, timeout=10)
    data = json.loads(resp.read().decode('utf-8'))
    print('Status:', resp.status)
    print('Response:', json.dumps(data, indent=2)[:2000])
except Exception as e:
    print('Error:', type(e).__name__, e)
