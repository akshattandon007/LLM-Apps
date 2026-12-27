"""speech_critic.py — Core LLM logic for ToastMaster speech critique.

Uses an OpenAI-compatible API endpoint to analyze and rewrite speech drafts.
Supports any OpenAI-compatible provider (OpenAI, OpenRouter, local Ollama, etc.)
"""

import json
import os
import re

import requests

# ── Configuration ──────────────────────────────────────────────────────────

API_URL = os.environ.get(
    "TOASTMASTER_API_URL",
    "https://api.openai.com/v1/chat/completions",
)
API_KEY = os.environ.get("TOASTMASTER_API_KEY", "")
MODEL = os.environ.get("TOASTMASTER_MODEL", "gpt-4o-mini")


# ── Prompt templates ───────────────────────────────────────────────────────

CRITIQUE_SYSTEM_PROMPT = """You are ToastMaster, an expert speech and toast-writing coach.  # noqa: E501
You have helped thousands of people write wedding toasts, eulogies, best-man speeches,
retirement send-offs, award acceptances, and graduation addresses.

Your job is to analyse a speech draft and return a JSON critique with this exact structure:  # noqa: E501

{
  "overall_score": <int 1-10>,
  "tone": {
    "label": "Too Formal" | "Too Casual" | "Just Right" | "Too Emotional" | "Too Dry",
    "detail": "<2-3 sentence explanation>"
  },
  "length": {
    "estimated_minutes": <float>,
    "words": <int>,
    "assessment": "Too Short" | "Too Long" | "Just Right"
  },
  "authenticity": {
    "score": <int 1-10>,
    "detail": "<what feels genuine or forced>"
  },
  "audience_fit": {
    "score": <int 1-10>,
    "detail": "<how well it suits the likely audience>"
  },
  "flagged_lines": [
    {
      "line": "<exact text>",
      "issue": "<what's wrong>",
      "severity": "minor" | "moderate" | "critical",
      "suggestion": "<how to fix>"
    }
  ],
  "rewrites": [
    {
      "original": "<flagged line or weak section>",
      "rewritten": "<improved version>",
      "reason": "<why the rewrite works better>"
    }
  ],
  "strengths": ["<strength 1>", "<strength 2>"],
  "overall_verdict": "<2-3 sentence final take>"
}

Rules:
- Be honest, not nice. If a joke will bomb, say so.
- Flag clichés ("love is a journey", "dictionary definition of love").
- Flag inside jokes the general audience won't get.
- Flag overly long sections.
- Flag anything inappropriate for the occasion.
- Suggest specific rewrites, not generic advice.
- Estimate speaking time at ~140 words per minute.
"""


# ── Core functions ─────────────────────────────────────────────────────────


def critique_speech(speech_text: str, occasion: str | None = None) -> dict:
    """Send a speech draft to the LLM and return a structured critique.

    Args:
        speech_text: The full speech draft text.
        occasion: Optional context (e.g. "wedding toast", "eulogy", "best man").

    Returns:
        Parsed critique dict, or error dict on failure.

    """
    user_prompt = (
        f"Occasion: {occasion or 'Not specified'}\n\nSpeech draft:\n\n{speech_text}"
    )

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": CRITIQUE_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.7,
        "max_tokens": 2000,
    }

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}",
    }

    try:
        resp = requests.post(API_URL, headers=headers, json=payload, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        content = data["choices"][0]["message"]["content"]

        # Try to parse JSON from the response
        return _extract_json(content)

    except requests.exceptions.ConnectionError:
        return _fallback_critique(
            speech_text,
            occasion,
            error="Could not connect to API. Check your network and API URL.",
        )
    except requests.exceptions.Timeout:
        return _fallback_critique(
            speech_text,
            occasion,
            error="API request timed out. Try a shorter speech or check your connection.",
        )
    except requests.exceptions.HTTPError as e:
        return _fallback_critique(
            speech_text,
            occasion,
            error=f"API returned {e.response.status_code}: {e.response.text[:200]}",
        )
    except (KeyError, IndexError, json.JSONDecodeError) as e:
        return _fallback_critique(
            speech_text, occasion, error=f"Failed to parse API response: {e}"
        )
    except Exception as e:  # ruff: ignore[catch-exception-or-base-exception]  # noqa: BLE001
        return _fallback_critique(speech_text, occasion, error=f"Unexpected error: {e}")


def _extract_json(text: str) -> dict:
    """Extract JSON from LLM response, handling markdown code blocks."""
    # Try direct parse first
    text = text.strip()
    if text.startswith("{"):
        return json.loads(text)

    # Try extracting from ```json ... ``` block
    match = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", text, re.DOTALL)
    if match:
        return json.loads(match.group(1).strip())

    # Try finding { ... } with relaxed matching
    match = re.search(r"(\{.*\})", text, re.DOTALL)
    if match:
        return json.loads(match.group(1))

    raise json.JSONDecodeError("No JSON found in response", text, 0)


def _fallback_critique(
    speech_text: str, occasion: str | None = None, error: str = "API unavailable"
) -> dict:
    """Fallback critique when API is unreachable.
    Provides basic metrics based on text analysis.
    """
    words = speech_text.split()
    word_count = len(words)
    estimated_minutes = round(word_count / 140, 1)

    # Basic text analysis
    sentences = re.split(r"[.!?]+", speech_text)
    sentences = [s.strip() for s in sentences if s.strip()]
    avg_sentence_length = round(word_count / max(len(sentences), 1), 1)

    # Detect clichés
    cliches = [
        "love is a journey",
        "dictionary definition",
        "when i met",
        "i knew from the moment",
        "you complete me",
        "soulmate",
        "better half",
        "tie the knot",
        "ball and chain",
        "happily ever after",
        "the one",
        "meant to be",
        "i can't believe",
        "today i stand before you",
    ]
    found_cliches = [c for c in cliches if c.lower() in speech_text.lower()]

    return {
        "overall_score": 5,
        "tone": {
            "label": "Unknown",
            "detail": f"API unavailable ({error}). Automated analysis only.",
        },
        "length": {
            "estimated_minutes": estimated_minutes,
            "words": word_count,
            "assessment": "Just Right"
            if 2 < estimated_minutes < 7
            else "Too Short"
            if estimated_minutes <= 2
            else "Too Long",
        },
        "authenticity": {
            "score": 5,
            "detail": f"Unable to assess authenticity without AI. Avg sentence length: {avg_sentence_length} words.",
        },
        "audience_fit": {
            "score": 5,
            "detail": "Unable to assess audience fit without AI.",
        },
        "flagged_lines": [
            {
                "line": cliche,
                "issue": "Common cliché — consider a more personal or original phrase.",
                "severity": "minor",
                "suggestion": "Replace with a specific memory or observation.",
            }
            for cliche in found_cliches
        ]
        if found_cliches
        else [
            {
                "line": "(no automated flags)",
                "issue": "Connect to an AI API for full critique with line-level analysis.",
                "severity": "minor",
                "suggestion": "Set TOASTMASTER_API_KEY and TOASTMASTER_API_URL environment variables.",
            },
        ],
        "rewrites": [
            {
                "original": "(no AI rewrites available)",
                "rewritten": "Set up an OpenAI-compatible API to get intelligent rewrites.",
                "reason": "The fallback mode does not generate rewrites.",
            },
        ],
        "strengths": [
            f"Speech is {word_count} words (~{estimated_minutes} min)",
            f"Contains {len(sentences)} sentences (avg {avg_sentence_length} words each)",
        ],
        "overall_verdict": f"⚠️ Running in offline mode. Connect an LLM API for full critique with tone analysis, "
        f"flagged lines, and intelligent rewrites. Estimated speaking time: {estimated_minutes} min.",
    }
