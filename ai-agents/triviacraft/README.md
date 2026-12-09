# 🎯 TriviaCraft

**Party trivia quiz generator.** Pick a topic and difficulty, get a ready-to-read quiz with answers you can deliver aloud. Print it, read it, play it — no screens needed after generation.

```bash
python triviacraft.py --topic "90s movies" --questions 10 --difficulty hard
```

## ✨ Features

- **20+ topics** — film, music, history, science, sports, video games, and more
- **3 difficulty levels** — easy, medium, hard
- **Interactive mode** — guided setup for when you're hosting
- **LLM-enhanced fun facts** — each answer gets a surprising one-liner (optional, needs API key)
- **Zero dependencies** — pure Python 3 stdlib
- **Print-ready output** — clean formatting with ANSI colors

## 🚀 Usage

```bash
# Quick quiz
python triviacraft.py --topic film --questions 5 --difficulty easy

# Interactive mode
python triviacraft.py --interactive

# See all available topics
python triviacraft.py --list-topics
```

### Options

| Flag | Description |
|------|-------------|
| `--topic`, `-t` | Quiz topic (e.g. "90s movies", "science", "history") |
| `--questions`, `-n` | Number of questions (1–50, default: 10) |
| `--difficulty`, `-d` | `easy`, `medium`, or `hard` |
| `--interactive`, `-i` | Guided setup mode |
| `--list-topics` | Show all available topics |
| `--no-llm` | Skip LLM fun fact enhancement |
| `--version`, `-v` | Show version |

### LLM Enhancement

Set `OPENROUTER_API_KEY` or `OPENAI_API_KEY` to get a fun fact with each answer:

```bash
export OPENROUTER_API_KEY="sk-or-..."
python triviacraft.py --topic "ancient rome" --questions 8
```

## 🔌 Data Source

Questions come from the **[Open Trivia Database](https://opentdb.com/)** — a free, community-contributed trivia API with thousands of questions across 24 categories. No API key required, no rate limit for casual use.

## 📦 No Dependencies

TriviaCraft uses only Python 3 standard library modules. No pip install needed.

## 🧪 Testing

```bash
python -m pytest tests/
```

## 📁 Structure

```
triviacraft/
├── triviacraft.py       # Main CLI
├── tests/
│   └── test_triviacraft.py
├── Decisions.md          # Design decisions
├── Flow.md               # Execution flow
├── README.md
└── requirements.txt
```
