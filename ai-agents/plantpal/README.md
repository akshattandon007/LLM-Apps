# Plant Pal 🌱

AI-powered houseplant diagnostic tool. Describe your plant's symptoms and get a detailed diagnosis + treatment plan.

```bash
plantpal --plant "Monstera" --symptoms "yellow leaves, drooping" --location "London"
```

## Features

- **Smart Diagnosis** — LLM-powered analysis of plant symptoms with treatment plans
- **Local Weather** — Fetches real-time temperature, humidity, and UV data for your area
- **Zero Dependencies** — Uses only Python stdlib. No pip install needed beyond the package itself.
- **Free APIs** — Open-Meteo for weather (no API key needed). OpenRouter for the LLM.
- **Graceful Fallbacks** — Works without location or weather data too.

## Quick Start

```bash
# Set your OpenRouter API key
export OPENROUTER_API_KEY="sk-or-v1-..."

# Basic diagnosis
plantpal --plant "Snake Plant" --symptoms "brown tips"

# With location for weather context
plantpal -p "Fiddle Leaf Fig" -s "dropping leaves" -l "east window" -c "New York"

# All details + verbose mode
plantpal -p "Monstera" -s "yellow leaves, drooping" \
         -l "bright indirect" -c "London" \
         --soil "well-draining potting mix" \
         --watering "once a week" -v
```

## Options

| Flag | Long | Description |
|------|------|-------------|
| `-p` | `--plant` | Plant name (required) |
| `-s` | `--symptoms` | Symptom description (required) |
| `-l` | `--light` | Light conditions |
| `-c` | `--location` | City or ZIP code |
| | `--soil` | Soil type or last repot |
| | `--watering` | Watering schedule |
| | `--model` | OpenRouter model (default: deepseek/deepseek-v4-flash) |
| `-v` | `--verbose` | Show debug info |

## Example Output

```
## Diagnosis
**Likely issue:** Overwatering leading to early-stage root rot
**Confidence:** High — yellowing lower leaves + drooping stems + wet soil

## Symptoms Analysis
Yellow leaves on a Monstera typically indicate...

## Treatment Plan
1. **Immediate** — Stop watering. Let soil dry completely...
2. **Short-term** — Check roots for rot...
3. **Long-term** — Water only when top 2 inches are dry...

## Prognosis
With proper care, expect improvement in 2-3 weeks...
```

## How it Works

1. You describe your plant's symptoms and optionally your location
2. Plant Pal geocodes your location (free Open-Meteo API)
3. Fetches local temperature, humidity, and UV data
4. Sends everything to an LLM for expert diagnosis
5. Returns a structured care plan

## Requirements

- Python 3.10+
- OpenRouter API key (set as `OPENROUTER_API_KEY`)

## License

MIT
