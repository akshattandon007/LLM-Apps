"""Tests for SpoilerGuardAgent."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agents.guard import SpoilerGuardAgent


def test_classify_escalates_character_death():
    """Character mentions near death keywords get escalated to major."""
    guard = SpoilerGuardAgent()
    findings = [
        {
            "show": "GoT",
            "type": "character",
            "match": "Ned",
            "severity": "mild",
            "context": "Ned dies in the first season!",
        },
    ]
    classified = guard.classify(findings)
    assert classified[0]["severity"] == "major"


def test_classify_keeps_mild_no_death():
    """Character mentions without death context stay mild."""
    guard = SpoilerGuardAgent()
    findings = [
        {
            "show": "GoT",
            "type": "character",
            "match": "Tyrion",
            "severity": "mild",
            "context": "Tyrion is such a witty character.",
        },
    ]
    classified = guard.classify(findings)
    assert classified[0]["severity"] == "mild"


def test_classify_relaxed_skips_mild():
    """Relaxed mode removes mild findings."""
    guard = SpoilerGuardAgent(strictness="relaxed")
    findings = [
        {
            "show": "Show",
            "type": "character",
            "match": "Char",
            "severity": "mild",
            "context": "Char is cool.",
        },
    ]
    classified = guard.classify(findings)
    assert len(classified) == 0


def test_classify_strict_upgrades():
    """Strict mode upgrades mild to major."""
    guard = SpoilerGuardAgent(strictness="strict")
    findings = [
        {
            "show": "Show",
            "type": "character",
            "match": "Char",
            "severity": "mild",
            "context": "Char is cool.",
        },
    ]
    classified = guard.classify(findings)
    assert classified[0]["severity"] == "major"


def test_redact_major():
    """Major spoilers get redacted from text."""
    guard = SpoilerGuardAgent()
    text = "I can't believe Ned dies in the first episode. The show is great though."
    findings = [
        {
            "show": "Game of Thrones",
            "type": "character",
            "match": "Ned",
            "severity": "major",
            "context": "Ned dies in the first episode.",
        },
    ]
    redacted, report = guard.redact(text, findings)
    assert "Ned dies" not in redacted
    assert "SPOILER REDACTED" in redacted
    assert len(report) == 1
    assert report[0]["severity"] == "major"


def test_redact_mild():
    """Mild spoilers get a warning banner."""
    guard = SpoilerGuardAgent()
    text = "Tyrion is a great character in the show."
    findings = [
        {
            "show": "Game of Thrones",
            "type": "character",
            "match": "Tyrion",
            "severity": "mild",
            "context": "Tyrion is a great character in the show.",
        },
    ]
    redacted, report = guard.redact(text, findings)
    assert "SPOILER WARNING" in redacted
    assert "Tyrion" in redacted  # Not removed, just warned
    assert len(report) == 1


def test_redact_no_findings():
    """No findings = no changes to text."""
    guard = SpoilerGuardAgent()
    text = "This is a perfectly safe article about cooking."
    redacted, report = guard.redact(text, [])
    assert redacted == text
    assert report == []


def test_generate_report_empty():
    """Empty report says no spoilers."""
    guard = SpoilerGuardAgent()
    report_text = guard.generate_report_text([])
    assert "No spoilers detected" in report_text


def test_generate_report_with_findings():
    """Report includes redaction details."""
    guard = SpoilerGuardAgent()
    report_data = [
        {
            "show": "GoT",
            "type": "character",
            "match": "Ned Stark",
            "severity": "major",
            "removed": "Ned Stark dies",
        },
        {
            "show": "BB",
            "type": "character",
            "match": "Walter",
            "severity": "mild",
            "removed": None,
        },
    ]
    report_text = guard.generate_report_text(report_data)
    assert "Major" in report_text
    assert "Mild" in report_text
    assert "GoT" in report_text
    assert "BB" in report_text


def test_severity_counts():
    """Severity counting works."""
    guard = SpoilerGuardAgent()
    findings = [
        {"severity": "major"},
        {"severity": "major"},
        {"severity": "mild"},
    ]
    counts = guard.get_severity_counts(findings)
    assert counts["major"] == 2
    assert counts["mild"] == 1
    assert counts["total"] == 3


if __name__ == "__main__":
    test_classify_escalates_character_death()
    test_classify_keeps_mild_no_death()
    test_classify_relaxed_skips_mild()
    test_classify_strict_upgrades()
    test_redact_major()
    test_redact_mild()
    test_redact_no_findings()
    test_generate_report_empty()
    test_generate_report_with_findings()
    test_severity_counts()
    print("✅ All guard tests passed!")
