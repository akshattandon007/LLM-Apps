# Flow.md — TriviaCraft

## Execution Flow

```
main()
├── parse_args() → argparse.Namespace
│
├── [--list-topics] → list_topics() → exit
│
├── [--interactive] → interactive_mode()
│   └── Returns: (topic, difficulty, num)
│
├── resolve_category(topic)
│   ├── CATEGORY_MAP direct match
│   ├── CATEGORY_ALIASES lookup
│   ├── Substring fuzzy match
│   └── Returns: category_id (int) or None (random)
│
├── fetch_trivia_questions(amount, category, difficulty)
│   ├── Builds URL params
│   ├── HTTP GET → opentdb.com/api.php
│   ├── JSON decode
│   ├── Response code check
│   └── Returns: list[raw_question_dict]
│
├── decode_question(q)  [mapped over each question]
│   ├── html.unescape() on all text fields
│   └── Returns: dict{question, correct, incorrect, category, difficulty}
│
├── [LLM enhancement enabled] → enhance_with_fun_facts(questions, topic)
│   ├── Build prompt from questions + answers
│   ├── HTTP POST → OpenRouter or OpenAI API
│   ├── Parse JSON array response
│   ├── Attach fun_fact to each question
│   └── Returns: questions (with fun_facts added)
│   │
│   └── [on any error] → silently return unmodified questions
│
└── print_quiz(questions, topic, difficulty)
    ├── Header + metadata
    ├── For each question:
    │   ├── Shuffle answers
    │   ├── Print question + A/B/C/D choices
    │   └── Blank line separator
    ├── Answer key section
    │   └── For each question:
    │       ├── Correct answer (green)
    │       └── [fun_fact exists] → print in magenta
    └── Footer with attribution
```

## Module Dependency Graph

```
triviacraft.py
├── stdlib: argparse       — CLI argument parsing
├── stdlib: html           — html.unescape()
├── stdlib: json           — API response parsing, LLM response parsing
├── stdlib: os             — env vars (API keys), terminal size
├── stdlib: random         — answer shuffling
├── stdlib: sys            — stdout TTY check, stderr, exit
├── stdlib: textwrap       — help text formatting
├── stdlib: urllib.parse   — URL encoding
├── stdlib: urllib.request — HTTP GET/POST
└── stdlib: urllib.error   — HTTP error handling
```

## Data Flow

```
User Input (CLI args / interactive)
    │
    ▼
resolve_category() ────→ category_id (int or None)
    │
    ▼
fetch_trivia_questions() ──→ HTTP GET ──→ Open Trivia DB
    │                                          │
    │                                          ▼
    │                                    JSON response
    │                                          │
    ▼                                          │
decode_question() ◄────────────────────────────┘
    │
    ▼
[Optional] enhance_with_fun_facts() ──→ HTTP POST ──→ LLM API
    │                                                     │
    │                                                     ▼
    │                                              JSON fun facts
    │                                                     │
    ◄─────────────────────────────────────────────────────┘
    │
    ▼
print_quiz() ──→ stdout (terminal or pipe)
```

## Key Functions

| Function | Called By | Calls | Side Effects |
|----------|-----------|-------|-------------|
| `main()` | — | All below | Exit code |
| `parse_args()` | `main()` | — | None |
| `interactive_mode()` | `main()` | — | stdin read |
| `resolve_category()` | `main()` | CATEGORY_MAP, CATEGORY_ALIASES | None |
| `fetch_trivia_questions()` | `main()` | urllib.request.urlopen | HTTP GET |
| `decode_question()` | `main()` | html.unescape | None |
| `enhance_with_fun_facts()` | `main()` | urllib.request.urlopen | HTTP POST |
| `print_quiz()` | `main()` | — | stdout write |
| `list_topics()` | `main()` | — | stdout write |
| `llm_available()` | `enhance_with_fun_facts()` | os.environ | None |
