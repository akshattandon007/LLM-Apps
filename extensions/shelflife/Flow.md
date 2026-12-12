# Flow.md — ShelfLife Execution Flow

## Module Dependency Graph

```
shelflife.py                    # Main CLI entry point
   │
   ├── food_data.py             # Data module (curated food database)
   │      └── FOOD_DATABASE     # List of food dicts (global constant)
   │
   └── python stdlib:
        ├── argparse            # CLI subcommands and argument parsing
        ├── datetime            # Date parsing and calculation
        └── json                # (reserved for future JSON output mode)
```

## Function-Level Call Chains

### `shelflife lookup <food>`
```
main()
  └─ argparse.parse_args()           → command="lookup"
  └─ lookup_food(query)
       └─ search_food(query)         → food_data.py
            └─ case-insensitive substring search on FOOD_DATABASE
            └─ alias matching on each food["aliases"]
       └─ print()                    → formatted storage display with emoji
```

### `shelflife expired <food> <date>`
```
main()
  └─ argparse.parse_args()           → command="expired"
  └─ expired_check(food, date_str)
       └─ search_food(query)         → food_data.py
       └─ parse_date(date_str)       → datetime.strptime → date object
       └─ days_since_opened(date)    → (today - opened_date).days
       └─ compare to fridge_days     → "Still good" or "May no longer be safe"
       └─ print()                    → user-friendly verdict
```

### `shelflife tip <food>`
```
main()
  └─ argparse.parse_args()           → command="tip"
  └─ tip_food(query)
       └─ search_food(query)         → food_data.py
       └─ iterates food["tips"][]
       └─ print()                    → numbered tips list
```

### `shelflife list [category]`
```
main()
  └─ argparse.parse_args()           → command="list"
  └─ list_foods(category=None)
       ├─ (with category)
       │    └─ list_foods_by_category(cat) → food_data.py
       │    └─ iterate over matching food names
       │
       └─ (without category)
            └─ group FOOD_DATABASE by category
            └─ iterate categories alphabetically
            └─ iterate food names sorted within each category
```

### `shelflife categories`
```
main()
  └─ argparse.parse_args()           → command="categories"
  └─ show_categories()
       └─ list_categories()          → food_data.py
            └─ set(f["category"] for f in FOOD_DATABASE)
            └─ sorted()
       └─ print()                    → category list + food count
```

## Data Flow

```
User Input
    │
    ▼
argparse (subcommand + args)
    │
    ▼
shelflife.py command function
    │
    ├───► search_food("eggs") ──────► FOOD_DATABASE
    │                                      │
    │                                      ├── name, aliases
    │                                      ├── category
    │                                      ├── pantry: {days, tip}
    │                                      ├── fridge: {days, tip}
    │                                      ├── freezer: {days, tip}
    │                                      ├── opened_fridge: {days}
    │                                      └── tips: [str, ...]
    │
    ▼
Formatted output to stdout (emoji + text)
```

## Test Coverage Map

| Test | Functions Exercised |
|------|-------------------|
| test_search_food_exact | `search_food()` |
| test_search_food_alias | `search_food()` |
| test_search_food_partial | `search_food()` |
| test_search_food_not_found | `search_food()` |
| test_search_food_case_insensitive | `search_food()` |
| test_database_has_required_fields | FOOD_DATABASE schema validation |
| test_database_all_categories_valid | FOOD_DATABASE category validation |
| test_list_categories | `list_categories()` |
| test_list_foods_by_category | `list_foods_by_category()` |
| test_parse_date_valid | `parse_date()` |
| test_parse_date_invalid | `parse_date()` |
| test_lookup_food_output | `lookup_food()`, `search_food()` |
| test_lookup_food_not_found | `lookup_food()`, `search_food()` |
| test_expired_check_still_good | `expired_check()`, `parse_date()`, `days_since_opened()` |
| test_expired_check_spoiled | `expired_check()` |
| test_expired_check_future_date | `expired_check()`, `parse_date()` |
| test_tip_food | `tip_food()`, `search_food()` |
| test_tip_food_not_found | `tip_food()` |
| test_list_foods_all | `list_foods()` |
| test_list_foods_by_category_cli | `list_foods()` |
| test_show_categories | `show_categories()` |
| test_database_has_minimum_size | FOOD_DATABASE size check |
| test_all_storage_times_reasonable | FOOD_DATABASE numeric validation |
| test_opened_fridge_if_exists_positive | FOOD_DATABASE opened_fridge validation |

## File System Layout

```
extensions/shelflife/
├── __init__.py           # Package marker
├── shelflife.py          # CLI entry point (executable)
├── food_data.py          # Food database + search utilities
├── Decisions.md          # Design decisions with rejected alternatives
├── Flow.md               # This file
├── tests/
│   ├── __init__.py       # Package marker
│   └── test_shelflife.py # Test suite (25 tests)
```

## Requirements

Zero external dependencies. Uses only Python stdlib.
- `argparse` — CLI argument parsing
- `datetime` — date parsing and delta calculations
- `json` — (reserved)
- Test dependency: `pytest`

---