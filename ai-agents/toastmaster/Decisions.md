# Decisions.md — ToastMaster

## 1. Problem: People freeze writing high-stakes speeches
Most people give only 3-5 important speeches in their life (wedding toast, eulogy, best man, award acceptance, retirement). Generic templates from the internet sound like Hallmark cards and don't catch real issues (jokes that bomb, clichés, wrong tone for the audience).

**Chosen solution**: An AI speech coach that takes a draft and returns a structured critique with specific flagged lines, rewrites, tone/length/authenticity scores, and an overall verdict.

## 2. Architecture: Flask single-page app over API-only or full framework
**Alternatives considered**: 
- Pure CLI tool (no, needs a UI for non-technical users)
- FastAPI (overkill for one route)
- Streamlit (heavier dependency, less control over styling)
- Next.js (way too heavy for a day build)
- **Chosen**: Flask with a single HTML template. Minimal dependencies, simple routing, easy to deploy anywhere.

## 3. LLM interface: requests library over OpenAI Python SDK
**Alternatives considered**:
- `openai` Python package (adds dependency, version management hassle)
- `anthropic` SDK (vendor lock-in)
- LangChain (massive overkill for a single prompt)
- **Chosen**: Direct `requests.post()` to an OpenAI-compatible API endpoint. Works with OpenAI, OpenRouter, local Ollama, or any OpenAI-compatible provider. Zero vendor lock-in, minimal deps.

## 4. Configuration: Environment variables over config file or hardcoded
**Alternatives considered**:
- Hardcoded API key (security risk, can't commit to git)
- Config file (another file to manage, path issues in deployment)
- `.env` file with python-dotenv (adds dependency)
- **Chosen**: Environment variables `TOASTMASTER_API_KEY`, `TOASTMASTER_API_URL`, `TOASTMASTER_MODEL`. Works with any deployment platform (Heroku, Railway, Fly.io, Docker). Falls back to sensible defaults (OpenAI GPT-4o-mini).

## 5. Fallback mode: Offline analysis when API is unavailable
**Alternatives considered**:
- Crash with an error (bad UX)
- Hard fail with "set up API key" message (frustrating)
- **Chosen**: Graceful fallback that provides basic text analysis (word count, estimated speaking time, cliché detection) and explains how to connect an API. Users get value even before setting up a key.

## 6. Response format: JSON over streaming or plain text
**Alternatives considered**:
- Stream tokens (complex frontend, overkill for a critique tool)
- Return raw LLM text (unreliable parsing)
- **Chosen**: Structured JSON with a specific schema. Frontend renders each section (score, metrics, flags, rewrites) independently. LLM is prompted to return valid JSON; `_extract_json()` handles markdown-wrapped responses robustly.

## 7. Prompt engineering: Single system prompt with structured output
**Alternatives considered**:
- Chain-of-thought then output (longer, more tokens, less reliable JSON)
- Multiple LLM calls (more latency, more cost)
- Few-shot with examples (more tokens, less generalizable)
- **Chosen**: Single system prompt that specifies exact JSON schema, rules for honesty, and specific behaviors (flag clichés, flag inside jokes, estimate speaking time at 140 wpm). The LLM gets the instruction once and returns a complete critique.

## 8. Frontend: Vanilla JS over React/Vue/Svelte
**Alternatives considered**:
- React (npm, build step, JSX compilation, heavyweight for one page)
- Vue (similar complexity)
- Alpine.js (lighter but another dependency to learn)
- **Chosen**: Vanilla ES6 with `fetch()` and template literals. Zero build step, zero npm, zero frameworks. One HTML file that works in every modern browser. The critique results render through a single `renderResults()` function.

## 9. Deployment: Gunicorn + Flask over built-in dev server
**Alternatives considered**:
- `flask run` dev server (not production-safe)
- uWSGI (complex config)
- Waitress (less common)
- **Chosen**: Gunicorn in requirements.txt. The standard production WSGI server for Flask. Simple: `gunicorn app:app`.

## 10. Styling: Dark theme with gold accent over light or neutral
**Alternatives considered**:
- Bootstrap (heavy, generic look)
- Tailwind (build step required)
- Light theme (less "app-like" feel)
- **Chosen**: Custom dark theme with gold gradient (matching the "toast" + "gold" theme). Hand-written CSS with CSS custom properties for theming. Responsive, works on mobile.

## 11. Error handling: User-friendly messages over raw tracebacks
**Alternatives considered**:
- Return tracebacks (security risk, confusing)
- Generic "something went wrong" (unhelpful)
- **Chosen**: Specific error messages for each failure mode (connection error, timeout, HTTP error, parse error). The fallback critique includes the error reason so users know what to fix.

## 12. No database, no accounts, no state
**Alternatives considered**:
- User accounts with saved speeches (complex, privacy concerns)
- History/recent critiques (adds database dependency)
- Rate limiting per IP (needs state)
- **Chosen**: Stateless. Every critique is a single request-response. No cookies, no sessions, no database. Users can deploy and share without managing user data. Privacy-friendly — the speech text goes to the LLM API and is not stored anywhere.
