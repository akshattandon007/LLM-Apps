# Flow.md — recipetwist

## Execution Flow

### 1. User visits `/` (index)
```
browser ──GET /──> Flask index()
                     │
                     ├── Twister.get_cuisines()  ──> returns CUISINE_LIST
                     │
                     └── render_template("index.html", cuisines=..., llm_available=...)
```

### 2. User searches for a dish
```
browser ──GET /api/search?q=chicken──> Flask api_search()
                                          │
                                          ├── Twister.search_dishes("chicken")
                                          │       │
                                          │       └── MealDBAPI._parse_meal(meal)
                                          │               │
                                          │               └── Ingredient(name, measure)  × N
                                          │
                                          └── return JSON {results: [...], count: N}
```

### 3. User clicks "Remix This Dish"
```
browser ──POST /api/remix {dish:"Tacos", cuisine:"Japanese"}──> Flask api_remix()
                                                                   │
                                                                   ├── Twister.remix_by_name("Tacos", "Japanese")
                                                                   │       │
                                                                   │       ├── MealDBAPI.search_by_name("Tacos")
                                                                   │       │       │
                                                                   │       │       ├── GET themealdb.com/api/json/v1/1/search.php?s=Tacos
                                                                   │       │       └── return Recipe(name, area, ingredients, ...)
                                                                   │       │
                                                                   │       └── LLMClient.remix(recipe, "Japanese")
                                                                   │               │
                                                                   │               ├── [if key available]
                                                                   │               │       ├── build prompt with recipe + target cuisine
                                                                   │               │       ├── POST to OpenAI chat.completions
                                                                   │               │       ├── LLMClient._extract_json(raw_response)
                                                                   │               │       └── return RemixedRecipe(...)
                                                                   │               │
                                                                   │               └── [if no key]
                                                                   │                       └── LLMClient._fallback_remix(recipe, "Japanese")
                                                                   │                               └── return RemixedRecipe with ingredient substitutions
                                                                   │
                                                                   └── return JSON RemixedRecipe.to_dict()
```

### 4. User clicks "Surprise Me" (random)
```
browser ──POST /api/remix-random {cuisine:"Indian"}──> Flask api_remix_random()
                                                          │
                                                          ├── Twister.remix_random("Indian")
                                                          │       │
                                                          │       ├── MealDBAPI.get_random()
                                                          │       │       └── GET themealdb.com/api/json/v1/1/random.php
                                                          │       │
                                                          │       └── LLMClient.remix(recipe, "Indian")
                                                          │               └── (same as step 3)
                                                          │
                                                          └── return JSON
```

### 5. Health check
```
client ──GET /health──> Flask health()
                          └── return {"status": "ok", "llm_available": true/false}
```

## Module Dependency Graph

```
┌─────────────────────────────────────────────┐
│                  app.py                      │
│  (Flask routes, request handling, JSON I/O) │
└──────────┬──────────────────────┬────────────┘
           │                      │
           │ uses                 │ uses
           ▼                      ▼
┌─────────────────────┐  ┌───────────────────────┐
│     Twister          │  │   LLMClient           │
│  (orchestrator)      │  │  (API calls, fallback) │
│                      │  │                       │
│  ┌───────────────┐   │  │  OpenAI(client)       │
│  │ MealDBAPI     │   │  │  _extract_json()      │
│  │ search_by_name│   │  │  _fallback_remix()    │
│  │ get_random()  │   │  └───────────────────────┘
│  │ list_cuisines │   │
│  │ _parse_meal() │   │
│  └───────────────┘   │
└─────────────────────┘

Data models (dataclasses):
  Recipe ─── Ingredient (1:N)
  RemixedRecipe ─── Ingredient (1:N)

External dependencies:
  themealdb.com (REST API) ─── MealDBAPI
  api.openai.com (or compatible) ─── LLMClient
```

## Key Design Properties

- **Stateless:** No database. Each request is independent.
- **Graceful degradation:** Works without LLM key via fallback mode.
- **Configurable LLM:** OPENAI_API_KEY, OPENAI_BASE_URL, LLM_MODEL env vars.
- **Testable:** Core logic (Twister, MealDBAPI, LLMClient) tested with both mocks and real API calls.
- **Single-file core:** `twister.py` contains all business logic; Flask routes are thin.
