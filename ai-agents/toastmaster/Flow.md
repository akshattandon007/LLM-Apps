# Flow.md — ToastMaster

## Module Dependency Graph

```
app.py
  └── speech_critic.py
        └── requests (external lib)
```

No other internal modules. `templates/index.html` is rendered by Flask's Jinja2 engine.

## Execution Flow

### Request Flow (POST /critique)

```
User submits speech draft
  │
  ▼
Browser (index.html)
  │  fetch('/critique', POST, JSON body: {speech, occasion})
  │
  ▼
app.py:critique()
  │  Validate input (not empty, min 20 chars)
  │  Extract speech text and optional occasion
  │
  ▼
speech_critic.py:critique_speech(speech_text, occasion)
  │
  ├── Build prompt payload (system prompt + user message)
  ├── POST to configured API endpoint
  │     ├── Success → parse JSON from LLM response
  │     │     └── _extract_json() handles:
  │     │           ├── Direct JSON parse
  │     │           ├── JSON inside ```json code blocks
  │     │           └── JSON embedded in text
  │     │
  │     ├── ConnectionError → _fallback_critique()
  │     ├── Timeout → _fallback_critique()
  │     ├── HTTPError → _fallback_critique()
  │     └── ParseError → _fallback_critique()
  │
  ▼
Return JSON to browser
  │
  ▼
Browser (index.html)
  │  renderResults(data)
  │     ├── Score ring (1-10, color-coded)
  │     ├── Overall verdict text
  │     ├── Metrics grid (tone, length, authenticity, audience fit)
  │     ├── Strengths tags
  │     ├── Flagged lines (severity-bordered cards)
  │     └── Rewrites (strikethrough original → green rewritten)
  │
  ▼
User sees full critique
```

### Page Load Flow (GET /)

```
Browser requests /
  │
  ▼
app.py:index()
  │  render_template("index.html")
  │
  ▼
Browser displays:
  ├── Header with app name/tagline
  ├── Occasion dropdown (optional)
  ├── Speech textarea
  ├── Critique button
  ├── Results section (hidden until first critique)
  └── Footer
```

### Fallback Flow

```
API unavailable → critique_speech() catches exception
  │
  ▼
_fallback_critique(speech_text, occasion, error)
  │  Calculate word count, estimated minutes (140 wpm)
  │  Calculate average sentence length
  │  Detect clichés from known list
  │
  ▼
Return offline critique with:
  ├── Score = 5/10 (neutral)
  ├── Tone = "Unknown" with error explanation
  ├── Length = calculated from word count
  ├── Basic cliché flags (if any found)
  └── Verdict explaining offline mode + setup instructions
```

## Data Flow Diagram

```
┌─────────────┐     POST /critique      ┌──────────────────┐
│   Browser   │ ──────────────────────►  │   Flask App      │
│  (vanilla   │                          │  (app.py)        │
│   JS/HTML)  │ ◄────────────────────── │                  │
└─────────────┘     JSON response        └───────┬──────────┘
                                                 │
                                          ┌──────▼──────────┐
                                          │  speech_critic  │
                                          │  .py            │
                                          │                 │
                                          │  POST payload   │
                                          │  to LLM API     │
                                          └──────┬──────────┘
                                                 │
                                          ┌──────▼──────────┐
                                          │  OpenAI-compat  │
                                          │  API endpoint   │
                                          │  (configured)   │
                                          └─────────────────┘
```

## Environment Variable Flow

```
TOASTMASTER_API_URL ──► speech_critic.API_URL (default: https://api.openai.com/v1/chat/completions)
TOASTMASTER_API_KEY ──► speech_critic.API_KEY (default: "")
TOASTMASTER_MODEL   ──► speech_critic.MODEL   (default: "gpt-4o-mini")
PORT                ──► app.py:port           (default: 5000)
FLASK_DEBUG         ──► app.py:debug          (default: false)
```

## Function Call Chain

```
app.py
├── index()                      [GET  /] → render_template("index.html")
└── critique()                   [POST /critique]
    └── critique_speech(text, occasion)   [speech_critic.py]
        ├── _extract_json(raw_text)        [parse LLM output]
        └── _fallback_critique(...)        [offline mode]

speech_critic.py
├── critique_speech()            [main entry]
│   ├── _extract_json()          [JSON parser]
│   └── _fallback_critique()     [fallback analyzer]
└── _fallback_critique()         [offline text analysis]
    └── (no sub-functions — self-contained)

templates/index.html
└── critique()                   [JS: fetch POST /critique]
    └── renderResults(data)      [JS: render critique to DOM]
```
