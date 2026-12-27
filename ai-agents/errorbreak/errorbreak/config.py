"""Configuration via environment variables."""

import json
import os
from pathlib import Path

# Allow overriding the config dir with an env var
_CONFIG_DIR = Path(
    os.environ.get("ERRORBREAK_CONFIG_DIR", Path.home() / ".config" / "errorbreak")
)


def _load_json(path: Path) -> dict:
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


class Settings:
    """Typed settings loaded from env vars and optional config file."""

    def __init__(self) -> None:
        config = _load_json(_CONFIG_DIR / "config.json")
        self.provider: str = os.environ.get("ERRORBREAK_PROVIDER") or config.get(
            "provider", "openrouter"
        )
        self.api_key: str = os.environ.get("ERRORBREAK_API_KEY") or config.get(
            "api_key", ""
        )
        self.model: str = os.environ.get("ERRORBREAK_MODEL") or config.get(
            "model",
            "google/gemini-2.0-flash-exp:free",  # OpenRouter free vision model
        )
        self.max_tokens: int = int(
            os.environ.get("ERRORBREAK_MAX_TOKENS") or config.get("max_tokens", 1024)
        )
        self.temperature: float = float(
            os.environ.get("ERRORBREAK_TEMPERATURE") or config.get("temperature", 0.3)
        )

    @property
    def configured(self) -> bool:
        return bool(self.api_key)

    def as_dict(self) -> dict:
        return {
            "provider": self.provider,
            "model": self.model,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
        }


settings = Settings()
