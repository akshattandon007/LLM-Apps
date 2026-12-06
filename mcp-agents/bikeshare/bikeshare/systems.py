#!/usr/bin/env python3
"""
bikeshare/systems.py — Curated list of bike/scooter share systems with GBFS URLs.

Each entry: city_key -> {"name", "country", "system_name", "gbfs_url"}
Sources: Mobility Database, official system GBFS endpoints.
"""

CITIES = {
    # ── United States ──────────────────────────────────────
    "new_york_city": {
        "name": "New York City",
        "country": "USA",
        "system_name": "Citi Bike",
        "gbfs_url": "https://gbfs.citibikenyc.com/gbfs/gbfs.json",
    },
    "chicago": {
        "name": "Chicago",
        "country": "USA",
        "system_name": "Divvy",
        "gbfs_url": "https://gbfs.divvybikes.com/gbfs/gbfs.json",
    },
    "san_francisco": {
        "name": "San Francisco",
        "country": "USA",
        "system_name": "Bay Wheels",
        "gbfs_url": "https://gbfs.baywheels.com/gbfs/gbfs.json",
    },
    "washington_dc": {
        "name": "Washington DC",
        "country": "USA",
        "system_name": "Capital Bikeshare",
        "gbfs_url": "https://gbfs.capitalbikeshare.com/gbfs/gbfs.json",
    },
    "boston": {
        "name": "Boston",
        "country": "USA",
        "system_name": "Bluebikes",
        "gbfs_url": "https://gbfs.bluebikes.com/gbfs/gbfs.json",
    },
    "portland": {
        "name": "Portland",
        "country": "USA",
        "system_name": "Biketown",
        "gbfs_url": "https://gbfs.biketownpdx.com/gbfs/gbfs.json",
    },
    "los_angeles": {
        "name": "Los Angeles",
        "country": "USA",
        "system_name": "Metro Bike Share",
        "gbfs_url": "https://gbfs.bikeshare.metro.net/gbfs/gbfs.json",
    },
    "miami": {
        "name": "Miami",
        "country": "USA",
        "system_name": "Citi Bike Miami",
        "gbfs_url": "https://gbfs.citibikemiami.com/gbfs/gbfs.json",
    },
    "denver": {
        "name": "Denver",
        "country": "USA",
        "system_name": "Denver B-Cycle",
        "gbfs_url": "https://gbfs.denverbcycle.com/gbfs/gbfs.json",
    },
    "seattle": {
        "name": "Seattle",
        "country": "USA",
        "system_name": "Lime (Seattle)",
        "gbfs_url": "https://data.seattle.gov/resource/gbfs.json",
    },
    "minneapolis": {
        "name": "Minneapolis",
        "country": "USA",
        "system_name": "Nice Ride",
        "gbfs_url": "https://gbfs.niceridemn.com/gbfs/gbfs.json",
    },
    "philadelphia": {
        "name": "Philadelphia",
        "country": "USA",
        "system_name": "Indego",
        "gbfs_url": "https://gbfs.indego.bcycle.com/gbfs/gbfs.json",
    },
    "austin": {
        "name": "Austin",
        "country": "USA",
        "system_name": "Austin B-Cycle",
        "gbfs_url": "https://gbfs.austinbcycle.com/gbfs/gbfs.json",
    },
    "nashville": {
        "name": "Nashville",
        "country": "USA",
        "system_name": "Nashville B-Cycle",
        "gbfs_url": "https://gbfs.nashvillebcycle.com/gbfs/gbfs.json",
    },
    "columbus": {
        "name": "Columbus",
        "country": "USA",
        "system_name": "CoGo",
        "gbfs_url": "https://gbfs.cogobikeshare.com/gbfs/gbfs.json",
    },
    "salt_lake_city": {
        "name": "Salt Lake City",
        "country": "USA",
        "system_name": "GREENbike",
        "gbfs_url": "https://gbfs.greenbikeslc.org/gbfs/gbfs.json",
    },

    # ── Canada ─────────────────────────────────────────────
    "toronto": {
        "name": "Toronto",
        "country": "Canada",
        "system_name": "Bike Share Toronto",
        "gbfs_url": "https://gbfs.bikesharetoronto.com/gbfs/gbfs.json",
    },
    "montreal": {
        "name": "Montreal",
        "country": "Canada",
        "system_name": "BIXI Montreal",
        "gbfs_url": "https://gbfs.bixi.com/gbfs/gbfs.json",
    },
    "vancouver": {
        "name": "Vancouver",
        "country": "Canada",
        "system_name": "Mobi",
        "gbfs_url": "https://gbfs.mobibikes.ca/gbfs/gbfs.json",
    },

    # ── Europe ─────────────────────────────────────────────
    "london": {
        "name": "London",
        "country": "UK",
        "system_name": "Santander Cycles",
        "gbfs_url": "https://gbfs.santandercycles.london/gbfs/gbfs.json",
    },
    "paris": {
        "name": "Paris",
        "country": "France",
        "system_name": "Vélib' Métropole",
        "gbfs_url": "https://gbfs.velib-metropole.fr/gbfs/gbfs.json",
    },
    "berlin": {
        "name": "Berlin",
        "country": "Germany",
        "system_name": "Nextbike Berlin",
        "gbfs_url": "https://api.nextbike.net/maps/gbfs/v1/nextbike_berlin/gbfs.json",
    },
    "barcelona": {
        "name": "Barcelona",
        "country": "Spain",
        "system_name": "Bicing",
        "gbfs_url": "https://gbfs.bicing.cat/gbfs/gbfs.json",
    },
    "madrid": {
        "name": "Madrid",
        "country": "Spain",
        "system_name": "BiciMAD",
        "gbfs_url": "https://gbfs.bicimad.com/gbfs/gbfs.json",
    },
    "amsterdam": {
        "name": "Amsterdam",
        "country": "Netherlands",
        "system_name": "OV-fiets / Cargoroo",
        "gbfs_url": "https://gbfs.donkey.bike/gbfs/amsterdam/gbfs.json",
    },
    "brussels": {
        "name": "Brussels",
        "country": "Belgium",
        "system_name": "Villo!",
        "gbfs_url": "https://gbfs.villo.be/gbfs/gbfs.json",
    },
    "copenhagen": {
        "name": "Copenhagen",
        "country": "Denmark",
        "system_name": "Bycyklen",
        "gbfs_url": "https://gbfs.bycyklen.dk/gbfs/gbfs.json",
    },
    "helsinki": {
        "name": "Helsinki",
        "country": "Finland",
        "system_name": "HSL City Bikes",
        "gbfs_url": "https://gbfs.hsl.fi/gbfs/gbfs.json",
    },
    "dublin": {
        "name": "Dublin",
        "country": "Ireland",
        "system_name": "dublinbikes",
        "gbfs_url": "https://gbfs.dublinbikes.com/gbfs/gbfs.json",
    },
    "warsaw": {
        "name": "Warsaw",
        "country": "Poland",
        "system_name": "Veturilo",
        "gbfs_url": "https://gbfs.nextbike.net/maps/gbfs/v1/nextbike_warsaw/gbfs.json",
    },

    # ── Asia / Oceania ─────────────────────────────────────
    "tokyo": {
        "name": "Tokyo",
        "country": "Japan",
        "system_name": "Docomo Bike Share",
        "gbfs_url": "https://gbfs.docomo-cycle.jp/gbfs/gbfs.json",
    },
    "singapore": {
        "name": "Singapore",
        "country": "Singapore",
        "system_name": "Anywheel",
        "gbfs_url": "https://gbfs.anywheel.sg/gbfs/gbfs.json",
    },
    "melbourne": {
        "name": "Melbourne",
        "country": "Australia",
        "system_name": "Melbourne Bike Share",
        "gbfs_url": "https://gbfs.melbournebikeshare.com.au/gbfs/gbfs.json",
    },
    "auckland": {
        "name": "Auckland",
        "country": "New Zealand",
        "system_name": "Lime (Auckland)",
        "gbfs_url": "https://gbfs.lime.bike/gbfs/auckland/gbfs.json",
    },
}