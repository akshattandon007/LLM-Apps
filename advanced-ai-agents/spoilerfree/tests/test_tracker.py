"""Tests for TrackerAgent."""

import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agents.tracker import TrackerAgent


def test_add_show():
    """Test adding a new show."""
    with tempfile.NamedTemporaryFile(
        encoding="utf-8", mode="w", suffix=".json", delete=False
    ) as f:
        f.write('{"shows": {}}')
        tmp_path = f.name

    try:
        tracker = TrackerAgent(config_path=tmp_path)
        result = tracker.add_show("Stranger Things", total_seasons=4)
        assert result["name"] == "Stranger Things"
        assert result["total_seasons"] == 4
        assert result["watched_episodes"] == {}
        assert result["last_watched"] is None

        # Verify persisted
        with open(tmp_path, encoding="utf-8") as f:
            data = json.load(f)
        assert "stranger things" in data["shows"]
        assert data["shows"]["stranger things"]["name"] == "Stranger Things"
    finally:
        os.unlink(tmp_path)


def test_add_show_duplicate():
    """Test adding the same show twice returns existing entry."""
    with tempfile.NamedTemporaryFile(
        encoding="utf-8", mode="w", suffix=".json", delete=False
    ) as f:
        f.write('{"shows": {}}')
        tmp_path = f.name

    try:
        tracker = TrackerAgent(config_path=tmp_path)
        tracker.add_show("Stranger Things", total_seasons=4)
        result2 = tracker.add_show("Stranger Things", total_seasons=5)
        assert result2["total_seasons"] == 4  # Original, not overwritten
        assert len(tracker.get_all_shows()) == 1
    finally:
        os.unlink(tmp_path)


def test_mark_watched():
    """Test marking episodes as watched."""
    with tempfile.NamedTemporaryFile(
        encoding="utf-8", mode="w", suffix=".json", delete=False
    ) as f:
        f.write('{"shows": {}}')
        tmp_path = f.name

    try:
        tracker = TrackerAgent(config_path=tmp_path)
        tracker.add_show("Breaking Bad", total_seasons=5)

        result = tracker.mark_watched("Breaking Bad", 1, 1)
        assert result is True
        assert tracker.is_episode_watched("Breaking Bad", 1, 1) is True
        assert tracker.is_episode_watched("Breaking Bad", 1, 2) is False

        # Mark same episode again (no error)
        result = tracker.mark_watched("Breaking Bad", 1, 1)
        assert result is True
    finally:
        os.unlink(tmp_path)


def test_mark_watched_nonexistent():
    """Test marking on nonexistent show returns False."""
    with tempfile.NamedTemporaryFile(
        encoding="utf-8", mode="w", suffix=".json", delete=False
    ) as f:
        f.write('{"shows": {}}')
        tmp_path = f.name

    try:
        tracker = TrackerAgent(config_path=tmp_path)
        result = tracker.mark_watched("Nonexistent Show", 1, 1)
        assert result is False
    finally:
        os.unlink(tmp_path)


def test_get_watched_info():
    """Test getting watch info."""
    with tempfile.NamedTemporaryFile(
        encoding="utf-8", mode="w", suffix=".json", delete=False
    ) as f:
        f.write('{"shows": {}}')
        tmp_path = f.name

    try:
        tracker = TrackerAgent(config_path=tmp_path)
        tracker.add_show("The Office", total_seasons=9)
        tracker.mark_watched("The Office", 1, 1)
        tracker.mark_watched("The Office", 1, 2)

        info = tracker.get_watched_info("The Office")
        assert info is not None
        assert info["name"] == "The Office"
        assert 1 in info["watched_episodes"]["1"]

        info = tracker.get_watched_info("Fake Show")
        assert info is None
    finally:
        os.unlink(tmp_path)


def test_remove_show():
    """Test removing a show."""
    with tempfile.NamedTemporaryFile(
        encoding="utf-8", mode="w", suffix=".json", delete=False
    ) as f:
        f.write('{"shows": {}}')
        tmp_path = f.name

    try:
        tracker = TrackerAgent(config_path=tmp_path)
        tracker.add_show("Test Show")
        assert len(tracker.get_all_shows()) == 1

        result = tracker.remove_show("Test Show")
        assert result is True
        assert len(tracker.get_all_shows()) == 0

        result = tracker.remove_show("Test Show")
        assert result is False
    finally:
        os.unlink(tmp_path)


def test_get_unwatched_seasons():
    """Test getting unwatched seasons."""
    with tempfile.NamedTemporaryFile(
        encoding="utf-8", mode="w", suffix=".json", delete=False
    ) as f:
        f.write('{"shows": {}}')
        tmp_path = f.name

    try:
        tracker = TrackerAgent(config_path=tmp_path)
        tracker.add_show("Futurama", total_seasons=7)
        tracker.mark_watched("Futurama", 1, 1)

        unwatched = tracker.get_unwatched_seasons("Futurama")
        # Season 1 has at least one watched, so it has partial watch
        # Season 2-7 have no watched entries
        assert 2 in unwatched
        assert 7 in unwatched
    finally:
        os.unlink(tmp_path)


def test_show_summary_empty():
    """Test empty summary."""
    with tempfile.NamedTemporaryFile(
        encoding="utf-8", mode="w", suffix=".json", delete=False
    ) as f:
        f.write('{"shows": {}}')
        tmp_path = f.name

    try:
        tracker = TrackerAgent(config_path=tmp_path)
        summary = tracker.show_summary()
        assert "No shows tracked" in summary
    finally:
        os.unlink(tmp_path)


def test_load_invalid_json():
    """Test loading invalid JSON falls back gracefully."""
    with tempfile.NamedTemporaryFile(
        encoding="utf-8", mode="w", suffix=".json", delete=False
    ) as f:
        f.write("not valid json")
        tmp_path = f.name

    try:
        tracker = TrackerAgent(config_path=tmp_path)
        assert tracker.get_all_shows() == {}
    finally:
        os.unlink(tmp_path)


def test_case_insensitive():
    """Test show lookups are case-insensitive."""
    with tempfile.NamedTemporaryFile(
        encoding="utf-8", mode="w", suffix=".json", delete=False
    ) as f:
        f.write('{"shows": {}}')
        tmp_path = f.name

    try:
        tracker = TrackerAgent(config_path=tmp_path)
        tracker.add_show("Game of Thrones")
        assert tracker.get_watched_info("game of thrones") is not None
        assert tracker.get_watched_info("GAME OF THRONES") is not None
        assert tracker.is_episode_watched("Game Of Thrones", 1, 1) is False
    finally:
        os.unlink(tmp_path)


if __name__ == "__main__":
    test_add_show()
    test_add_show_duplicate()
    test_mark_watched()
    test_mark_watched_nonexistent()
    test_get_watched_info()
    test_remove_show()
    test_get_unwatched_seasons()
    test_show_summary_empty()
    test_load_invalid_json()
    test_case_insensitive()
    print("✅ All tracker tests passed!")
