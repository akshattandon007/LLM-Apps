# MCP Agent Ideas — Batch 5 (December 6, 2026)

## 1. SunYield — MCP server for solar panel savings estimates

**What it does:** Given a US address or lat/lon, roof size, and estimated panel specs, returns estimated annual energy production, savings, and payback period for grid-connected solar PV. Helps homeowners decide if solar is worth it before calling a salesperson.

**API:** NREL PVWatts V8 (`developer.nlr.gov/api/pvwatts/v8.json?api_key=DEMO_KEY`) — free API key from NREL's developer network (DEMO_KEY works for prototyping, free signup for full access). Also uses NREL Solar Resource Data for location irradiance.

**Why it's useful for everyday people:** Solar sales quotes are notoriously pushy and hard to compare. This gives homeowners a data-backed ballpark estimate (kWh/year, savings) in seconds — completely independent of any installer. Users plug in their address + basic roof specs (size, tilt, azimuth) and get back monthly AC production, capacity factor, and cost savings estimates.

---

## 2. ChargeFinder — MCP server for EV charging and alternative fuel station locator

**What it does:** Finds EV charging stations (Level 2, DC Fast) and other alternative fuel stations (hydrogen, natural gas, propane) near a user's location or along a route. Returns station name, address, connector types, access status, and whether it's publicly available.

**API:** NREL Alternative Fuel Stations API (`developer.nlr.gov/api/alt-fuel-stations/v1.json?api_key=DEMO_KEY`) — free tier with DEMO_KEY, 300,000+ EV station records.

**Why it's useful for everyday people:** Range anxiety is the #1 concern for EV owners and shoppers. Instead of switching between PlugShare, ChargePoint apps, and Google Maps, a user can just ask their agent "find me a DC fast charger near downtown Austin that's publicly accessible" and get a structured, filterable answer — ideal for trip planning or when the battery is running low.

---

## 3. WasteWise — MCP server for recycling, hazardous waste, and disposal site locator

**What it does:** Given a US ZIP code or state/county, returns nearby disposal facilities (recycling centers, landfills, transfer stations, household hazardous waste drop-offs, electronics recycling, medication take-backs, compost sites) with hours, fees, and accepted items.

**API:** WhereToWaste API (`wheretowaste.com/wp-json/wtw/v1/open/`) — completely free, no API key, 120 req/hour per IP. CC BY 4.0 with attribution. Covers 5,298+ disposal sites across all 50 states.

**Why it's useful for everyday people:** When you have old paint, electronics, batteries, or prescription meds to dispose of, it's surprisingly hard to find where to take them. Most people throw hazardous items in the trash because they don't know better. This tool makes proper disposal as easy as asking "where can I recycle electronics in Nashville, TN?"

---

## 4. FoodFinder — MCP server for food assistance and free meal locator

**What it does:** Searches for food pantries, free meal programs, SNAP enrollment offices, school meal sites, WIC offices, and community health centers near a ZIP code or address. Returns hours, address, distance, and what type of assistance is available (free food, SNAP, summer meals, etc.).

**API:** Feed America API (`feedam.org/api/resources/search`) — free, no API key required for reads, CORS-enabled. 275,307 directory listings across all 50 states + territories.

**Why it's useful for everyday people:** Food insecurity affects millions of American families, but finding local help is often a fragmented, confusing process across different websites. This MCP server lets anyone (or a social worker, or a community organizer) ask an agent "find me open food pantries near 37208" and get a structured list back — no app to install, no forms to fill out.

---

## 5. BikeShare — MCP server for bike and scooter share station finder

**What it does:** Given a city or lat/lon, returns nearby bike/scooter share stations with real-time availability: how many bikes/scooters are available, how many empty docks, and station locations. Supports all cities using the GBFS standard (300+ cities worldwide).

**API:** GBFS (General Bikeshare Feed Specification) — public, real-time feeds from over 300 mobility operators worldwide. No authentication required. Aggregated via the Mobility Database (`mobilitydatabase.org`) or direct from city-specific GBFS URLs (e.g., `gbfs.citibikenyc.com` for NYC, `gbfs.divvybikes.com` for Chicago, `gbfs.biketownpdx.com` for Portland).

**Why it's useful for everyday people:** Urban commuters, tourists, and casual riders need to know where the nearest bike/scooter is and whether docks are available — but every city has a different app. An MCP server means you just ask "is there a Citi Bike near 350 5th Ave?" and get back the closest station, bike count, and dock availability in real time. Great for last-mile transit planning.

---

### API Summary

| Idea | API | Auth | Verified |
|------|-----|------|----------|
| SunYield | NREL PVWatts V8 | DEMO_KEY (free) | ✅ 200 |
| ChargeFinder | NREL Alt Fuel Stations | DEMO_KEY (free) | ✅ 200 |
| WasteWise | WhereToWaste | None | ✅ 200 |
| FoodFinder | Feed America | None | ✅ 200 |
| BikeShare | GBFS | None | ✅ 200 |