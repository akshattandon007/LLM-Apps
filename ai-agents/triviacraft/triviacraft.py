#!/usr/bin/env python3
"""
triviacraft — Party trivia quiz generator.

Pick a topic and difficulty, get a ready-to-read quiz with answers.
Powers the "print and play" party game experience.

Usage:
    python triviacraft.py --topic "90s movies" --questions 10 --difficulty hard
    python triviacraft.py --interactive
    python triviacraft.py --list-topics
"""

import argparse
import html
import json
import os
import random
import sys
import textwrap
import urllib.error
import urllib.parse
import urllib.request

# ── Constants ────────────────────────────────────────────────────────────────

VERSION = "1.0.0"

OPENTDB_URL = "https://opentdb.com/api.php"  # nosec
OPENTDB_TOKEN_URL = "https://opentdb.com/api_token.php?command=request"

OPENROUTER_API = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_MODEL = "openai/gpt-4o-mini"

CATEGORY_MAP = {
    "general knowledge": 9,
    "books": 10,
    "film": 11,
    "music": 12,
    "musicals & theatres": 13,
    "television": 14,
    "video games": 15,
    "board games": 16,
    "science & nature": 17,
    "computers": 18,
    "mathematics": 19,
    "mythology": 20,
    "sports": 21,
    "geography": 22,
    "history": 23,
    "politics": 24,
    "art": 25,
    "celebrities": 26,
    "animals": 27,
    "vehicles": 28,
    "comics": 29,
    "gadgets": 30,
    "anime & manga": 31,
    "cartoon & animations": 32,
}

# Aliases so "90s movies" maps to "film"
CATEGORY_ALIASES = {
    "movies": "film",
    "movie": "film",
    "films": "film",
    "nineties": "film",
    "tv": "television",
    "tv shows": "television",
    "gaming": "video games",
    "science": "science & nature",
    "nature": "science & nature",
    "animals": "animals",
    "history": "history",
    "geography": "geography",
    "sports": "sports",
    "music": "music",
    "art": "art",
    "books": "books",
    "literature": "books",
    "mythology": "mythology",
    "comics": "comics",
    "anime": "anime & manga",
    "cartoons": "cartoon & animations",
    "general": "general knowledge",
    "trivia": "general knowledge",
    "random": None,  # special: no category filter
}

DIFFICULTIES = ["easy", "medium", "hard"]

# ── Helpers ──────────────────────────────────────────────────────────────────

def ansi(code, text):
    """Wrap text in ANSI escape code if stdout is a terminal."""
    if sys.stdout.isatty():
        return f"\033[{code}m{text}\033[0m"
    return text

def bold(text):
    return ansi("1", text)

def green(text):
    return ansi("92", text)

def yellow(text):
    return ansi("93", text)

def cyan(text):
    return ansi("96", text)

def magenta(text):
    return ansi("95", text)

def red(text):
    return ansi("91", text)

def dim(text):
    return ansi("2", text)

def header(text):
    try:
        width = min(72, os.get_terminal_size().columns if sys.stdout.isatty() else 72)
    except OSError:
        width = 72
    pad = (width - len(text) - 2) // 2
    pad = max(pad, 1)
    line = "═" * pad
    return f"\n{line} {bold(text)} {line}\n"

# ── Open Trivia DB ───────────────────────────────────────────────────────────

def resolve_category(topic):
    """Map a free-text topic to an Open Trivia DB category ID (or None)."""
    topic_lower = topic.strip().lower()

    # Direct match
    if topic_lower in CATEGORY_MAP:
        return CATEGORY_MAP[topic_lower]

    # Alias match
    if topic_lower in CATEGORY_ALIASES:
        alias = CATEGORY_ALIASES[topic_lower]
        if alias is None:
            return None  # "random"
        return CATEGORY_MAP.get(alias)

    # Fuzzy: check if topic contains any category name
    for name, cid in CATEGORY_MAP.items():
        if topic_lower in name or name in topic_lower:
            return cid

    # Fuzzy through aliases
    for alias, target in CATEGORY_ALIASES.items():
        if topic_lower in alias or alias in topic_lower:
            if target is None:
                return None
            return CATEGORY_MAP.get(target)

    return None


def fetch_trivia_questions(amount=10, category=None, difficulty=None):
    """Fetch questions from Open Trivia DB."""
    params = {"amount": min(amount, 50), "type": "multiple"}
    if category is not None:
        params["category"] = category
    if difficulty in DIFFICULTIES:
        params["difficulty"] = difficulty

    url = f"{OPENTDB_URL}?{urllib.parse.urlencode(params)}"
    try:  # nosec
        with urllib.request.urlopen(url, timeout=15) as resp:
            data = json.loads(resp.read().decode())
    except (urllib.error.URLError, json.JSONDecodeError, OSError) as e:
        print(f"{red('✗')} Failed to fetch from Open Trivia DB: {e}", file=sys.stderr)
        sys.exit(1)

    if data.get("response_code") != 0:
        msg = {
            1: "No results for this category/difficulty combo. Try a broader topic.",
            2: "Invalid parameter.",
            3: "Session token not found.",
            4: "Rate limited. Wait a few seconds.",
        }.get(data.get("response_code"), "Unknown error.")
        print(f"{red('✗')} Open Trivia DB error: {msg}", file=sys.stderr)
        sys.exit(1)

    return data.get("results", [])


def decode_question(q):
    """Decode HTML entities in a question dict."""
    return {
        "question": html.unescape(q["question"]),
        "correct": html.unescape(q["correct_answer"]),
        "incorrect": [html.unescape(a) for a in q["incorrect_answers"]],
        "category": html.unescape(q["category"]),
        "difficulty": q["difficulty"],
    }


# ── LLM Enhancement ──────────────────────────────────────────────────────────

def llm_available():
    """Check if an LLM API key is configured."""
    return bool(os.environ.get("OPENROUTER_API_KEY") or os.environ.get("OPENAI_API_KEY"))


def enhance_with_fun_facts(questions, topic):
    """Use an LLM to add fun facts and themed wrong answers to questions."""
    if not llm_available():
        return questions

    api_key = os.environ.get("OPENROUTER_API_KEY") or os.environ.get("OPENAI_API_KEY")
    is_openrouter = bool(os.environ.get("OPENROUTER_API_KEY"))

    prompt = (
        f"You are a trivia party host. I have {len(questions)} trivia questions "
        f"about '{topic}'. For EACH question, write ONE engaging fun fact "
        "(1 sentence) that relates to the correct answer. "
        "Return ONLY a JSON array of strings, one fun fact per question, in the same order.\n\n"
        "Questions:\n"
    )
    for i, q in enumerate(questions, 1):
        prompt += f"{i}. Q: {q['question']}\n   A: {q['correct']}\n"

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    if is_openrouter:
        headers["HTTP-Referer"] = "https://github.com/akshattandon007/LLM-Apps"
        headers["X-Title"] = "TriviaCraft"

    payload = {
        "model": OPENROUTER_MODEL if is_openrouter else "gpt-4o-mini",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7,
        "max_tokens": len(questions) * 80,
    }

    try:
        req = urllib.request.Request(
            OPENROUTER_API if is_openrouter else "https://api.openai.com/v1/chat/completions",
            data=json.dumps(payload).encode(),
            headers=headers,
            method="POST",
        )  # nosec
        with urllib.request.urlopen(req, timeout=30) as resp:
            result = json.loads(resp.read().decode())

        content = result["choices"][0]["message"]["content"]
        # Try to parse as JSON array
        content_clean = content.strip()
        if content_clean.startswith("```"):
            content_clean = content_clean.split("\n", 1)[-1]
            content_clean = content_clean.removesuffix("```")
            content_clean = content_clean.strip()

        fun_facts = json.loads(content_clean)
        if isinstance(fun_facts, list) and len(fun_facts) == len(questions):
            for i, ff in enumerate(fun_facts):
                questions[i]["fun_fact"] = ff
        else:
            # Fallback: try line-by-line
            for i, q in enumerate(questions):
                if i < len(fun_facts):
                    questions[i]["fun_fact"] = str(fun_facts[i])  # nosec
    except Exception:  # ruff: ignore[try-except-pass]  # noqa: S110, BLE001
        # LLM enhancement is optional — silently skip on failure
        pass

    return questions


# ── Output ───────────────────────────────────────────────────────────────────

def print_quiz(questions, topic, difficulty):
    """Print a beautiful formatted quiz."""
    print(header(f" 🎯 TRIVIA: {topic.upper()} "))
    print(dim(f"   Difficulty: {difficulty.capitalize() if difficulty else 'Mixed'}  ·  "
              f"{len(questions)} questions  ·  Good luck!\n"))

    for idx, q in enumerate(questions, 1):
        choices = q["incorrect"] + [q["correct"]]
        random.shuffle(choices)

        print(f"  {bold(f'Q{idx}.')} {q['question']}")
        for letter, choice in zip("ABCD", choices):
            print(f"     {yellow(letter)}) {choice}")
        print()

    # Answer key
    print(header(" ✅ ANSWER KEY "))
    for idx, q in enumerate(questions, 1):
        correct = green(f"✓ {q['correct']}")
        fun_fact = q.get("fun_fact")
        if fun_fact:
            print(f"  {bold(f'Q{idx}:')} {correct}  {dim('—')} {magenta(fun_fact)}")
        else:
            print(f"  {bold(f'Q{idx}:')} {correct}")

    print()
    print(dim("  Generated by TriviaCraft — powered by Open Trivia DB"))
    if llm_available():
        print(dim("  ✨ Enhanced with LLM fun facts"))
    print()


# ── Interactive Mode ─────────────────────────────────────────────────────────

def interactive_mode():
    """Guide the user through quiz creation interactively."""
    print(header(" 🎲 TRIVIACRAFT — Interactive Mode "))
    print("I'll help you build the perfect party quiz.\n")

    # Topic
    print("Available topics: film, music, history, geography, science, sports,")
    print("  television, video games, animals, art, books, general, random\n")
    topic = input(f"  {cyan('?')} Topic [{dim('random')}]: ").strip() or "random"

    # Difficulty
    diff_input = input(f"  {cyan('?')} Difficulty [{dim('medium')}] (easy/medium/hard): ").strip().lower()
    difficulty = diff_input if diff_input in DIFFICULTIES else "medium"

    # Number of questions
    num_input = input(f"  {cyan('?')} Number of questions [{dim('10')}]: ").strip()
    try:
        num = max(1, min(50, int(num_input)))
    except (ValueError, TypeError):
        num = 10

    print()
    return topic, difficulty, num


# ── Main ─────────────────────────────────────────────────────────────────────

def list_topics():
    """Print available topics and their aliases."""
    print(header(" 📋 TRIVIACRAFT — Available Topics "))
    print(f"  {'Topic':<28} {'Category ID':<12} {'Aliases':<20}")
    print(f"  {'─'*28} {'─'*12} {'─'*20}")
    for name, cid in sorted(CATEGORY_MAP.items(), key=lambda x: x[0]):
        aliases = [a for a, t in CATEGORY_ALIASES.items() if t == name]
        alias_str = ", ".join(aliases[:3]) if aliases else "—"
        print(f"  {name:<28} {cid:<12} {alias_str:<20}")
    print(f"\n  {bold('random')} — picks from all categories")
    print()


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="🎯 TriviaCraft — Party trivia quiz generator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""\
            Examples:
              triviacraft.py --topic "90s movies" --questions 10 --difficulty hard
              triviacraft.py --topic science --questions 5 --difficulty easy
              triviacraft.py --interactive
              triviacraft.py --list-topics
        """),
    )
    parser.add_argument("--topic", "-t", default=None,
                        help="Quiz topic (e.g. '90s movies', 'science', 'history')")
    parser.add_argument("--questions", "-n", type=int, default=10,
                        help="Number of questions (1-50, default: 10)")
    parser.add_argument("--difficulty", "-d", choices=DIFFICULTIES, default=None,
                        help="Difficulty level: easy, medium, hard")
    parser.add_argument("--interactive", "-i", action="store_true",
                        help="Interactive guided mode")
    parser.add_argument("--list-topics", action="store_true",
                        help="List all available topics and exit")
    parser.add_argument("--no-llm", action="store_true",
                        help="Skip LLM fun fact enhancement")
    parser.add_argument("--version", "-v", action="version",
                        version=f"TriviaCraft v{VERSION}")
    return parser.parse_args(argv)


def main():
    args = parse_args()

    if args.list_topics:
        list_topics()
        return

    # Get params
    if args.interactive:
        topic, difficulty, num = interactive_mode()
    else:
        if not args.topic:
            print(f"{red('✗')} Use --topic or --interactive to choose a topic.", file=sys.stderr)
            print(f"  Try: {cyan('triviacraft.py --list-topics')}", file=sys.stderr)
            sys.exit(1)
        topic = args.topic
        difficulty = args.difficulty
        num = max(1, min(50, args.questions))

    # Resolve category
    category_id = resolve_category(topic)
    if category_id is None and topic.lower() != "random":
        print(f"{yellow('⚠')} Topic '{topic}' not found in Open Trivia DB. "
              f"Fetching from all categories instead.")
        print(f"  Use {cyan('--list-topics')} to see available topics.\n")
        category_id = None

    print(f"{cyan('◐')} Fetching {num} trivia questions...", end=" ", file=sys.stderr)
    sys.stderr.flush()

    questions_raw = fetch_trivia_questions(
        amount=num,
        category=category_id,
        difficulty=difficulty if difficulty in DIFFICULTIES else None,
    )

    if not questions_raw:
        print(f"\n{red('✗')} No questions returned. Try a different topic or difficulty.", file=sys.stderr)
        sys.exit(1)

    questions = [decode_question(q) for q in questions_raw]

    # Trim to requested number
    questions = questions[:num]

    print(f"{green('✓')} Got {len(questions)} questions!", file=sys.stderr)

    # LLM enhancement
    if not args.no_llm and llm_available():
        print(f"{cyan('◐')} Enhancing with fun facts...", end=" ", file=sys.stderr)
        sys.stderr.flush()
        questions = enhance_with_fun_facts(questions, topic)
        print(f"{green('✓')} Done!", file=sys.stderr)
    elif not args.no_llm and not llm_available():
        print(f"{dim('(no LLM key — skipping fun facts)')}", file=sys.stderr)

    print(file=sys.stderr)

    # Print the quiz
    print_quiz(questions, topic, difficulty)


if __name__ == "__main__":
    main()
