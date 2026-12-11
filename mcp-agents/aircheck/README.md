# 🌬️ AirCheck — MCP Server for Real-Time Air Quality

**Know the air you breathe.** Get real-time US AQI, European AQI, and pollutant concentrations (PM2.5, PM10, O₃, NO₂, CO, SO₂) for any location on Earth — with plain-English health advisories.

### ✨ Features

- **Current Air Quality** — AQI + 6 pollutants + health advisory
- **5-Day Forecast** — Daily max AQI and pollutant levels for planning
- **Activity Safety Check** — "Should I go for a run?" → AQ-based recommendation
- **No API Key** — Powered by the free Open-Meteo Air Quality API

### 🛠️ Tools

| Tool | Description |
|------|-------------|
| `get_current_air_quality` | Current AQI + pollutant concentrations + health advisory |
| `get_air_quality_forecast` | 5-day daily max AQI forecast |
| `check_activity_safety` | Activity-specific safety recommendation by AQI |

### 🚀 Quick Start

```bash
pip install -r requirements.txt
python -m aircheck
```

Then connect via any MCP client (Claude Desktop, Continue.dev, etc.).

### 📋 Example

```
User: What's the air quality in Tokyo?

AirCheck:
## 🌬️ Air Quality — Tokyo
Data as of: 2026-12-11T08:00

### Air Quality Index (AQI)
- **US AQI:** 81 — ⚠️ Moderate
- **European AQI:** 56 — Medium

### Pollutant Concentrations
- **PM2.5 (Fine Particles):** 18.6 µg/m³ — ⚠️ Fair
- **PM10 (Coarse Particles):** 19.6 µg/m³ — ⚠️ Fair
- **Ozone (O₃):** 0.0 µg/m³

### 🏥 Health Advisory
Air quality is acceptable. However, for a small number of people
who are unusually sensitive to air pollution, consider limiting
prolonged outdoor exertion.
```

### 📊 Data Source

[Open-Meteo Air Quality API](https://open-meteo.com/en/docs/air-quality-api) — free, no API key, powered by CAMS atmospheric composition forecasts.