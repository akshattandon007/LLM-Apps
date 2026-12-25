"""Tests for the local JSON tracker."""

import unittest
import tempfile
import os
import json

from bingeplanner.tracker import (
    DEFAULT_DATA_DIR, DATA_FILE, list_groups, find_group,
    create_group, add_friend, remove_friend, update_progress,
    delete_group,
)
from bingeplanner.models import Friend, WatchGroup


class TestTracker(unittest.TestCase):
    def setUp(self):
        # Use a temp directory for test data
        self.temp_dir = tempfile.mkdtemp()
        self.orig_data_dir = DEFAULT_DATA_DIR
        import bingeplanner.tracker as tracker_mod
        tracker_mod.DEFAULT_DATA_DIR = self.temp_dir
        tracker_mod.DATA_FILE = os.path.join(self.temp_dir, "groups.json")

    def tearDown(self):
        import bingeplanner.tracker as tracker_mod
        tracker_mod.DEFAULT_DATA_DIR = self.orig_data_dir
        tracker_mod.DATA_FILE = os.path.join(self.orig_data_dir, "groups.json")
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_create_and_list_group(self):
        g = create_group(1, "Test Show")
        self.assertEqual(g.show_name, "Test Show")
        groups = list_groups()
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0].show_name, "Test Show")

    def test_add_friend(self):
        create_group(1, "Test Show")
        g = add_friend("Test Show", "Alice", 1, 3)
        self.assertIsNotNone(g)
        self.assertEqual(len(g.friends), 1)
        self.assertEqual(g.friends[0].name, "Alice")

    def test_add_friend_creates_group_if_not_exists(self):
        # add_friend returns None if group doesn't exist (needs show_id from search)
        result = add_friend("Nonexistent", "Bob", 1, 1)
        self.assertIsNone(result)

    def test_remove_friend(self):
        create_group(1, "Test Show")
        add_friend("Test Show", "Alice", 1, 3)
        result = remove_friend("Test Show", "Alice")
        self.assertTrue(result)
        g = find_group("Test Show")
        self.assertEqual(len(g.friends), 0)

    def test_remove_nonexistent_friend(self):
        create_group(1, "Test Show")
        result = remove_friend("Test Show", "Nobody")
        self.assertFalse(result)

    def test_update_progress(self):
        create_group(1, "Test Show")
        add_friend("Test Show", "Alice", 1, 3)
        result = update_progress("Test Show", "Alice", 2, 1)
        self.assertTrue(result)
        g = find_group("Test Show")
        self.assertEqual(g.friends[0].current_season, 2)
        self.assertEqual(g.friends[0].current_episode, 1)

    def test_update_progress_nonexistent_friend(self):
        create_group(1, "Test Show")
        result = update_progress("Test Show", "Nobody", 1, 1)
        self.assertFalse(result)

    def test_delete_group(self):
        create_group(1, "Test Show")
        result = delete_group("Test Show")
        self.assertTrue(result)
        groups = list_groups()
        self.assertEqual(len(groups), 0)

    def test_delete_nonexistent_group(self):
        result = delete_group("Nonexistent")
        self.assertFalse(result)

    def test_find_group_case_insensitive(self):
        create_group(1, "Test Show")
        g = find_group("test show")
        self.assertIsNotNone(g)
        self.assertEqual(g.show_name, "Test Show")

    def test_empty_list_when_no_data(self):
        groups = list_groups()
        self.assertEqual(groups, [])
