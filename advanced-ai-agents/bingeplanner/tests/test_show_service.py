"""Tests for the TVMaze API service layer."""

import unittest
from unittest.mock import patch

from bingeplanner.show_service import (
    _strip_html,
    get_episodes,
    get_episodes_up_to,
    get_next_episode,
    get_show,
    search_shows,
)


class TestStripHtml(unittest.TestCase):
    def test_strips_basic_tags(self):
        self.assertEqual(_strip_html("<p>Hello</p>"), "Hello")

    def test_strips_nested_tags(self):
        self.assertEqual(
            _strip_html("<div><p>Hello <b>World</b></p></div>"), "Hello World"
        )

    def test_returns_none_for_none(self):
        self.assertIsNone(_strip_html(None))

    def test_handles_empty_string(self):
        self.assertIsNone(_strip_html(""))


class TestSearchShows(unittest.TestCase):
    @patch("bingeplanner.show_service._request")
    def test_returns_list_of_shows(self, mock_request):
        mock_request.return_value = [
            {
                "show": {
                    "id": 1,
                    "name": "Test Show",
                    "status": "Running",
                    "premiered": "2023-01-01",
                    "genres": ["Drama"],
                    "summary": "<p>A test show</p>",
                    "image": {"medium": "http://example.com/img.jpg"},
                },
            },
        ]
        results = search_shows("test")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].name, "Test Show")
        self.assertEqual(results[0].status, "Running")
        self.assertEqual(results[0].summary, "A test show")

    @patch("bingeplanner.show_service._request")
    def test_returns_empty_on_no_results(self, mock_request):
        mock_request.return_value = []
        results = search_shows("xyznonexistent")
        self.assertEqual(results, [])


class TestGetShow(unittest.TestCase):
    @patch("bingeplanner.show_service._request")
    def test_returns_show(self, mock_request):
        mock_request.return_value = {
            "id": 1,
            "name": "Test Show",
            "status": "Ended",
            "premiered": "2020-01-01",
            "genres": ["Comedy"],
            "summary": "<p>Funny show</p>",
        }
        show = get_show(1)
        self.assertIsNotNone(show)
        self.assertEqual(show.name, "Test Show")
        self.assertEqual(show.status, "Ended")

    @patch("bingeplanner.show_service._request")
    def test_returns_none_on_404(self, mock_request):
        mock_request.return_value = None
        show = get_show(999999)
        self.assertIsNone(show)


class TestGetEpisodes(unittest.TestCase):
    @patch("bingeplanner.show_service._request")
    def test_returns_episodes(self, mock_request):
        mock_request.return_value = [
            {
                "id": 101,
                "season": 1,
                "number": 1,
                "name": "Pilot",
                "airdate": "2023-01-01",
                "summary": "<p>The beginning</p>",
                "image": None,
            },
            {
                "id": 102,
                "season": 1,
                "number": 2,
                "name": "Second Episode",
                "airdate": "2023-01-08",
                "summary": "<p>Things happen</p>",
                "image": None,
            },
        ]
        episodes = get_episodes(1)
        self.assertEqual(len(episodes), 2)
        self.assertEqual(episodes[0].title, "Pilot")
        self.assertEqual(episodes[1].season, 1)

    @patch("bingeplanner.show_service._request")
    def test_returns_empty_on_no_data(self, mock_request):
        mock_request.return_value = None
        episodes = get_episodes(999999)
        self.assertEqual(episodes, [])


class TestGetNextEpisode(unittest.TestCase):
    @patch("bingeplanner.show_service._request")
    def test_returns_next_episode(self, mock_request):
        mock_request.return_value = [
            {
                "id": 1,
                "season": 1,
                "number": 1,
                "name": "Ep1",
                "airdate": "2023-01-01",
                "summary": "",
                "image": None,
            },
            {
                "id": 2,
                "season": 1,
                "number": 2,
                "name": "Ep2",
                "airdate": "2023-01-08",
                "summary": "",
                "image": None,
            },
            {
                "id": 3,
                "season": 1,
                "number": 3,
                "name": "Ep3",
                "airdate": "2023-01-15",
                "summary": "",
                "image": None,
            },
        ]
        next_ep = get_next_episode(1, 1, 1)
        self.assertIsNotNone(next_ep)
        self.assertEqual(next_ep.number, 2)

    @patch("bingeplanner.show_service._request")
    def test_returns_none_if_no_next(self, mock_request):
        mock_request.return_value = [
            {
                "id": 1,
                "season": 1,
                "number": 1,
                "name": "Ep1",
                "airdate": "2023-01-01",
                "summary": "",
                "image": None,
            },
        ]
        next_ep = get_next_episode(1, 1, 1)
        self.assertIsNone(next_ep)


class TestGetEpisodesUpTo(unittest.TestCase):
    @patch("bingeplanner.show_service._request")
    def test_returns_episodes_up_to_point(self, mock_request):
        mock_request.return_value = [
            {
                "id": 1,
                "season": 1,
                "number": 1,
                "name": "Ep1",
                "airdate": "2023-01-01",
                "summary": "",
                "image": None,
            },
            {
                "id": 2,
                "season": 1,
                "number": 2,
                "name": "Ep2",
                "airdate": "2023-01-08",
                "summary": "",
                "image": None,
            },
            {
                "id": 3,
                "season": 1,
                "number": 3,
                "name": "Ep3",
                "airdate": "2023-01-15",
                "summary": "",
                "image": None,
            },
        ]
        result = get_episodes_up_to(1, 1, 2)
        self.assertEqual(len(result), 2)
        self.assertEqual(result[-1].number, 2)
