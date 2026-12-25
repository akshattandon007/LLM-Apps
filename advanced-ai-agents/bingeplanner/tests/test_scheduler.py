"""Tests for the scheduler."""

import unittest
from bingeplanner.scheduler import find_overlapping_slots, parse_time
from bingeplanner.models import TimeSlot


class TestParseTime(unittest.TestCase):
    def test_parses_hh_mm(self):
        t = parse_time("20:30")
        self.assertEqual(t.hour, 20)
        self.assertEqual(t.minute, 30)

    def test_parses_midnight(self):
        t = parse_time("00:00")
        self.assertEqual(t.hour, 0)
        self.assertEqual(t.minute, 0)


class TestFindOverlappingSlots(unittest.TestCase):
    def test_single_friend_returns_slots(self):
        availability = {
            "Alice": [("Monday", "20:00", "22:00")]
        }
        slots = find_overlapping_slots(availability)
        self.assertEqual(len(slots), 1)
        self.assertEqual(slots[0].day, "Monday")
        self.assertIn("Alice", slots[0].friends_available)

    def test_multiple_friends_same_slot(self):
        availability = {
            "Alice": [("Monday", "20:00", "22:00")],
            "Bob": [("Monday", "20:00", "22:00")],
        }
        slots = find_overlapping_slots(availability)
        # Each friend contributes a slot entry at the same start time
        # The slot should contain both friends
        self.assertTrue(len(slots) >= 1)
        monday_slots = [s for s in slots if s.day == "Monday"]
        self.assertTrue(len(monday_slots) > 0)
        # Both friends should be in the same slot
        combined = monday_slots[0].friends_available
        self.assertIn("Alice", combined)
        self.assertIn("Bob", combined)

    def test_different_days(self):
        availability = {
            "Alice": [("Monday", "20:00", "22:00")],
            "Bob": [("Tuesday", "21:00", "23:00")],
        }
        slots = find_overlapping_slots(availability)
        self.assertEqual(len(slots), 2)

    def test_empty_availability(self):
        slots = find_overlapping_slots({})
        self.assertEqual(slots, [])

    def test_slots_sorted_by_friend_count(self):
        availability = {
            "Alice": [("Monday", "20:00", "22:00")],
            "Bob": [("Monday", "20:00", "22:00")],
            "Charlie": [("Tuesday", "20:00", "22:00")],
        }
        slots = find_overlapping_slots(availability)
        # Monday slot should have 2 friends, Tuesday 1 friend
        # Monday should come first
        self.assertEqual(len(slots[0].friends_available), 2)
