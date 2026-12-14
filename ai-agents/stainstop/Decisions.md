# Decisions.md — StainsTop

## 1. Project Scope: Photo-to-Instructions Stain Removal
**Decision:** Build a single-purpose AI app that takes a photo of a stain and returns step-by-step removal instructions tailored to the stain type and fabric.
**Rejected:** A general cleaning advice app (too broad), a laundry management app (too complex), a stain encyclopedia (passive, no AI). The photo-to-instructions loop is the core magical experience.

## 2. Knowledge Base vs. Pure LLM for Treatment
**Decision:** Use a curated JSON/dict knowledge base for treatment protocols, with AI vision only for stain/fabric identification.
**Rejected:** Having the LLM generate treatment instructions on every call (inconsistent quality, higher cost, risk of hallucinations like "use bleach on silk"). A curated KB guarantees accurate, safe instructions.

## 3. Knowledge Base Structure: (stain_type, fabric_group) Key
**Decision:** Key treatments by (stain_type, fabric_group) with a fallback to same-stain-type-any-fabric.
**Rejected:** Single flat list of treatments (too imprecise — cotton and silk need completely different treatments), or a complex decision tree (hard to maintain). The matrix approach covers 7 fabric groups × 18 stain types = 126 combinations with sensible defaults.

## 4. Stain Types: 17 Common + Unknown
**Decision:** Support 17 specific stain types plus "unknown" fallback, covering ~95% of household stains.
**Rejected:** Trying to cover every possible stain (hundreds of niche stains, diminishing returns), or a free-text approach (unpredictable). The 17 types are the most Googled stain problems.

## 5. Fabric Groups: 7 Care Categories
**Decision:** Group fabrics by care constraints (cotton_linen, polyester_synthetic, silk, wool, denim, upholstery_carpet, leather).
**Rejected:** Individual fabric types (hundreds, maintenance nightmare), or wash-temperature categories (too reductionist — silk and wool have different constraints despite both being cold-wash). The 7 groups map to distinct treatment approaches.

## 6. Vision Provider: OpenAI + Anthropic Dual Support
**Decision:** Support both OpenAI GPT-4o and Anthropic Claude for vision analysis, with auto-detection.
**Rejected:** Tying to a single provider (single point of failure), using a dedicated vision API like Plant.id or Google Vision (adds cost and auth complexity for a simple classification task). An LLM with vision can identify both stain and fabric in one call.

## 7. JSON Structured Output from Vision
**Decision:** Request structured JSON from the vision LLM (stain_type, fabric_description, confidence, reasoning).
**Rejected:** Free-text analysis (hard to parse programmatically), or multi-turn conversation (slow, expensive). JSON output allows deterministic treatment lookup.

## 8. CLI + Web (Gradio) Dual Interface
**Decision:** Build both a CLI tool (for direct use and scripting) and an optional Gradio web interface.
**Rejected:** Web-only (requires server, less portable), CLI-only (less accessible for non-technical users). The CLI is the primary interface; `--web` launches a Gradio UI for casual use.

## 9. Gradio vs. Flask/Streamlit for Web
**Decision:** Use Gradio for the web interface.
**Rejected:** Flask (requires manual HTML/CSS/JS, more boilerplate), Streamlit (good but heavier dependency). Gradio is the lightest path to a functional image-upload web app with the fewest lines of code.

## 10. API Keys from Environment Variables
**Decision:** Read API keys from OPENAI_API_KEY and ANTHROPIC_API_KEY environment variables.
**Rejected:** Hardcoded keys (security risk), .env file (one more dependency), interactive prompt (breaks automation). Environment variables are the standard for CLI tools.

## 11. Output Format: Rich Terminal + Compact + JSON
**Decision:** Support three output modes: rich formatted (default with box-drawing), compact (one-liner per section), and JSON (for programmatic use).
**Rejected:** Single output format (limiting — CLI users want readability, scripters want parseability). The `--json` and `--compact` flags serve both audiences.

## 12. No External Database or User Accounts
**Decision:** No database, no user accounts, no cloud storage of images.
**Rejected:** Adding user accounts (feature creep, auth complexity, privacy concerns with stain photos), saving stain history (nice but not essential for v1). The app is stateless — analyze and forget.

## 13. Warnings Section in Every Treatment
**Decision:** Every treatment includes a prominent "warnings" section with safety-critical information (no hot water on blood, no bleach on silk, etc.).
**Rejected:** Omitting warnings to keep output shorter (safety risk — wrong treatment can ruin fabric). Warnings are non-negotiable for a stain removal tool.

## 14. Fabric Keyword Matching for Group Detection
**Decision:** Use simple keyword matching to map fabric descriptions to fabric groups (e.g., "cotton" → cotton_linen, "silk" → silk).
**Rejected:** NLP-based classification (overkill for 7 categories), requiring the user to select from a list (more friction). Keyword matching catches ~90% of real descriptions; the user can override.

## 15. Urgency Labels with Timing
**Decision:** Every treatment includes an urgency label (e.g., "ASAP — within 5 minutes") to convey how time-sensitive the treatment is.
**Rejected:** Static instructions without timing (user doesn't know if they have 5 minutes or an hour). Time urgency is critical — the difference between "pour salt now" and "it's already set, use hydrogen peroxide."
