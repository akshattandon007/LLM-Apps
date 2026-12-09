# Decisions.md — TriviaCraft

## 1. Pure stdlib vs. requests library
**Decision:** Use Python 3 stdlib only (urllib, json, html, argparse).
**Rejected:** Adding `requests` as a dependency. The stdlib `urllib` is sufficient for two simple API calls. Zero-dependency means the project runs immediately with no `pip install`, which matters for a party tool you might grab on someone else's laptop.

## 2. Open Trivia DB vs. building a custom question bank
**Decision:** Use Open Trivia DB as the primary data source.
**Rejected:** Building a static question bank (maintenance burden, limited scope, legal uncertainty). Open Trivia DB has 4000+ CC-licensed questions across 24 categories, is free with no auth, and has been stable since 2015.

## 3. CLI-first vs. web UI
**Decision:** CLI with clean terminal output.
**Rejected:** Web UI (Flask/Streamlit) — adds complexity, requires a server, and defeats the "print and play" use case. The tool is meant to generate a quiz you print or read aloud, not an interactive web app.

## 4. LLM integration: required vs. optional
**Decision:** Make LLM enhancement optional via environment variable.
**Rejected:** Requiring an API key (creates friction, excludes users without keys). Making it always-on (adds latency, cost). Optional enhancement with a silent fallback gives everyone the core experience and power users the bonus.

## 5. Category mapping: exact match vs. fuzzy matching
**Decision:** Support exact names, aliases, and substring matching.
**Rejected:** Requiring exact Open Trivia DB category names (unfriendly — "Film" vs "90s movies"). A three-tier resolution (exact → alias → substring) lets users type naturally.

## 6. Single file vs. module package
**Decision:** Single-file CLI (`triviacraft.py`) with a `tests/` directory.
**Rejected:** Splitting into a module package (`src/triviacraft/`) — over-engineering for a ~500-line tool. Single file is easier to share, run, and modify.

## 7. Output format: ANSI colors vs. plain text
**Decision:** ANSI colors when stdout is a TTY, plain text otherwise.
**Rejected:** Always plain (boring on terminals). Always colored (garbage when piped to a file). The `isatty()` check gives the best of both.

## 8. Answer key position: bottom vs. inline
**Decision:** Print questions first, then answer key at the bottom.
**Rejected:** Showing answers inline after each question (ruins the quiz format). Bottom answer key lets you print page 1 (questions) and page 2 (answers) separately.

## 9. LLM provider: OpenRouter vs. direct OpenAI
**Decision:** Support both, default to OpenRouter if OPENROUTER_API_KEY is set.
**Rejected:** Locking to one provider. OpenRouter gives access to many models with a single key, but direct OpenAI users shouldn't need to sign up for another service.

## 10. Question shuffling: shuffle answers per question
**Decision:** Shuffle the correct answer among the incorrect ones before display.
**Rejected:** Keeping correct answer in a fixed position (e.g., always first) — makes the quiz trivially solvable without knowledge.

## 11. Interactive mode: full guided setup
**Decision:** Build an interactive mode for non-CLI users.
**Rejected:** CLI-only (intimidating for party hosts who aren't developers). Interactive mode prompts for each parameter with sensible defaults.

## 12. Error handling: graceful vs. crash-on-error
**Decision:** User-friendly error messages for API failures, network errors, and invalid input.
**Rejected:** Letting exceptions propagate with raw tracebacks. The target audience includes non-developers hosting parties.

## 13. Fun fact prompt design
**Decision:** Single LLM call returning a JSON array of all fun facts.
**Rejected:** One LLM call per question (N API calls = slow + expensive). JSON array response in a single call is efficient and the model handles it well.

## 14. HTML entity decoding
**Decision:** Decode HTML entities from Open Trivia DB responses.
**Rejected:** Passing through raw HTML entities (quizzes show `&amp;` instead of `&`). Open Trivia DB returns HTML-encoded strings, so `html.unescape()` is mandatory for readability.
