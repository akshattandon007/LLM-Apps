# Flow — BarcodeLookup

## Execution Trace

### Single Lookup Path (`barcodelookup 5901234123457`)

```
barcodelookup.py
│
├── main()
│   ├── argparse parses: barcodes=["5901234123457"]
│   ├── lookup_product("5901234123457", use_cache=True)
│   │   │
│   │   ├── cache_get("5901234123457")
│   │   │   ├── Check ~/.cache/barcodelookup/5901234123457.json exists
│   │   │   ├── Read + parse JSON
│   │   │   ├── Check cached_at + CACHE_TTL (86400s)
│   │   │   └── Return cached data or None
│   │   │
│   │   ├── [if cache miss] lookup_barcode("5901234123457", use_cache=True)
│   │   │   ├── Build URL: https://world.openfoodfacts.org/api/v2/product/5901234123457.json
│   │   │   ├── urllib.request GET with User-Agent header
│   │   │   ├── Parse JSON response
│   │   │   ├── Validate status==1
│   │   │   ├── cache_set("5901234123457", data)
│   │   │   │   └── Write ~/.cache/barcodelookup/5901234123457.json
│   │   │   └── Return parsed dict
│   │   │
│   │   └── Product("5901234123457", data)
│   │       └── Store all fields from product dict
│   │
│   └── prod.format_basic()
│       ├── Build header: 📦 {product_name}
│       ├── Add barcode, brand, size, categories
│       ├── Add Nutri-Score with emoji
│       ├── Add NOVA group description
│       ├── Add Eco-Score
│       ├── Add ingredients (wrapped at 80 chars)
│       ├── Add nutrition table (per 100g)
│       ├── Add labels
│       └── Return formatted string
│
└── Print formatted output to stdout
```

### Compare Path (`barcodelookup --compare A B`)

```
barcodelookup.py
│
├── main()
│   ├── argparse parses: compare=["5901234123457", "4001234567890"]
│   │
│   ├── lookup_product("5901234123457") → Product A  (same flow as above)
│   ├── lookup_product("4001234567890") → Product B  (same flow as above)
│   │
│   └── format_compare(Product A, Product B)
│       ├── Build header row with both product names
│       ├── Separator line
│       ├── Basic fields side-by-side (brand, size, Nutri-Score, NOVA, Eco-Score)
│       ├── Nutrition table (8 nutrients, both columns)
│       ├── Ingredients preview (first 120 chars each)
│       └── Return formatted comparison
│
└── Print comparison to stdout
```

### JSON Output Path (`barcodelookup --json 5901234123457`)

Same as single lookup, but instead of `format_basic()`:
```
└── json.dumps([prod.to_dict()], indent=2, ensure_ascii=False) → stdout
```

### Cache Clear Path (`barcodelookup --cache-clear`)

```
barcodelookup.py
│
├── main()
│   ├── argparse parses: cache_clear=True
│   ├── cache_clear()
│   │   ├── List all *.json files in ~/.cache/barcodelookup/
│   │   ├── os.remove() each file, counting
│   │   └── Return count
│   └── Print "Cleared N entries."
```

## Module Dependency Graph

```
barcodelookup.py
│
├── Python stdlib
│   ├── argparse        ← CLI argument parsing
│   ├── json            ← API response parsing & cache serialization
│   ├── os              ← Cache directory management
│   ├── sys             ← stderr output, exit codes
│   ├── time            ← Cache TTL comparison
│   ├── urllib.request  ← HTTP GET to Open Food Facts API
│   └── urllib.error    ← HTTP error handling (404, etc.)
│
├── Internal functions
│   ├── _ensure_cache_dir()      ← Create cache dir if missing
│   ├── _cache_path(barcode)     ← Compute cache file path
│   ├── cache_get(barcode)       ← Read from cache
│   ├── cache_set(barcode, data) ← Write to cache
│   ├── cache_clear()            ← Purge all cache
│   ├── lookup_barcode(barcode)  ← API call
│   ├── lookup_product(barcode)  ← API + Product wrapper
│   ├── format_compare(a, b)     ← Comparison formatter
│   └── main()                   ← CLI entry point
│
└── Data model
    └── Product class
        ├── __init__()           ← Parse API dict
        ├── nutriscore_display   ← Emoji + letter
        ├── has_ingredients      ← Boolean check
        ├── format_basic()       ← Text formatter
        └── to_dict()            ← JSON serializer
```

## Data Flow

```
User Input                    Cache                    Open Food Facts API
    │                           │                           │
    │ barcode (string)          │                           │
    ├──────────────────────────>│                           │
    │                           │                           │
    │                    ┌──────┴──────┐                    │
    │                    │ Cache hit?  │                    │
    │                    │ (24h TTL)   │                    │
    │                    └──────┬──────┘                    │
    │                           │                           │
    │                    ┌──────┴──────┐                    │
    │                    │   YES  NO   │                    │
    │                    └──────┬──────┘                    │
    │                           │                           │
    │                    ┌──────┘                           │
    │                    │           ┌──────────────────────┤
    │                    │           │ GET /api/v2/product/ │
    │                    │           │ {barcode}.json       │
    │                    │           └──────────┬───────────┘
    │                    │                      │
    │                    │           ┌──────────┴───────────┐
    │                    │           │ Parse JSON response  │
    │                    │           │ Validate status==1   │
    │                    │           └──────────┬───────────┘
    │                    │                      │
    │                    │           ┌──────────┴───────────┐
    │                    │           │ Write to cache       │
    │                    │<──────────│ (for next lookup)    │
    │                    │           └──────────────────────┘
    │                    │
    │<───────────────────┤
    │                    │
    ├───────────────────────────────────────────────────────┐
    │ Product(data)                                          │
    │   → format_basic() / to_dict() / format_compare()      │
    └───────────────────────────────────────────────────────┘
                            │
                    ┌───────┴───────┐
                    │  stdout (text  │
                    │  or JSON)      │
                    └───────────────┘
```

## Key Function Call Chains

### Single product lookup (no cache)
```
main() → lookup_product() → lookup_barcode() → urllib.request.urlopen()
                                                 ↓
                                            json.loads()
                                                 ↓
                                            cache_set()
                                                 ↓
                                            Product.__init__()
                               → Product.format_basic()
```

### Compare mode
```
main() → lookup_product(A) → ... → Product(A)
       → lookup_product(B) → ... → Product(B)
       → format_compare(Product(A), Product(B))
```

### Cache-only (subsequent lookup)
```
main() → lookup_product() → cache_get() → return cached dict
                               ↓
                          Product.__init__()
                               ↓
                          Product.format_basic()
```
