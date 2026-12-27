"""Core analysis engine — sends error screenshots to an LLM vision API."""

from __future__ import annotations

import base64
import json
import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

import httpx

from errorbreak.config import settings

# -- Data model ----------------------------------------------------------------


@dataclass
class AnalysisResult:
    error_type: str
    plain_english: str
    severity: str  # "info" | "warning" | "error" | "critical"
    root_cause: str
    fix_steps: list[str]
    code_context: str = ""
    source_field: str = "live"


@dataclass
class AnalysisError:
    message: str
    details: str = ""
    source_field: str = "error"


# -- Public API ----------------------------------------------------------------


def analyze_image(image_path: str) -> AnalysisResult:
    """Analyze an error screenshot image and return fix steps.

    Args:
        image_path: Local path or HTTP(S) URL to the screenshot.

    Returns:
        An AnalysisResult with the error breakdown.

    Raises:
        FileNotFoundError: If the local image does not exist.
        RuntimeError: If the API call fails or returns an unexpected response.

    """
    image_data = _load_image(image_path)
    prompt = _build_prompt(image_data)
    raw = _call_llm(prompt)
    return _parse_response(raw)


def analyze_text(error_text: str) -> AnalysisResult:
    """Analyze a pasted error message directly (no screenshot needed).

    Args:
        error_text: The error message text from a terminal, log, or dialog.

    Returns:
        An AnalysisResult with the error breakdown.

    """
    prompt = _build_text_prompt(error_text)
    raw = _call_llm(prompt)
    return _parse_response(raw)


# -- Internal helpers ----------------------------------------------------------

IMG_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}


def _load_image(path_or_url: str) -> dict:
    """Return a dict with ``mime_type`` and ``data`` (base64) for the image."""
    parsed = urlparse(path_or_url)

    # Remote URL
    if parsed.scheme in ("http", "https"):
        resp = httpx.get(path_or_url, timeout=30)
        resp.raise_for_status()
        ext = os.path.splitext(parsed.path)[1].lower()
        if ext not in IMG_EXTENSIONS:
            ext = ".png"
        return {
            "mime_type": f"image/{ext.lstrip('.')}",
            "data": base64.b64encode(resp.content).decode(),
        }

    # Local file
    path = Path(path_or_url)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {path_or_url}")
    if path.suffix.lower() not in IMG_EXTENSIONS:
        raise ValueError(
            f"Unsupported image format: {path.suffix} (supported: {sorted(IMG_EXTENSIONS)})"
        )

    return {
        "mime_type": f"image/{path.suffix.lstrip('.')}",
        "data": base64.b64encode(path.read_bytes()).decode(),
    }


def _build_prompt(image_data: dict) -> list[dict]:
    """Build a multimodal chat prompt for the LLM."""
    return [
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": (
                        "You are an AI that analyzes error screenshots. "
                        "The image below is a screenshot of an error message, error dialog, "
                        "or error log. Identify the error and return your analysis as a JSON object "
                        "with these exact keys (no markdown, no backticks, pure JSON):\n\n"
                        "{\n"
                        '  "error_type": "short label like FileNotFoundError or HTTP 503",\n'
                        '  "plain_english": "one-sentence plain-English summary",\n'
                        '  "severity": "info|warning|error|critical",\n'
                        '  "root_cause": "2-3 sentence explanation of why this happened",\n'
                        '  "fix_steps": ["Step 1: ...", "Step 2: ...", "Step 3: ..."],\n'
                        '  "code_context": "optional relevant code snippet or config file context"\n'
                        "}\n\n"
                        "Be specific -- mention actual file paths, variable values, or URLs when visible."
                    ),
                },
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:{image_data['mime_type']};base64,{image_data['data']}",
                    },
                },
            ],
        },
    ]


def _build_text_prompt(error_text: str) -> list[dict]:
    """Build a text-only prompt for the LLM."""
    return [
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": (
                        "You are an AI that analyzes error messages. "
                        f"Here is the error message:\n\n---\n{error_text}\n---\n\n"
                        "Return your analysis as a JSON object "
                        "with these exact keys (no markdown, no backticks, pure JSON):\n\n"
                        "{\n"
                        '  "error_type": "short label like FileNotFoundError",\n'
                        '  "plain_english": "one-sentence plain-English summary",\n'
                        '  "severity": "info|warning|error|critical",\n'
                        '  "root_cause": "2-3 sentence explanation of why this happened",\n'
                        '  "fix_steps": ["Step 1: ...", "Step 2: ...", "Step 3: ..."],\n'
                        '  "code_context": "optional relevant code snippet or config file context"\n'
                        "}\n\n"
                        "Be specific and actionable."
                    ),
                },
            ],
        },
    ]


# -- LLM call via OpenRouter ---------------------------------------------------


def _call_llm(messages: list[dict]) -> dict:
    """Send the prompt to OpenRouter and return the parsed response JSON."""
    if not settings.configured:
        raise RuntimeError(
            "ERRORBREAK_API_KEY is not set. "
            "Run: export ERRORBREAK_API_KEY='your-openrouter-key'",
        )

    headers = {
        "Authorization": f"Bearer {settings.api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/akshattandon007/LLM-Apps",
    }

    body = {
        "model": settings.model,
        "messages": messages,
        "max_tokens": settings.max_tokens,
        "temperature": settings.temperature,
    }

    resp = httpx.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers=headers,
        json=body,
        timeout=60,
    )

    if resp.status_code != 200:
        detail = resp.text[:500]
        raise RuntimeError(f"OpenRouter API error {resp.status_code}: {detail}")

    data = resp.json()
    choice = data.get("choices", [{}])[0]
    content = choice.get("message", {}).get("content", "")

    if not content:
        raise RuntimeError(
            "LLM returned empty content — model may have been filtered or refused."
        )

    return _extract_json(content)


def _extract_json(text: str) -> dict:
    """Extract a JSON object from the LLM response, tolerating markdown fences."""
    cleaned = text.strip()
    # Remove ```json ... ``` fences
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return json.loads(cleaned)


def _parse_response(raw: dict) -> AnalysisResult:
    """Convert the parsed JSON dict into an AnalysisResult."""
    return AnalysisResult(
        error_type=raw.get("error_type", "Unknown"),
        plain_english=raw.get("plain_english", ""),
        severity=raw.get("severity", "error"),
        root_cause=raw.get("root_cause", ""),
        fix_steps=raw.get("fix_steps", []),
        code_context=raw.get("code_context", ""),
    )


# -- Simulated fallback --------------------------------------------------------


def _simulate_analysis(image_path: str) -> AnalysisResult:
    """Return simulated data when no API key is available (for demo/testing)."""
    _ = image_path  # unused in simulation
    return AnalysisResult(
        error_type="FileNotFoundError",
        plain_english="Python can't find a file you're trying to open.",
        severity="error",
        root_cause="You tried to open a file that doesn't exist at the path you specified. "
        "This often happens when the file was moved, renamed, or the path has a typo.",
        fix_steps=[
            "Check that the file path is spelled correctly.",
            "Verify the file exists at that location using `ls` or File Explorer.",
            "Use an absolute path or ensure the working directory is correct.",
            "Add error handling with try/except to show a helpful message.",
        ],
        code_context="with open('/path/to/missing.csv', 'r') as f:\n    data = f.read()",
        source_field="simulated",
    )
