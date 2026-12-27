"""Tests for ToastMaster — AI Speech Critique & Rewrite Tool"""

import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from speech_critic import (
    _extract_json,
    _fallback_critique,
)


class TestExtractJson:
    """Tests for JSON extraction from LLM responses."""

    def test_direct_json(self):
        text = '{"overall_score": 8, "strengths": ["Good", "Clear"]}'
        result = _extract_json(text)
        assert result["overall_score"] == 8
        assert len(result["strengths"]) == 2

    def test_json_in_code_block(self):
        text = 'Here is your critique:\n\n```json\n{"overall_score": 7, "strengths": ["Solid"]}\n```\n\nHope this helps!'
        result = _extract_json(text)
        assert result["overall_score"] == 7
        assert result["strengths"] == ["Solid"]

    def test_json_in_code_block_no_lang(self):
        text = '```\n{"overall_score": 6}\n```'
        result = _extract_json(text)
        assert result["overall_score"] == 6

    def test_json_embedded_in_text(self):
        text = 'Some text before {\n  "overall_score": 9\n} and after.'
        result = _extract_json(text)
        assert result["overall_score"] == 9


class TestFallbackCritique:
    """Tests for offline fallback mode."""

    def test_basic_speech(self):
        speech = "I want to thank everyone for coming today. It means the world to me."
        result = _fallback_critique(speech, "Wedding toast")
        assert result["overall_score"] == 5
        assert result["length"]["words"] == 14
        assert result["length"]["estimated_minutes"] > 0

    def test_empty_speech(self):
        speech = ""
        result = _fallback_critique(speech)
        assert result["length"]["words"] == 0
        assert result["length"]["estimated_minutes"] == 0.0

    def test_long_speech_timing(self):
        # ~700 words should be about 5 minutes at 140 wpm
        speech = "word " * 700
        result = _fallback_critique(speech)
        assert result["length"]["words"] == 700
        assert 4.5 <= result["length"]["estimated_minutes"] <= 5.5

    def test_cliche_detection(self):
        speech = "They say love is a journey. My better half and I knew from the moment we met."
        result = _fallback_critique(speech)
        cliche_issues = [f["issue"] for f in result["flagged_lines"]]
        assert any("cliché" in issue.lower() for issue in cliche_issues)

    def test_no_cliches(self):
        speech = "Uncle Bob once told me that marriage is like assembling IKEA furniture without the instructions."
        result = _fallback_critique(speech)
        # Should have the default "no flags" entry, not a cliché flag
        cliche_flags = [
            f for f in result["flagged_lines"] if "cliché" in f["issue"].lower()
        ]
        assert len(cliche_flags) == 0


class TestAppModule:
    """Tests for the Flask app module."""

    def test_app_imports(self):
        """Verify app module can be imported without errors."""
        import importlib

        spec = importlib.util.find_spec("app")
        assert spec is not None, "app.py should be importable"

    def test_template_exists(self):
        """Verify the HTML template file exists."""
        assert os.path.exists("templates/index.html"), "Template should exist"

    def test_requirements(self):
        """Verify requirements.txt has expected packages."""
        with open("requirements.txt", encoding="utf-8") as f:
            content = f.read()
        assert "flask" in content.lower()
        assert "requests" in content.lower()
        assert "gunicorn" in content.lower()


class TestFlaskRoutes:
    """Tests for Flask route behavior."""

    def setup_method(self):
        """Import and configure Flask app for testing."""
        from app import app

        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_index_returns_html(self):
        resp = self.client.get("/")
        assert resp.status_code == 200
        assert b"ToastMaster" in resp.data

    def test_critique_empty_speech(self):
        resp = self.client.post("/critique", json={"speech": ""})
        assert resp.status_code == 400
        data = resp.get_json()
        assert "error" in data

    def test_critique_short_speech(self):
        resp = self.client.post("/critique", json={"speech": "Hi"})
        assert resp.status_code == 400
        data = resp.get_json()
        assert "error" in data

    def test_critique_returns_fallback(self):
        """Without API configured, should return fallback critique."""
        resp = self.client.post(
            "/critique",
            json={
                "speech": "Thank you all for coming to celebrate with us today. This is a wonderful occasion.",
                "occasion": "Wedding toast",
            },
        )
        assert resp.status_code == 200
        data = resp.get_json()
        assert "overall_score" in data
        assert "overall_verdict" in data
        assert (
            "fallback" in data.get("overall_verdict", "").lower()
            or "offline" in data.get("overall_verdict", "").lower()
            or data["overall_score"] == 5
        )  # fallback score

    def test_critique_invalid_json(self):
        resp = self.client.post(
            "/critique", data="not-json", content_type="application/json"
        )
        assert resp.status_code in (
            400,
            200,
        )  # Flask may handle parse errors differently


if __name__ == "__main__":
    # Run tests with simple assertion-based test runner
    test_classes = [
        TestExtractJson,
        TestFallbackCritique,
        TestAppModule,
        TestFlaskRoutes,
    ]

    passed = 0
    failed = 0

    for cls in test_classes:
        instance = cls()
        methods = [m for m in dir(cls) if m.startswith("test_")]

        # Setup if exists
        setup = getattr(instance, "setup_method", None)
        if setup:
            setup()

        for method_name in methods:
            method = getattr(instance, method_name)
            try:
                method()
                print(f"  ✅ {cls.__name__}.{method_name}")
                passed += 1
            except Exception as e:  # ruff: ignore[catch-exception-or-base-exception]  # noqa: BLE001
                print(f"  ❌ {cls.__name__}.{method_name}: {e}")
                failed += 1

    print(f"\n{'=' * 50}")
    print(f"Results: {passed} passed, {failed} failed")
    if failed > 0:
        sys.exit(1)
