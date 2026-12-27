"""Tests for the GreenBudds plant health RAG system."""

import json
import os
import tempfile
import unittest

from greenbuds.data import (
    KnowledgeBase,
    Plant,
    PlantIssue,
    chunk_knowledge_base,
    load_knowledge_base,
)
from greenbuds.diagnose import DiagnosisEngine


class TestKnowledgeBase(unittest.TestCase):
    """Tests for the knowledge base loading and chunking."""

    def setUp(self):
        self.sample_kb = KnowledgeBase(
            plants=[
                Plant(
                    id="test-plant",
                    name="Testus plantus",
                    common_name="Test Plant",
                    family="Testaceae",
                    care_level="easy",
                    light_needs="Bright indirect",
                    watering="Keep moist",
                    humidity="Moderate",
                    temperature_range="60-80F",
                    common_issues=[
                        PlantIssue(
                            symptom="Yellow leaves",
                            causes=["Overwatering", "Low light"],
                            diagnosis_questions=["Is soil wet?"],
                            treatment="Reduce watering",
                            prevention="Water less often",
                        ),
                    ],
                    pests=["Mealybugs"],
                    toxicity="Non-toxic",
                ),
            ],
            general_tips={"watering": "Water less!"},
            version="1.0.0",
            sources=["Test source"],
        )

    def test_chunk_count(self):
        """Verify chunking produces expected number of chunks."""
        chunks = chunk_knowledge_base(self.sample_kb)
        # 1 plant overview + 1 issue + 1 general tip = 3
        self.assertEqual(len(chunks), 3)

    def test_chunk_content(self):
        """Verify chunk text contains plant info."""
        chunks = chunk_knowledge_base(self.sample_kb)
        issue_chunks = [c for c in chunks if c["metadata"]["type"] == "issue"]
        self.assertEqual(len(issue_chunks), 1)
        self.assertIn("Yellow leaves", issue_chunks[0]["text"])

    def test_load_knowledge_base(self):
        """Test loading from a JSON file."""
        with tempfile.NamedTemporaryFile(
            encoding="utf-8", mode="w", suffix=".json", delete=False
        ) as f:
            json.dump(
                {
                    "metadata": {"version": "1.0", "sources": []},
                    "plants": [
                        {
                            "id": "test",
                            "name": "Test plant",
                            "common_name": "Testy",
                            "family": "T",
                            "care_level": "easy",
                            "light_needs": "Bright",
                            "watering": "Little",
                            "humidity": "Low",
                            "temperature_range": "60-80",
                            "common_issues": [],
                            "pests": [],
                            "toxicity": "Safe",
                        }
                    ],
                    "general_tips": {},
                },
                f,
            )
            path = f.name

        try:
            kb = load_knowledge_base(path)
            self.assertEqual(len(kb.plants), 1)
            self.assertEqual(kb.plants[0].name, "Test plant")
        finally:
            os.unlink(path)


class TestDiagnosisEngine(unittest.TestCase):
    """Tests for the diagnosis engine (without actual ML models)."""

    def setUp(self):
        self.kb = KnowledgeBase(
            plants=[
                Plant(
                    id="snake-plant",
                    name="Dracaena trifasciata",
                    common_name="Snake Plant",
                    family="Asparagaceae",
                    care_level="very easy",
                    light_needs="Low to bright indirect",
                    watering="Water sparingly",
                    humidity="Low",
                    temperature_range="60-85F",
                    common_issues=[
                        PlantIssue(
                            symptom="Mushy, yellowing leaves",
                            causes=["Overwatering", "Root rot"],
                            diagnosis_questions=["Is soil wet?"],
                            treatment="Stop watering, repot in dry soil",
                            prevention="Water every 2-3 weeks",
                        ),
                    ],
                    pests=["Mealybugs"],
                    toxicity="Toxic to pets",
                ),
            ],
            general_tips={"watering": "Most plants die from overwatering"},
        )

    def test_generate_response_with_issue(self):
        """Test response generation when issue chunks are present."""
        engine = DiagnosisEngine()
        engine.kb = self.kb
        engine._ready = True

        chunks = [
            {
                "text": "Plant: Dracaena trifasciata (Snake Plant)\nSymptom: Mushy, yellowing leaves\nPossible Causes: Overwatering; Root rot\nDiagnosis Questions: Is soil wet?\nTreatment: Stop watering, repot in dry soil\nPrevention: Water every 2-3 weeks",
                "metadata": {
                    "type": "issue",
                    "plant_id": "snake-plant",
                    "plant_name": "Dracaena trifasciata",
                    "common_name": "Snake Plant",
                    "symptom": "Mushy, yellowing leaves",
                    "causes": ["Overwatering", "Root rot"],
                },
            }
        ]

        diagnosis, treatment, _prevention = engine._generate_response(
            "my snake plant has mushy leaves",
            chunks,
        )
        self.assertIn("Mushy, yellowing leaves", diagnosis)
        self.assertIn("Overwatering", diagnosis)
        self.assertIn("Stop watering", treatment)

    def test_list_plants(self):
        """Test listing plants from KB."""
        engine = DiagnosisEngine()
        engine.kb = self.kb
        plants = engine.list_plants()
        self.assertEqual(len(plants), 1)
        self.assertEqual(plants[0]["name"], "Dracaena trifasciata")


class TestCLIParser(unittest.TestCase):
    """Tests for the CLI argument parser."""

    def test_parser_basic(self):
        """Verify parser accepts a query argument."""
        from greenbuds.cli import build_parser

        parser = build_parser()
        args = parser.parse_args(["my plant has yellow leaves"])
        self.assertEqual(args.query, "my plant has yellow leaves")

    def test_parser_list_plants(self):
        """Verify --list-plants flag."""
        from greenbuds.cli import build_parser

        parser = build_parser()
        args = parser.parse_args(["--list-plants"])
        self.assertTrue(args.list_plants)

    def test_parser_interactive(self):
        """Verify --interactive flag."""
        from greenbuds.cli import build_parser

        parser = build_parser()
        args = parser.parse_args(["--interactive"])
        self.assertTrue(args.interactive)

    def test_parser_version(self):
        """Verify --version flag."""
        from greenbuds.cli import build_parser

        parser = build_parser()
        with self.assertRaises(SystemExit):
            parser.parse_args(["--version"])


if __name__ == "__main__":
    unittest.main()
