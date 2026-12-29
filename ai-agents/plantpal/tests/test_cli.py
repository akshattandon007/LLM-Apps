"""Tests for the CLI module."""

import unittest
from unittest.mock import patch, MagicMock
from plantpal.cli import build_parser


class TestCliParser(unittest.TestCase):
    """Test the CLI argument parser."""

    def setUp(self):
        self.parser = build_parser()

    def test_minimal_args(self):
        """Test with only required args."""
        args = self.parser.parse_args([
            "--plant", "Monstera",
            "--symptoms", "yellow leaves",
        ])
        self.assertEqual(args.plant, "Monstera")
        self.assertEqual(args.symptoms, "yellow leaves")
        self.assertEqual(args.light, "unknown")
        self.assertIsNone(args.location)
        self.assertEqual(args.soil, "unknown")
        self.assertEqual(args.watering, "unknown")

    def test_all_args(self):
        """Test with all args specified."""
        args = self.parser.parse_args([
            "--plant", "Snake Plant",
            "--symptoms", "drooping, brown tips",
            "--light", "low light",
            "--location", "London",
            "--soil", "cactus mix",
            "--watering", "every 2 weeks",
            "--model", "openai/gpt-4o",
            "--verbose",
        ])
        self.assertEqual(args.plant, "Snake Plant")
        self.assertEqual(args.symptoms, "drooping, brown tips")
        self.assertEqual(args.light, "low light")
        self.assertEqual(args.location, "London")
        self.assertEqual(args.soil, "cactus mix")
        self.assertEqual(args.watering, "every 2 weeks")
        self.assertEqual(args.model, "openai/gpt-4o")
        self.assertTrue(args.verbose)

    def test_short_flags(self):
        """Test short flag aliases."""
        args = self.parser.parse_args([
            "-p", "Fiddle Leaf Fig",
            "-s", "brown spots",
            "-l", "east window",
            "-c", "10001",
            "-v",
        ])
        self.assertEqual(args.plant, "Fiddle Leaf Fig")
        self.assertEqual(args.symptoms, "brown spots")
        self.assertEqual(args.light, "east window")
        self.assertEqual(args.location, "10001")
        self.assertTrue(args.verbose)

    def test_missing_required(self):
        """Test that missing required args fails."""
        with self.assertRaises(SystemExit):
            self.parser.parse_args([])
