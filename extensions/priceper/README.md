# PricePer 💰

**Compare unit prices at a glance** — no more standing in the aisle doing mental math.

## The Problem

Supermarkets deliberately obfuscate unit pricing. "3 for $5" vs "$1.99 each" — which is actually cheaper? The shelf label's unit price is often missing, wrong, or printed in microscopic font. PricePer normalises everything to a standard reference (per 100g, per 100ml, per item) so you can compare apples to apples.

## Usage

```bash
# Compare by passing price strings as arguments
python3 -m priceper "$4.99 for 12 oz" "3 for $12" "$1.99 each"

# Interactive mode — enter prices one by one
python3 -m priceper -i

# Pipe from another command
echo "$4.99 for 12 oz" | python3 -m priceper
```

### Supported Formats

| Input | Meaning |
|-------|---------|
| `$4.99 for 12 oz` | $4.99 for 12 ounces |
| `3 for $12` | 3 items cost $12 total |
| `500g at $3.80` | 500 grams at $3.80 |
| `$2.50/100g` | $2.50 per 100 grams |
| `$1.99 each` | $1.99 per item |
| `£3.50 for 1L` | £3.50 per litre |
| `$5.99 - 2 lb bag` | $5.99 for a 2lb bag |

### Supported Units

- **Mass:** g, kg, oz, lb → normalised to **price per 100g**
- **Volume:** ml, l, fl oz, cup, pint, quart, gallon → normalised to **price per 100ml**
- **Count:** item, each, dozen → normalised to **price per item**

## Example

```
$ python3 -m priceper "$4.99 for 12 oz" "3 for $12" "500g at $3.80"

  📊 Price Comparison (Mass)
  ────────────────────────────────────────────

  ⭐  #1  $0.76/100g           500g at $3.80              ← BEST VALUE
     #2  $1.47/100g           $4.99 for 12 oz
     #3  $4.00/item           3 for $12

  ────────────────────────────────────────────

  Savings: 48.3% cheaper than average of other options
  Best:   $0.76/100g  (500g at $3.80)
  Worst:  $4.00/item  (3 for $12)
```

## Installation

No installation required. Python 3.9+ only. Clone the repo and run:

```bash
cd LLM-Apps/extensions/priceper/
python3 -m priceper -h
```

## Project Structure

```
priceper/
├── priceper/           # Package
│   ├── __init__.py
│   ├── __main__.py     # CLI entry point
│   ├── parser.py       # Price string parsing
│   ├── units.py        # Unit normalisation
│   ├── compare.py      # Comparison logic
│   └── display.py      # Output formatting
├── tests/
│   ├── test_parser.py
│   ├── test_units.py
│   └── test_compare.py
├── Decisions.md        # Architectural decisions
├── Flow.md             # Execution flow
└── README.md
```

## Technical

- **Zero external dependencies** — pure Python stdlib
- **Deterministic parsing** — regex-based, no AI/ML overhead
- **Cross-platform** — works on any system with Python 3.9+
- **Pipe-friendly** — ANSI colors auto-disable when stdout is not a TTY
