# 🧹 StainsTop

**AI-powered stain removal assistant.** Take a photo of a fresh stain and get fabric-specific, step-by-step removal instructions before it sets.

No more frantically Googling "how to get red wine out of silk" while the stain dries. Just snap, analyze, fix.

## How It Works

1. **Snap a photo** of the stained fabric
2. **AI vision** identifies the stain type (red wine, coffee, grease, blood, ink, grass, etc.) and fabric
3. **Instant treatment** — step-by-step instructions tailored to your exact stain + fabric combination

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Set your API key (OpenAI or Anthropic)
export OPENAI_API_KEY="sk-..."
# or
export ANTHROPIC_API_KEY="sk-ant-..."

# Analyze a stain
python stainstop.py ~/photos/stained_shirt.jpg
```

## Usage

### CLI Mode

```bash
# Analyze a photo
python stainstop.py path/to/stain.jpg

# Compact output (one-liner per section)
python stainstop.py path/to/stain.jpg --compact

# JSON output (for scripting)
python stainstop.py path/to/stain.jpg --json

# Manual selection (no photo)
python stainstop.py --manual

# See supported stain types
python stainstop.py --list-stains

# See supported fabric groups
python stainstop.py --list-fabrics

# Use a specific vision provider
python stainstop.py path/to/stain.jpg --provider anthropic
```

### Web Interface

```bash
python stainstop.py --web
# Opens at http://localhost:7860
```

### Interactive Mode

Just run without arguments:

```bash
python stainstop.py
```

## Supported Stains

| Category | Types |
|---|---|
| 🍷 Drinks | Red wine, Coffee/Tea |
| 🛢️ Kitchen | Grease/Oil, Chocolate, Tomato sauce |
| 🩸 Body | Blood, Sweat/Deodorant, Urine/Pet |
| 🖊️ Home | Ink, Grass, Mud/Dirt, Wax, Glue |
| 🎨 Art | Paint (water-based), Paint (oil-based) |
| 💄 Beauty | Lipstick, Berry/Fruit juice |
| ❓ Other | Unknown/fallback |

## Supported Fabrics

| Group | Examples | Care |
|---|---|---|
| Cotton/Linen | T-shirts, shirts, bedsheets | Durable, can bleach, hot water safe |
| Polyester/Synthetics | Activewear, blends | Heat-sensitive, no bleach |
| Silk | Blouses, scarves, ties | Delicate, cold water only, hand wash |
| Wool | Sweaters, coats | Delicate, no heat, no bleach |
| Denim | Jeans, jackets | Durable, color-safe bleach |
| Upholstery/Carpet | Sofas, rugs, carpets | Blot only, spot clean |
| Leather | Jackets, shoes, furniture | Special cleaner, condition after |

## AI Vision Providers

- **OpenAI GPT-4o** (default if `OPENAI_API_KEY` is set)
- **Anthropic Claude** (fallback or with `--provider anthropic`)

The AI identifies both the stain type and fabric from the photo, then looks up the appropriate treatment from a curated knowledge base of 126+ stain+fabric combinations.

## Safety First

Every treatment includes:
- **Urgency** — how fast you need to act
- **Warnings** — what NOT to do (no hot water on blood, no bleach on silk, etc.)
- **Alternatives** — backup methods if the primary doesn't work

## Project Structure

```
stainstop/
├── stainstop.py        # CLI entry point + web interface
├── vision.py           # AI vision integration (OpenAI + Anthropic)
├── knowledge_base.py   # Stain treatment knowledge base
├── requirements.txt    # Python dependencies
├── Decisions.md        # Architecture decision log
├── Flow.md             # Code flow documentation
└── README.md           # This file
```

## License

MIT — because stains don't discriminate.
