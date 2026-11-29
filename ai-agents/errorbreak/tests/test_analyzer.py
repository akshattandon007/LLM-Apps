"""Tests for errorbreak analyzer."""

from __future__ import annotations

import json
import os
from pathlib import Path
from unittest.mock import patch

import httpx
import pytest

from errorbreak.analyzer import (
    AnalysisResult,
    _extract_json,
    _load_image,
    _parse_response,
    _simulate_analysis,
    analyze_image,
    analyze_text,
)
from errorbreak.config import settings


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_png(tmp_path: Path) -> Path:
    """Create a minimal valid PNG file (1x1 pixel)."""
    png_path = tmp_path / "error_screenshot.png"
    # Minimal PNG: 8-byte signature + IHDR + IDAT + IEND chunks
    # A 1x1 white pixel is enough
    raw = (
        b"\x89PNG\r\n\x1a\n"  # signature
        b"\x00\x00\x00\x0dIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"  # IHDR
        b"\x00\x00\x00\x0cIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18\xd8N"  # IDAT
        b"\x00\x00\x00\x00IEND\xaeB`\x82"  # IEND
    )
    png_path.write_bytes(raw)
    return png_path


@pytest.fixture(autouse=True)
def _ensure_no_real_key():
    """Prevent accidental API calls during unit tests."""
    old = os.environ.get("ERRORBREAK_API_KEY")
    if "ERRORBREAK_API_KEY" in os.environ:
        del os.environ["ERRORBREAK_API_KEY"]
    yield
    if old is not None:
        os.environ["ERRORBREAK_API_KEY"] = old


# ---------------------------------------------------------------------------
# _load_image
# ---------------------------------------------------------------------------

class TestLoadImage:
    def test_local_png(self, sample_png):
        result = _load_image(str(sample_png))
        assert result["mime_type"] == "image/png"
        assert len(result["data"]) > 0

    def test_file_not_found(self):
        with pytest.raises(FileNotFoundError, match="not found"):
            _load_image("/nonexistent/image.png")

    def test_unsupported_extension(self, tmp_path):
        f = tmp_path / "data.txt"
        f.write_text("not an image")
        with pytest.raises(ValueError, match="Unsupported image format"):
            _load_image(str(f))

    def test_remote_url_http(self):
        """With a mockable approach — test the URL parsing doesn't crash."""
        request = httpx.Request("GET", "https://example.com/error.png")
        with patch.object(httpx, "get") as mock_get:
            mock_get.return_value = httpx.Response(200, content=b"fake_image_bytes", request=request)
            result = _load_image("https://example.com/error.png")
            assert result["mime_type"] == "image/png"
            assert len(result["data"]) > 0


# ---------------------------------------------------------------------------
# _extract_json
# ---------------------------------------------------------------------------

class TestExtractJson:
    def test_plain_json(self):
        text = '{"error_type": "Test"}'
        assert _extract_json(text) == {"error_type": "Test"}

    def test_json_in_fences(self):
        text = """```json\n{"error_type": "Test", "fix_steps": ["a", "b"]}\n```"""
        assert _extract_json(text) == {"error_type": "Test", "fix_steps": ["a", "b"]}

    def test_json_in_backticks(self):
        text = "```\n{\"error_type\": \"Test\"}\n```"
        assert _extract_json(text) == {"error_type": "Test"}


# ---------------------------------------------------------------------------
# _parse_response
# ---------------------------------------------------------------------------

class TestParseResponse:
    def test_full_result(self):
        raw = {
            "error_type": "ValueError",
            "plain_english": "Bad value",
            "severity": "error",
            "root_cause": "Wrong type",
            "fix_steps": ["Fix it"],
            "code_context": "x = int('abc')",
        }
        r = _parse_response(raw)
        assert r.error_type == "ValueError"
        assert r.severity == "error"
        assert r.fix_steps == ["Fix it"]

    def test_missing_fields_default(self):
        raw = {"error_type": "Error"}
        r = _parse_response(raw)
        assert r.plain_english == ""
        assert r.severity == "error"
        assert r.fix_steps == []


# ---------------------------------------------------------------------------
# _simulate_analysis
# ---------------------------------------------------------------------------

class TestSimulateAnalysis:
    def test_returns_analysis_result(self):
        r = _simulate_analysis("demo.png")
        assert isinstance(r, AnalysisResult)
        assert r.error_type == "FileNotFoundError"
        assert len(r.fix_steps) > 0
        assert r.source_field == "simulated"


# ---------------------------------------------------------------------------
# analyze_text (requires API key — skip unless ERRORBREAK_API_KEY is set)
# ---------------------------------------------------------------------------

class TestAnalyzeTextIntegration:
    @pytest.mark.skipif(
        not os.environ.get("ERRORBREAK_API_KEY"),
        reason="requires ERRORBREAK_API_KEY",
    )
    def test_analyze_simple_error(self):
        result = analyze_text("ModuleNotFoundError: No module named 'openai'")
        assert isinstance(result, AnalysisResult)
        assert result.error_type
        assert len(result.fix_steps) > 0


# ---------------------------------------------------------------------------
# CLI smoke test
# ---------------------------------------------------------------------------

class TestCLI:
    def test_help_output(self):
        from errorbreak.cli import main
        with pytest.raises(SystemExit) as exc:
            main(["--help"])
        assert exc.value.code == 0

    def test_no_args_output(self):
        from errorbreak.cli import main
        exit_code = main([])
        assert exit_code == 0  # prints usage

    def test_version(self):
        from errorbreak.cli import main
        with pytest.raises(SystemExit) as exc:
            main(["--version"])
        assert exc.value.code == 0

    def test_simulate_mode(self, capsys):
        from errorbreak.cli import main
        exit_code = main(["--simulate"])
        assert exit_code == 0
        captured = capsys.readouterr()
        assert "ERRORBREAK" in captured.out
        assert "FileNotFoundError" in captured.out

    def test_simulate_json(self, capsys):
        from errorbreak.cli import main
        exit_code = main(["--simulate", "--json"])
        assert exit_code == 0
        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert data["error_type"] == "FileNotFoundError"
        assert data["source"] == "simulated"