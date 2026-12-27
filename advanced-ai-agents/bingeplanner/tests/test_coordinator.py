"""Tests for the BingeCoordinator."""

import os
import tempfile
import unittest
from unittest.mock import patch

from bingeplanner.coordinator import BingeCoordinator
from bingeplanner.models import Episode


class TestBingeCoordinator(unittest.TestCase):
    def setUp(self):
        self.coord = BingeCoordinator()
        # Use temp dir for tracker data
        self.temp_dir = tempfile.mkdtemp()
        import bingeplanner.tracker as tracker_mod

        tracker_mod.DEFAULT_DATA_DIR = self.temp_dir
        tracker_mod.DATA_FILE = os.path.join(self.temp_dir, "groups.json")

    def tearDown(self):
        import shutil

        shutil.rmtree(self.temp_dir, ignore_errors=True)

    @patch("bingeplanner.show_service.search_shows")
    def test_search_show(self, mock_search):
        mock_search.return_value = []
        result = self.coord.search_show("Nonexistent")
        self.assertEqual(result, [])

    def test_group_lifecycle(self):
        # Create group
        g = self.coord.create_group(1, "Test Show")
        self.assertEqual(g.show_name, "Test Show")

        # List groups
        groups = self.coord.list_groups()
        self.assertEqual(len(groups), 1)

        # Add friends
        g = self.coord.add_friend_to_group("Test Show", "Alice", 1, 3)
        self.assertIsNotNone(g)
        g = self.coord.add_friend_to_group("Test Show", "Bob", 1, 1)
        self.assertIsNotNone(g)

        # Get group
        g = self.coord.get_group("Test Show")
        self.assertEqual(len(g.friends), 2)

        # Update progress
        self.assertTrue(self.coord.update_progress("Test Show", "Alice", 2, 1))
        g = self.coord.get_group("Test Show")
        self.assertEqual(g.friends[0].current_season, 2)

        # Remove friend
        self.assertTrue(self.coord.remove_friend_from_group("Test Show", "Bob"))
        g = self.coord.get_group("Test Show")
        self.assertEqual(len(g.friends), 1)

        # Delete group
        self.assertTrue(self.coord.delete_group("Test Show"))
        self.assertEqual(len(self.coord.list_groups()), 0)

    @patch("bingeplanner.show_service.get_next_episode")
    @patch("bingeplanner.show_service.get_episodes_up_to")
    def test_generate_plan(self, mock_get_up_to, mock_get_next):
        # Set up mock data
        mock_ep = Episode(
            id=102,
            season=1,
            number=2,
            title="Ep2",
            air_date="2023-01-08",
            summary="The second episode",
            image_url=None,
        )
        mock_get_next.return_value = mock_ep

        self.coord.create_group(1, "Test Show")
        self.coord.add_friend_to_group("Test Show", "Alice", 1, 1)
        self.coord.add_friend_to_group("Test Show", "Bob", 1, 3)

        plan = self.coord.generate_plan("Test Show")
        self.assertIsNotNone(plan)
        self.assertEqual(plan.episode.id, 102)
        self.assertIn("Alice", plan.participants)
        self.assertIn("Bob", plan.participants)

    def test_generate_plan_no_group(self):
        plan = self.coord.generate_plan("Nonexistent")
        self.assertIsNone(plan)

    def test_generate_plan_no_friends(self):
        self.coord.create_group(1, "Test Show")
        plan = self.coord.generate_plan("Test Show")
        self.assertIsNotNone(plan)
        self.assertEqual(plan.participants, [])
        self.assertIsNone(plan.episode)

    @patch("bingeplanner.show_service.get_episodes_up_to")
    def test_get_recap_for_friend(self, mock_get_up_to):
        mock_get_up_to.return_value = [
            Episode(
                id=101,
                season=1,
                number=1,
                title="Pilot",
                air_date="2023-01-01",
                summary="The beginning",
                image_url=None,
            ),
        ]
        self.coord.create_group(1, "Test Show")
        self.coord.add_friend_to_group("Test Show", "Alice", 1, 1)

        recap = self.coord.get_recap_for_friend("Test Show", "Alice")
        self.assertIsNotNone(recap)
        self.assertIn("Pilot", recap)

    def test_get_recap_for_friend_no_group(self):
        recap = self.coord.get_recap_for_friend("Nonexistent", "Alice")
        self.assertIsNone(recap)

    def test_get_recap_for_friend_not_started(self):
        self.coord.create_group(1, "Test Show")
        self.coord.add_friend_to_group("Test Show", "Alice", 1, 0)
        recap = self.coord.get_recap_for_friend("Test Show", "Alice")
        self.assertIn("hasn't started", recap)

    def test_check_spoiler_risk_all_caught_up(self):
        self.coord.create_group(1, "Test Show")
        self.coord.add_friend_to_group("Test Show", "Alice", 1, 5)
        self.coord.add_friend_to_group("Test Show", "Bob", 1, 5)
        risk = self.coord.check_spoiler_risk("Test Show")
        self.assertIn("Everyone is caught up", risk)

    def test_check_spoiler_risk_gap(self):
        self.coord.create_group(1, "Test Show")
        self.coord.add_friend_to_group("Test Show", "Alice", 2, 1)
        self.coord.add_friend_to_group("Test Show", "Bob", 1, 1)
        risk = self.coord.check_spoiler_risk("Test Show")
        self.assertIn("HIGH SPOILER RISK", risk)

    def test_check_spoiler_risk_no_group(self):
        risk = self.coord.check_spoiler_risk("Nonexistent")
        self.assertIn("not found", risk)
