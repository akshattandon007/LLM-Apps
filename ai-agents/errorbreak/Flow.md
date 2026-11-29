# Errorbreak — Flow & Architecture

## Entry Point → Execution Path

```
user: errorbreak <screenshot.png>
  └─ cli.py:main(argv)
       ├─ argparse parses args
       ├─ No API key? → _simulate_analysis()
       │                       └─ returns AnalysisResult(error_type="FileNotFoundError", ...)
       ├─ --text flag? → analyze_text(error_text)
       │                    └─ _build_text_prompt() -> _call_llm() -> _parse_response()
       ├─ image path? → analyze_image(image_path)
       │                    ├─ _load_image()       # local file or URL → base64 + mime_type
       │                    ├─ _build_prompt()     # multimodal user message
       │                    ├─ _call_llm()         # POST OpenRouter API
       │                    │    ├─ httpx.post("https://openrouter.ai/api/v1/chat/completions")
       │                    │    └─ response.json()["choices"][0]["message"]["content"]
       │                    ├─ _extract_json()     # strip ```json fences, json.loads
       │                    └─ _parse_response()   # dict → AnalysisResult
       └─ --json flag? → json.dumps(asdict(result))
       └─ default → _fmt_result()                 # styled terminal output
```

## Module Dependency Graph

```
errorbreak/
├── __init__.py           # version string only
├── cli.py                # entry point
│   └── imports:
│       ├── errorbreak.analyzer: analyze_image, analyze_text, _simulate_analysis
│       └── errorbreak.config: settings
├── analyzer.py            # core logic
│   └── imports:
│       ├── errorbreak.config: settings
│       ├── base64          # stdlib — image encoding
│       ├── httpx            # external — HTTP client for API calls & remote image fetch
│       ├── json             # stdlib — response parsing
│       └── dataclasses      # stdlib — AnalysisResult model
└── config.py               # settings singleton
    └── imports:
        ├── os               # stdlib — env vars
        ├── json             # stdlib — config file
        └── pathlib.Path     # stdlib — file paths
```

## Data Flow

```
User Input
    │
    ▼
Load Image ──► base64 encode ──► Build Multimodal Prompt
    │                                  │
    │                                  ▼
    └── (or pasted text) ──────────► Build Text Prompt
                                         │
                                         ▼
                                    OpenRouter API
                                    POST /chat/completions
                                         │
                                         ▼
                                    Response JSON
                                         │
                                         ▼
                                    _extract_json()
                                         │
                                         ▼
                                    _parse_response() → AnalysisResult
                                         │
                                         ▼
                                    CLI Output
                                    ┌─ Formatted text (default)
                                    └─ Raw JSON (--json flag)
```

## Key Data Structures

### AnalysisResult (dataclass)
| Field         | Type          | Description                                    |
|---------------|---------------|------------------------------------------------|
| error_type    | str           | Short label: ValueError, HTTP 503, etc.        |
| plain_english | str           | One-sentence plain-English summary             |
| severity      | str           | info / warning / error / critical              |
| root_cause    | str           | 2-3 sentence explanation                       |
| fix_steps     | list[str]     | Actionable steps to resolve                    |
| code_context  | str           | Optional relevant code/config snippet          |
| source_field  | str           | "live" or "simulated" — data provenance        |

### Prompt shapes

**Image mode (multimodal):**
```json
[
  {"role": "user", "content": [
    {"type": "text", "text": "You are an AI that analyzes error screenshots..."},
    {"type": "image_url", "image_url": {"url": "data:image/png;base64,..."}}
  ]}
]
```

**Text mode:**
```json
[
  {"role": "user", "content": [
    {"type": "text", "text": "You are an AI... Here is the error:\n---\nModuleNotFoundError\n---\n..."}
  ]}
]
```

## Error Paths

| Scenario                        | Where caughtt | Response                                  |
|---------------------------------|---------------|-------------------------------------------|
| Image file not found            | _load_image   | FileNotFoundError → exit 1                |
| Unsupported image format        | _load_image   | ValueError → exit 1                       |
| API key not configured          | _call_llm     | RuntimeError (with setup instructions)    |
| OpenRouter returns non-200      | _call_llm     | RuntimeError (with status + detail)       |
| LLM returns empty content       | _call_llm     | RuntimeError (model filtered/refused)     |
| JSON parsing fails              | _extract_json | json.JSONDecodeError → propagates up      |
| HTTP timeout (image download)   | httpx.get     | httpx.TimeoutException → propagates up    |
| HTTP timeout (API call)         | httpx.post    | httpx.TimeoutException → propagates up    |