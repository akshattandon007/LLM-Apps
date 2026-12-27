"""Tests for PetMinder agents."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agents.dietcheck import DietCheckAgent
from agents.emergencyprep import EmergencyChecklist, EmergencyPrepAgent
from agents.medtracker import MedTrackerAgent
from agents.sitterbrief import SitterBriefAgent


class TestDietCheckAgent(unittest.TestCase):
    """Tests for the DietCheck Agent."""

    def setUp(self):
        self.agent = DietCheckAgent()

    def test_chocolate_highly_toxic_dog(self):
        result = self.agent.check_food("chocolate", "dog")
        self.assertEqual(result["status"], "highly_toxic")

    def test_grapes_highly_toxic_dog(self):
        result = self.agent.check_food("grapes", "dog")
        self.assertEqual(result["status"], "highly_toxic")

    def test_xylitol_detected(self):
        result = self.agent.check_food("Xylitol", "dog")
        self.assertEqual(result["status"], "highly_toxic")

    def test_carrots_safe_dog(self):
        result = self.agent.check_food("carrots", "dog")
        self.assertEqual(result["status"], "safe")

    def test_lilies_highly_toxic_cat(self):
        result = self.agent.check_food("lilies", "cat")
        self.assertEqual(result["status"], "highly_toxic")

    def test_chicken_safe_cat(self):
        result = self.agent.check_food("chicken", "cat")
        self.assertEqual(result["status"], "safe")

    def test_unknown_food_returns_unlisted(self):
        result = self.agent.check_food("quinoa", "dog")
        self.assertEqual(result["status"], "unlisted")

    def test_unsupported_species(self):
        result = self.agent.check_food("chocolate", "bird")
        self.assertEqual(result["status"], "unknown")

    def test_onion_highly_toxic_dog(self):
        result = self.agent.check_food("onions", "dog")
        self.assertEqual(result["status"], "highly_toxic")

    def test_cats_detect_onions_highly_toxic(self):
        result = self.agent.check_food("onions", "cat")
        self.assertEqual(result["status"], "highly_toxic")

    def test_supported_species_list(self):
        species = self.agent.get_supported_species()
        self.assertIn("dog", species)
        self.assertIn("cat", species)


class TestMedTrackerAgent(unittest.TestCase):
    """Tests for the MedTracker Agent."""

    def setUp(self):
        self.agent = MedTrackerAgent()

    def test_suggest_known_medication(self):
        result = self.agent.suggest_medication_info("Heartgard")
        self.assertIsNotNone(result)
        self.assertEqual(result["purpose"], "Heartworm prevention")

    def test_suggest_unknown_medication(self):
        result = self.agent.suggest_medication_info("fakemedicine123")
        self.assertIsNone(result)

    def test_build_daily_schedule(self):
        result = self.agent.build_schedule(
            "TestMed", "daily", start_date="2026-12-01", duration_days=5
        )
        self.assertEqual(result["medication"], "TestMed")
        self.assertEqual(len(result["schedule"]), 5)

    def test_build_weekly_schedule(self):
        result = self.agent.build_schedule(
            "TestWeekly", "weekly", start_date="2026-01-01", duration_days=28
        )
        self.assertEqual(result["dose_count"], 4)

    def test_refill_critical(self):
        msg = self.agent.check_refill_needed("Heartgard", 0)
        self.assertIn("OUT OF STOCK", msg)

    def test_refill_soon(self):
        msg = self.agent.check_refill_needed("Heartgard", 2)
        self.assertIn("only 2 doses", msg)

    def test_refill_ok(self):
        msg = self.agent.check_refill_needed("Heartgard", 15)
        self.assertIn("Stock is healthy", msg)

    def test_get_example_medications(self):
        meds = self.agent.get_example_medications()
        self.assertGreater(len(meds), 0)


class TestEmergencyPrepAgent(unittest.TestCase):
    """Tests for the EmergencyPrep Agent."""

    def setUp(self):
        self.agent = EmergencyPrepAgent()

    def test_checklist_generation(self):
        checklist = EmergencyChecklist.generate_checklist()
        self.assertGreater(len(checklist), 0)
        categories = [item[0] for item in checklist]
        self.assertIn("🐾 Pet First Aid Kit", categories)

    def test_invalid_location_returns_error(self):
        result = self.agent.find_nearest_vet("xyznonexistentplace")
        self.assertIn("status", result)
        self.assertIn("error", result.get("status", ""))


class TestSitterBriefAgent(unittest.TestCase):
    """Tests for the Sitter Brief Agent."""

    def setUp(self):
        self.agent = SitterBriefAgent()

    def test_generate_brief_contains_pet_name(self):
        brief = self.agent.generate_brief("Buddy", "dog", "Labrador")
        self.assertIn("BUDDY", brief)
        self.assertIn("Buddy", brief)

    def test_generate_brief_includes_sections(self):
        brief = self.agent.generate_brief("Max", "cat", "Siamese")
        self.assertIn("FEEDING", brief)
        self.assertIn("MEDICATION", brief)
        self.assertIn("EMERGENCY", brief)

    def test_generate_brief_with_all_data(self):
        brief = self.agent.generate_brief(
            "Luna",
            "dog",
            "Golden Retriever",
            diet_info={
                "diet_notes": "2 cups twice daily",
                "safe_treats": "Carrots, blueberries",
            },
            medication_info={
                "medication": "Heartgard",
                "frequency": "monthly",
                "schedule": ["2026-01-01", "2026-02-01"],
                "dose_count": 2,
            },
            emergency_info={
                "status": "ok",
                "location": "Austin, TX",
                "emergency_vets": [
                    {
                        "name": "24Hr Pet ER",
                        "address": "123 Main St",
                        "phone": "555-0100",
                    }
                ],
            },
            additional_notes="Luna is nervous around other dogs.",
        )
        self.assertIn("Luna", brief)
        self.assertIn("Heartgard", brief)
        self.assertIn("24Hr Pet ER", brief)
        self.assertIn("nervous", brief)

    def test_checklist_generation(self):
        checklist = self.agent.generate_checklist()
        self.assertIn("SITTER HANDOFF CHECKLIST", checklist)
        self.assertIn("chocolate", checklist)


if __name__ == "__main__":
    unittest.main()
