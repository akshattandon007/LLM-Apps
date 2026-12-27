"""Tests for ScannerAgent."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agents.scanner import ScannerAgent
from agents.tracker import TrackerAgent


def test_scan_empty_db():
    """Scanning with an empty spoiler DB returns no findings."""
    tracker = TrackerAgent(config_path="/dev/null")
    scanner = ScannerAgent(tracker)
    findings = scanner.scan("Some text about a show.", {})
    assert findings == []


def test_scan_character_mild():
    """A character name mention without death context is mild."""
    db = {
        "testshow": {
            "characters": ["Walter White", "Jesse Pinkman"],
            "unwatched_episodes": [],
            "unwatched_summaries": [],
            "show_name": "Breaking Bad",
            "found": True,
        },
    }
    tracker = TrackerAgent(config_path="/dev/null")
    scanner = ScannerAgent(tracker)
    findings = scanner.scan("Walter White is such a fascinating character.", db)
    assert len(findings) >= 1
    # Should be a character type with mild severity
    char_findings = [f for f in findings if f["type"] == "character"]
    assert len(char_findings) >= 1
    assert char_findings[0]["severity"] == "mild"


def test_scan_character_major_with_death():
    """A character name near death keywords is major."""
    db = {
        "testshow": {
            "characters": ["Ned Stark"],
            "unwatched_episodes": [],
            "unwatched_summaries": [],
            "show_name": "Game of Thrones",
            "found": True,
        },
    }
    tracker = TrackerAgent(config_path="/dev/null")
    scanner = ScannerAgent(tracker)
    findings = scanner.scan("I can't believe Ned Stark dies in the first season!", db)
    char_findings = [f for f in findings if f["type"] == "character"]
    assert len(char_findings) >= 1
    assert char_findings[0]["severity"] == "major"


def test_scan_episode_title():
    """Episode titles from unwatched content are major spoilers."""
    db = {
        "testshow": {
            "characters": [],
            "unwatched_episodes": ["The Red Wedding", "The Rains of Castamere"],
            "unwatched_summaries": [],
            "show_name": "Game of Thrones",
            "found": True,
        },
    }
    tracker = TrackerAgent(config_path="/dev/null")
    scanner = ScannerAgent(tracker)
    findings = scanner.scan("The Red Wedding was the most shocking episode ever!", db)
    ep_findings = [f for f in findings if f["type"] == "episode_title"]
    assert len(ep_findings) >= 1
    assert ep_findings[0]["severity"] == "major"


def test_scan_plot_summary():
    """Plot summary phrases from unwatched episodes are major."""
    db = {
        "testshow": {
            "characters": [],
            "unwatched_episodes": [],
            "unwatched_summaries": [
                "Walter White poisons a child to manipulate Jesse into killing Gale",
            ],
            "show_name": "Breaking Bad",
            "found": True,
        },
    }
    tracker = TrackerAgent(config_path="/dev/null")
    scanner = ScannerAgent(tracker)
    findings = scanner.scan(
        "The part where Walter White poisons a child to manipulate Jesse is awful.",
        db,
    )
    plot_findings = [f for f in findings if f["type"] == "plot_summary"]
    assert len(plot_findings) >= 1


def test_scan_case_insensitive():
    """Spoiler matching should be case-insensitive."""
    db = {
        "testshow": {
            "characters": ["Darth Vader"],
            "unwatched_episodes": ["The Empire Strikes Back"],
            "unwatched_summaries": [],
            "show_name": "Star Wars",
            "found": True,
        },
    }
    tracker = TrackerAgent(config_path="/dev/null")
    scanner = ScannerAgent(tracker)
    findings = scanner.scan("darth vader is luke's father", db)
    char_findings = [f for f in findings if f["type"] == "character"]
    assert len(char_findings) >= 1


def test_extract_context():
    """Context extraction captures surrounding text."""
    tracker = TrackerAgent(config_path="/dev/null")
    scanner = ScannerAgent(tracker)
    text = (
        "The show was great. I really liked the character development. Overall 10/10."
    )
    context = scanner._extract_context(text, "character development")
    assert "character development" in context


def test_extract_key_phrases():
    """Key phrases are extracted from summaries."""
    tracker = TrackerAgent(config_path="/dev/null")
    scanner = ScannerAgent(tracker)
    summary = "This episode features a dramatic confrontation. The main character faces their past. A shocking revelation changes everything."
    phrases = scanner._extract_key_phrases(summary)
    assert len(phrases) <= 4
    assert all(len(p) > 15 for p in phrases)


def test_deduplicate():
    """Duplicate findings are removed."""
    tracker = TrackerAgent(config_path="/dev/null")
    scanner = ScannerAgent(tracker)
    findings = [
        {
            "show": "Show",
            "type": "character",
            "match": "Character Name",
            "severity": "mild",
            "context": "ctx",
        },
        {
            "show": "Show",
            "type": "character",
            "match": "Character Name",
            "severity": "mild",
            "context": "ctx",
        },
    ]
    deduped = scanner._deduplicate(findings)
    assert len(deduped) == 1


if __name__ == "__main__":
    test_scan_empty_db()
    test_scan_character_mild()
    test_scan_character_major_with_death()
    test_scan_episode_title()
    test_scan_plot_summary()
    test_scan_case_insensitive()
    test_extract_context()
    test_extract_key_phrases()
    test_deduplicate()
    print("✅ All scanner tests passed!")
