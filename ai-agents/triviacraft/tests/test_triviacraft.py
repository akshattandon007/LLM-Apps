"""Tests for TriviaCraft."""

import json
import os
import sys
import unittest
from unittest.mock import MagicMock, patch

# Add parent to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from triviacraft import (
    decode_question,
    enhance_with_fun_facts,
    fetch_trivia_questions,
    list_topics,
    llm_available,
    parse_args,
    resolve_category,
)


class TestResolveCategory(unittest.TestCase):
    def test_exact_match(self):
        self.assertEqual(resolve_category("film"), 11)
        self.assertEqual(resolve_category("history"), 23)

    def test_alias_match(self):
        self.assertEqual(resolve_category("movies"), 11)
        self.assertEqual(resolve_category("science"), 17)

    def test_random(self):
        self.assertIsNone(resolve_category("random"))

    def test_substring(self):
        self.assertEqual(resolve_category("90s movies"), 11)
        self.assertEqual(resolve_category("ancient history"), 23)

    def test_case_insensitive(self):
        self.assertEqual(resolve_category("Film"), 11)
        self.assertEqual(resolve_category("SCIENCE"), 17)

    def test_unknown_topic(self):
        self.assertIsNone(resolve_category("xyzzy_nonexistent_12345"))


class TestDecodeQuestion(unittest.TestCase):
    def test_html_entities(self):
        raw = {
            "question": "What is &amp; called?",
            "correct_answer": "Ampersand &amp;",
            "incorrect_answers": ["And &amp;", "At &amp;", "Asterisk"],
            "category": "Science &amp; Nature",
            "difficulty": "easy",
        }
        decoded = decode_question(raw)
        self.assertEqual(decoded["question"], "What is & called?")
        self.assertEqual(decoded["correct"], "Ampersand &")
        self.assertIn("And &", decoded["incorrect"])

    def test_no_entities(self):
        raw = {
            "question": "What is 2+2?",
            "correct_answer": "4",
            "incorrect_answers": ["3", "5", "6"],
            "category": "Mathematics",
            "difficulty": "easy",
        }
        decoded = decode_question(raw)
        self.assertEqual(decoded["question"], "What is 2+2?")

    def test_structure(self):
        raw = {
            "question": "Q?",
            "correct_answer": "A",
            "incorrect_answers": ["B", "C", "D"],
            "category": "Test",
            "difficulty": "medium",
        }
        decoded = decode_question(raw)
        self.assertEqual(decoded["question"], "Q?")
        self.assertEqual(decoded["correct"], "A")
        self.assertEqual(len(decoded["incorrect"]), 3)
        self.assertEqual(decoded["category"], "Test")
        self.assertEqual(decoded["difficulty"], "medium")


class TestFetchTrivia(unittest.TestCase):
    @patch("triviacraft.urllib.request.urlopen")
    def test_success(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps(
            {
                "response_code": 0,
                "results": [
                    {
                        "question": "Test Q?",
                        "correct_answer": "Correct",
                        "incorrect_answers": ["Wrong1", "Wrong2", "Wrong3"],
                        "category": "Test",
                        "difficulty": "easy",
                    },
                ],
            }
        ).encode()
        mock_urlopen.return_value.__enter__.return_value = mock_response

        results = fetch_trivia_questions(amount=1)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["question"], "Test Q?")

    @patch("triviacraft.urllib.request.urlopen")
    def test_empty_response(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps(
            {
                "response_code": 1,
                "results": [],
            }
        ).encode()
        mock_urlopen.return_value.__enter__.return_value = mock_response

        with self.assertRaises(SystemExit):
            fetch_trivia_questions(amount=1)


class TestLLMEnhancement(unittest.TestCase):
    def test_no_key_returns_unchanged(self):
        with patch.dict(os.environ, {}, clear=True):
            questions = [
                {
                    "question": "Q?",
                    "correct": "A",
                    "incorrect": [],
                    "category": "T",
                    "difficulty": "easy",
                }
            ]
            result = enhance_with_fun_facts(questions, "test")
            self.assertEqual(result, questions)
            self.assertNotIn("fun_fact", result[0])

    @patch("triviacraft.urllib.request.urlopen")
    def test_successful_enhancement(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps(
            {
                "choices": [{"message": {"content": '["A fun fact about A."]'}}],
            }
        ).encode()
        mock_urlopen.return_value.__enter__.return_value = mock_response

        with patch.dict(os.environ, {"OPENROUTER_API_KEY": "sk-test"}):
            questions = [
                {
                    "question": "Q?",
                    "correct": "A",
                    "incorrect": ["B", "C", "D"],
                    "category": "T",
                    "difficulty": "easy",
                }
            ]
            result = enhance_with_fun_facts(questions, "test")
            self.assertEqual(result[0].get("fun_fact"), "A fun fact about A.")

    @patch("triviacraft.urllib.request.urlopen")
    def test_llm_failure_silent_fallback(self, mock_urlopen):
        mock_urlopen.side_effect = OSError("Connection failed")

        with patch.dict(os.environ, {"OPENROUTER_API_KEY": "sk-test"}):
            questions = [
                {
                    "question": "Q?",
                    "correct": "A",
                    "incorrect": ["B", "C", "D"],
                    "category": "T",
                    "difficulty": "easy",
                }
            ]
            result = enhance_with_fun_facts(questions, "test")
            self.assertEqual(result, questions)
            self.assertNotIn("fun_fact", result[0])


class TestParseArgs(unittest.TestCase):
    def test_defaults(self):
        args = parse_args(["--topic", "film"])
        self.assertEqual(args.topic, "film")
        self.assertEqual(args.questions, 10)
        self.assertIsNone(args.difficulty)
        self.assertFalse(args.interactive)

    def test_all_flags(self):
        args = parse_args(["-t", "history", "-n", "5", "-d", "hard", "--no-llm"])
        self.assertEqual(args.topic, "history")
        self.assertEqual(args.questions, 5)
        self.assertEqual(args.difficulty, "hard")
        self.assertTrue(args.no_llm)

    def test_list_topics(self):
        args = parse_args(["--list-topics"])
        self.assertTrue(args.list_topics)

    def test_interactive(self):
        args = parse_args(["--interactive"])
        self.assertTrue(args.interactive)


class TestListTopics(unittest.TestCase):
    def test_output_contains_categories(self):
        with patch("sys.stdout"):  # suppress output
            try:
                list_topics()
            except SystemExit:
                pass
        # Just verify it doesn't crash
        self.assertTrue(True)

    def test_all_categories_present(self):
        """list_topics output should mention at least some categories."""
        import io

        captured = io.StringIO()
        with patch("sys.stdout", captured):
            list_topics()
        output = captured.getvalue()
        self.assertIn("film", output.lower())
        self.assertIn("history", output.lower())
        self.assertIn("science", output.lower())


class TestLLMAvailable(unittest.TestCase):
    def test_no_key(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(llm_available())

    def test_openrouter_key(self):
        with patch.dict(os.environ, {"OPENROUTER_API_KEY": "sk-test"}):
            self.assertTrue(llm_available())

    def test_openai_key(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "sk-test"}):
            self.assertTrue(llm_available())


if __name__ == "__main__":
    unittest.main()
