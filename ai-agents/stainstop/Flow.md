# Flow.md — StainsTop

## Module Dependency Graph

```
stainstop.py  ──────────────▶ knowledge_base.py
    │                                │
    │                                ├── FABRIC_GROUPS (dict)
    │                                ├── FABRIC_KEYWORDS (dict)
    │                                ├── TREATMENTS (dict)
    │                                ├── get_treatment()
    │                                ├── get_all_stain_types()
    │                                ├── get_all_fabric_groups()
    │                                └── detect_fabric_group()
    │
    └─────────────────────────▶ vision.py
                                     │
                                     ├── _encode_image()
                                     ├── identify_stain_openai()
                                     ├── identify_stain_anthropic()
                                     └── identify_stain() [auto-dispatch]
```

## Function Call Chains

### Primary Flow: Photo → Instructions

```
main()
├── parse_args()
│
├── [if args.image]
│   ├── identify_stain(image_path, provider)
│   │   ├── [provider=auto] check OPENAI_API_KEY
│   │   │   ├── if set → identify_stain_openai(image_path)
│   │   │   │   ├── _encode_image(image_path) → base64 data URL
│   │   │   │   └── OpenAI client → chat.completions.create(model="gpt-4o")
│   │   │   │       └── response_format={"type": "json_object"}
│   │   │   └── returns {stain_type, stain_description, fabric_description, confidence, reasoning, model}
│   │   │
│   │   └── [if openai fails or not set]
│   │       └── identify_stain_anthropic(image_path)
│   │           ├── _encode_image() → base64
│   │           └── Anthropic client → messages.create(model="claude-sonnet-4")
│   │               └── returns {stain_type, ...}
│   │
│   ├── detect_fabric_group(fabric_description)
│   │   └── keyword matching against FABRIC_KEYWORDS dict
│   │
│   ├── get_treatment(stain_type, fabric_group)
│   │   ├── exact match in TREATMENTS[(stain_type, fabric_group)]
│   │   └── fallback: first TREATMENTS entry for same stain_type
│   │
│   └── format_treatment(treatment, stain_display, fabric_name)
│       └── assemble sections: urgency, immediate, pretreatment, wash, dry, warnings, alternative
│
├── [if --web]
│   └── web_mode()
│       └── Gradio Blocks UI
│           ├── process_image()
│           │   ├── save uploaded image to temp file
│           │   ├── identify_stain()
│           │   ├── detect_fabric_group()
│           │   └── get_treatment()
│           └── launch(server_name="0.0.0.0", port=7860)
│
├── [if --manual]
│   └── manual_mode()
│       ├── prompt stain type selection (numbered list)
│       ├── prompt_fabric_group() → numbered list of 7 groups
│       └── get_treatment() + format_treatment()
│
├── [if --list-stains]
│   └── list_stains()
│       └── iterate get_all_stain_types() → print with display names
│
├── [if --list-fabrics]
│   └── list_fabrics()
│       └── iterate get_all_fabric_groups() → print with traits
│
└── [if no args]
    └── interactive_mode()
        ├── prompt for image path
        ├── identify_stain() if file exists
        ├── detect_fabric_group()
        ├── get_treatment()
        └── format_treatment()
```

### Knowledge Base Lookup Flow

```
get_treatment(stain_type, fabric_group)
│
├── key = (stain_type, fabric_group)
│
├── if key in TREATMENTS:
│   └── return TREATMENTS[key] (dict with urgency, immediate, pretreatment, wash, dry, warnings, alternative)
│
├── else:
│   └── scan TREATMENTS for first entry with matching stain_type
│       ├── if found → return that treatment (generic for fabric)
│       └── if not found → return None
│
└── caller handles None with "no treatment found" message
```

### Fabric Group Detection Flow

```
detect_fabric_group(fabric_description: str)
│
├── normalize to lowercase
│
├── for each (keyword, group) in FABRIC_KEYWORDS:
│   ├── if keyword in fabric_description:
│   │   └── return group (e.g., "cotton_linen", "silk", "wool")
│   └── continue
│
└── return None (caller falls back to prompt or default)
```

## Data Flow

```
┌──────────┐     ┌────────────┐     ┌──────────────┐     ┌─────────────┐
│  Photo   │────▶│  Vision    │────▶│   Knowledge   │────▶│  Formatted  │
│  (file)  │     │  LLM API   │     │   Base        │     │  Output     │
└──────────┘     └────────────┘     └──────────────┘     └─────────────┘
                      │                    │
                      ▼                    ▼
              {stain_type,         {urgency,
               fabric_desc,        immediate,
               confidence}         pretreatment,
                                   wash, dry,
                                   warnings,
                                   alternative}
```

## File-to-File Dependencies

| Source File | Depends On | Direction |
|---|---|---|
| stainstop.py | knowledge_base.py | imports |
| stainstop.py | vision.py | imports |
| vision.py | — | standalone (stdlib + openai/anthropic SDK) |
| knowledge_base.py | — | standalone (no imports beyond stdlib) |

## Test Coverage Points

- `get_treatment()` exact match and fallback
- `detect_fabric_group()` keyword matching
- `identify_stain()` with mock image data
- `format_treatment()` all section permutations
- CLI argument parsing (--web, --manual, --list-stains, --list-fabrics, --json, --compact)
- Error handling (file not found, API failure, unknown stain type)
