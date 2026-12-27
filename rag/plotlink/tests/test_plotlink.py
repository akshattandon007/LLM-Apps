"""Tests for PlotLink — Scene-Memory TV Episode Finder."""

import os
import sys
import tempfile
import unittest
from unittest.mock import patch

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from plotlink.fetcher import _strip_html, get_episodes, search_shows
from plotlink.indexer import MovieMemory
from plotlink.models import Episode, Show


class TestModels(unittest.TestCase):
    """Test data models."""

    def test_episode_label(self):
        ep = Episode(
            id=1,
            show_name="The Office",
            show_id=123,
            season=2,
            number=3,
            name="Office Olympics",
            summary="The staff holds their own Olympic games.",
        )
        self.assertEqual(ep.label, "The Office S02E03 — Office Olympics")

    def test_episode_to_dict_roundtrip(self):
        ep = Episode(
            id=42,
            show_name="Test",
            show_id=99,
            season=1,
            number=1,
            name="Pilot",
            summary="It begins.",
            air_date="2020-01-01",
            runtime=30,
        )
        d = ep.to_dict()
        restored = Episode.from_dict(d)
        self.assertEqual(restored.id, ep.id)
        self.assertEqual(restored.show_name, ep.show_name)
        self.assertEqual(restored.label, ep.label)

    def test_show_defaults(self):
        show = Show(id=1, name="Test")
        self.assertEqual(show.genres, [])
        self.assertIsNone(show.summary)


class TestFetcher(unittest.TestCase):
    """Test TVmaze API client."""

    def test_strip_html(self):
        self.assertEqual(_strip_html("<p>Hello <b>world</b></p>"), "Hello world")
        self.assertEqual(_strip_html("Plain text"), "Plain text")
        self.assertEqual(_strip_html(""), "")

    @patch("plotlink.fetcher._fetch")
    def test_search_shows(self, mock_fetch):
        mock_fetch.return_value = [
            {
                "show": {
                    "id": 1,
                    "name": "Test Show",
                    "summary": "<p>A test</p>",
                    "premiered": "2020-01-01",
                    "status": "Running",
                    "genres": ["Comedy"],
                }
            },
        ]
        results = search_shows("test")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].name, "Test Show")
        self.assertEqual(results[0].genres, ["Comedy"])

    @patch("plotlink.fetcher._fetch")
    def test_get_episodes(self, mock_fetch):
        mock_fetch.return_value = [
            {
                "id": 1,
                "season": 1,
                "number": 1,
                "name": "Pilot",
                "summary": "<p>It begins</p>",
                "airdate": "2020-01-01",
                "runtime": 30,
            },
            {
                "id": 2,
                "season": 1,
                "number": 2,
                "name": "Second",
                "summary": "<p>It continues</p>",
                "airdate": "2020-01-08",
            },
        ]
        episodes = get_episodes(1, "Test Show")
        self.assertEqual(len(episodes), 2)
        self.assertEqual(episodes[0].show_name, "Test Show")
        self.assertEqual(episodes[0].label, "Test Show S01E01 — Pilot")

    @patch("plotlink.fetcher._fetch")
    def test_get_episodes_skips_specials(self, mock_fetch):
        """Episodes without season/number (specials) should be skipped."""
        mock_fetch.return_value = [
            {
                "id": 1,
                "season": None,
                "number": None,
                "name": "Special",
                "summary": "<p>A special</p>",
            },
        ]
        episodes = get_episodes(1, "Test")
        self.assertEqual(len(episodes), 0)


class TestIndexer(unittest.TestCase):
    """Test vector store indexer with in-memory ChromaDB."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.memory = MovieMemory(db_dir=self.tmpdir)

    def tearDown(self):
        import shutil

        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_index_and_search(self):
        episodes = [
            Episode(
                id=1,
                show_name="Test",
                show_id=100,
                season=1,
                number=1,
                name="Pilot",
                summary="A detective investigates a murder in a small town.",
            ),
            Episode(
                id=2,
                show_name="Test",
                show_id=100,
                season=1,
                number=2,
                name="The Wedding",
                summary="The main character attends a wedding where the cake gets dropped.",
            ),
            Episode(
                id=3,
                show_name="Test",
                show_id=100,
                season=1,
                number=3,
                name="Freezer",
                summary="A character gets locked in a walk-in freezer and hallucinates.",
            ),
        ]
        count = self.memory.index_episodes(episodes)
        self.assertEqual(count, 3)

        # Search for wedding scene
        results = self.memory.search("a wedding where the cake gets dropped")
        self.assertGreater(len(results), 0)
        top = results[0]
        self.assertEqual(top["metadata"]["episode_name"], "The Wedding")
        # Distance should be low for a close match
        self.assertLess(top["distance"], 1.5)

    def test_remove_show(self):
        episodes = [
            Episode(
                id=1,
                show_name="ShowA",
                show_id=1,
                season=1,
                number=1,
                name="Ep1",
                summary="A.",
            ),
            Episode(
                id=2,
                show_name="ShowB",
                show_id=2,
                season=1,
                number=1,
                name="Ep1",
                summary="B.",
            ),
        ]
        self.memory.index_episodes(episodes[:1])
        self.memory.index_episodes(episodes[1:])
        self.assertEqual(len(self.memory.list_shows()), 2)

        removed = self.memory.remove_show(1)
        self.assertEqual(removed, 1)
        self.assertEqual(len(self.memory.list_shows()), 1)
        self.assertEqual(self.memory.list_shows()[0]["show_name"], "ShowB")

    def test_show_info(self):
        self.assertEqual(self.memory.show_info()["total_episodes"], 0)
        episodes = [
            Episode(
                id=1,
                show_name="T",
                show_id=5,
                season=1,
                number=1,
                name="E1",
                summary="X.",
            ),
        ]
        self.memory.index_episodes(episodes)
        info = self.memory.show_info()
        self.assertEqual(info["total_episodes"], 1)
        self.assertEqual(info["total_shows"], 1)


if __name__ == "__main__":
    unittest.main()
