# Flow.md — PricePer

## Execution Architecture

```
User Input (CLI args / stdin / interactive)
    │
    ▼
┌──────────────────┐
│   __main__.py    │  CLI entry point
│   main()         │  - parse args
│                  │  - choose mode (args/stdin/interactive)
└────────┬─────────┘
         │
    ┌────┴────┐
    │         │
    ▼         ▼
  parser     interactive/
  mode       stdin mode
    │         │
    └────┬────┘
         │  list of raw price strings
         ▼
┌──────────────────┐
│   parser.py      │  parse_price_string(raw: str) → PriceEntry
│                  │  Tries each regex pattern in order.
│                  │  First match wins. Returns dataclass with:
│                  │    price, quantity, unit, currency, raw_text
└────────┬─────────┘
         │  list of PriceEntry
         ▼
┌──────────────────┐
│   units.py       │  normalize(entry: PriceEntry) → NormalizedPrice
│                  │  1. get_unit_category(unit) → "mass"/"volume"/"count"
│                  │  2. Convert to reference unit:
│                  │     - mass:   quantity → grams → price_per_100g
│                  │     - volume: quantity → ml → price_per_100ml
│                  │     - count:  quantity → items → price_per_item
│                  │  3. Return NormalizedPrice with:
│                  │    price_per_reference, reference_unit, category
└────────┬─────────┘
         │  list of NormalizedPrice
         ▼
┌──────────────────┐
│   compare.py     │  compare_entries(entries) → ComparisonResult
│                  │  1. Sort by price_per_reference (ascending)
│                  │  2. Identify best (first) and worst (last)
│                  │  3. Calculate savings% vs average of other entries
│                  │  4. Detect if all same category
└────────┬─────────┘
         │  ComparisonResult
         ▼
┌──────────────────┐
│   display.py     │  print_comparison(result, use_color)
│                  │  1. Print header with category
│                  │  2. Print ranked table (⭐ for best value)
│                  │  3. Print savings summary
│                  │  4. ANSI color: green=best, red=worst
└────────┬─────────┘
         │
         ▼
     Terminal Output
```

## Module Dependency Graph

```
__main__.py
    ├── parser.py    (parse_price_string)
    ├── compare.py   (compare_entries)
    │   └── units.py (normalize)
    │       └── parser.py (PriceEntry)
    └── display.py  (print_comparison)
        └── compare.py (ComparisonResult)
```

No circular dependencies. Each module imports only what it needs from the layer below.

## Data Flow Diagram

```
Raw strings                  PriceEntry[]            NormalizedPrice[]
"$4.99 for 12 oz" ──parser──▶ price=4.99   ──units──▶ price_per_100g=$1.47
"3 for $12"       ──parser──▶ qty=3,item   ──units──▶ price_per_item=$4.00
"500g at $3.80"   ──parser──▶ price=3.80   ──units──▶ price_per_100g=$0.76
                             qty=500,g

NormalizedPrice[]            ComparisonResult          Terminal
price_per_100g=$1.47  ──cmp──▶ sorted[0]=$0.76  ──disp──▶ ⭐ #1  $0.76/100g  ← BEST
price_per_item=$4.00          sorted[1]=$1.47             #2  $1.47/100g
price_per_100g=$0.76          sorted[2]=$4.00             #3  $4.00/item
                              savings=52.3%
```

## Key Function Call Chains

### CLI args mode
```
main() → parse_args() → parse_price_string() × N → compare_entries() → print_comparison()
```

### Interactive mode
```
main() → parse_args() → run_interactive()
  loop: input() → parse_price_string() → append to list
  → compare_entries() → print_comparison()
```

### Stdin pipe mode
```
main() → parse_args() → run_from_stdin()
  loop: sys.stdin.readline() → parse_price_string() → append
  → compare_entries() → print_comparison()
```

## Error Paths

| Failure | Where caught | Behaviour |
|---------|-------------|-----------|
| Unparseable string | `parse_price_string()` raises ValueError | Error message to stderr, continue if pipe/interactive; exit 1 if CLI arg |
| Empty input | `parse_price_string()` → `ValueError("Empty input")` | Same as above |
| Unknown unit | `convert_to_grams()` / `convert_to_ml()` raises ValueError | Propagates up (shouldn't happen if get_unit_category is correct) |
| Division by zero | `normalize()` checks quantity > 0 | Returns `float("inf")` for price_per_reference — sorted to bottom |
