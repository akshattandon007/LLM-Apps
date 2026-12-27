"""Tests for PortMatch."""

import os
import sys
import unittest

# Add project root to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from portmatch.database import (
    DEVICE_PRESETS,
    list_countries,
    lookup_country,
    search_countries,
)
from portmatch.matcher import (
    CountryInfo,
    Device,
    get_plug_description,
    match_device,
    resolve_device,
)


class TestDatabase(unittest.TestCase):
    """Tests for the country database."""

    def test_lookup_exact_key(self):
        """Lookup by exact slug key."""
        result = lookup_country("thailand")
        self.assertIsNotNone(result)
        self.assertEqual(result["name"], "Thailand")
        self.assertIn("A", result["plug_types"])
        self.assertEqual(result["voltage"], 230)

    def test_lookup_case_insensitive(self):
        """Lookup is case-insensitive."""
        result = lookup_country("United Kingdom")
        self.assertIsNotNone(result)
        self.assertEqual(result["name"], "United Kingdom")
        self.assertEqual(result["voltage"], 230)

    def test_lookup_partial_match(self):
        """Partial name match works."""
        result = lookup_country("america")
        self.assertIsNotNone(result)
        # Should match "United States" or "American Samoa" — whichever comes first
        self.assertIn(result["name"], ["United States", "American Samoa"])

    def test_lookup_nonexistent(self):
        """Non-existent country returns None."""
        result = lookup_country("atlantis")
        self.assertIsNone(result)

    def test_search_countries(self):
        """Search returns multiple partial matches."""
        results = search_countries("kingdom")
        self.assertGreaterEqual(len(results), 1)
        names = [r["name"] for r in results]
        self.assertIn("United Kingdom", names)

    def test_list_countries(self):
        """List returns all countries sorted."""
        countries = list_countries()
        self.assertGreater(len(countries), 100)  # Should cover most of the world
        self.assertEqual(countries[0]["name"], "Afghanistan")  # Alphabetical

    def test_device_presets(self):
        """Device presets exist with expected keys."""
        self.assertIn("phone-charger", DEVICE_PRESETS)
        self.assertIn("laptop-charger", DEVICE_PRESETS)
        self.assertIn("hair-dryer", DEVICE_PRESETS)
        # All presets have required fields
        for preset in DEVICE_PRESETS.values():
            self.assertIn("name", preset)
            self.assertIn("plug_type", preset)
            self.assertIn("voltage_min", preset)
            self.assertIn("voltage_max", preset)


class TestMatcher(unittest.TestCase):
    """Tests for the voltage/plug matching logic."""

    def setUp(self):
        self.thailand = CountryInfo(
            name="Thailand",
            plug_types=["A", "B", "C", "F", "O"],
            voltage=230,
            frequency=50,
        )
        self.uk = CountryInfo(
            name="United Kingdom",
            plug_types=["G"],
            voltage=230,
            frequency=50,
        )
        self.us = CountryInfo(
            name="United States",
            plug_types=["A", "B"],
            voltage=120,
            frequency=60,
        )
        self.japan = CountryInfo(
            name="Japan",
            plug_types=["A", "B"],
            voltage=100,
            frequency=50,
        )

    def test_resolve_device_preset(self):
        """Resolve a known preset."""
        device = resolve_device("phone-charger")
        self.assertEqual(device.name, "Phone Charger (USB)")
        self.assertEqual(device.voltage_min, 100)
        self.assertEqual(device.voltage_max, 240)

    def test_resolve_device_custom(self):
        """Resolve a custom device name."""
        device = resolve_device(
            "My Fancy Kettle", plug_type="G", voltage_min=220, voltage_max=240
        )
        self.assertEqual(device.name, "My Fancy Kettle")
        self.assertEqual(device.plug_type, "G")
        self.assertEqual(device.voltage_min, 220)

    def test_match_phone_charger_thailand(self):
        """Phone charger (universal, type A) in Thailand (type A, 230V)."""
        device = resolve_device("phone-charger")
        result = match_device(device, self.thailand)
        self.assertTrue(result.compatible)
        self.assertFalse(result.needs_adapter)  # Type A is in Thailand's list
        self.assertFalse(result.needs_converter)  # 100-240V covers 230V

    def test_match_phone_charger_uk(self):
        """Phone charger (type A) in UK (type G)."""
        device = resolve_device("phone-charger")
        result = match_device(device, self.uk)
        self.assertTrue(result.compatible)  # Voltage is fine
        self.assertTrue(result.needs_adapter)  # Type A ≠ Type G
        self.assertFalse(result.needs_converter)  # 100-240V covers 230V

    def test_match_hair_dryer_uk(self):
        """US hair dryer (110-120V) in UK (230V)."""
        device = resolve_device("hair-dryer")
        result = match_device(device, self.uk)
        self.assertFalse(result.compatible)  # Voltage mismatch!
        self.assertTrue(result.needs_adapter)
        self.assertTrue(result.needs_converter)  # 110-120V doesn't cover 230V

    def test_match_hair_dryer_japan(self):
        """US hair dryer (110-120V) in Japan (100V)."""
        device = resolve_device("hair-dryer")
        result = match_device(device, self.japan)
        self.assertFalse(result.compatible)  # 110-120V doesn't cover 100V
        self.assertFalse(result.needs_adapter)  # Type A is used in Japan
        self.assertTrue(result.needs_converter)

    def test_match_laptop_thailand(self):
        """Laptop charger (universal, type C) in Thailand (types A,B,C,F,O)."""
        device = resolve_device("laptop-charger")
        result = match_device(device, self.thailand)
        self.assertTrue(result.compatible)
        self.assertFalse(result.needs_adapter)  # Type C is in Thailand's list
        self.assertFalse(result.needs_converter)

    def test_match_custom_device(self):
        """Custom device with specific voltage range."""
        device = Device(
            name="120V-Only Appliance",
            plug_type="A",
            voltage_min=110,
            voltage_max=120,
        )
        result = match_device(device, self.thailand)
        self.assertFalse(result.compatible)
        self.assertTrue(result.needs_converter)

    def test_plug_descriptions(self):
        """Plug type descriptions are human-readable."""
        desc = get_plug_description("G")
        self.assertIn("Type G", desc)
        self.assertIn("UK", desc)
        # Case insensitive
        desc2 = get_plug_description("g")
        self.assertEqual(desc, desc2)


class TestCLI(unittest.TestCase):
    """Tests for the CLI interface."""

    def test_list_countries_cli(self):
        """--list-countries produces output."""
        from portmatch.cli import run

        exit_code = run(["--list-countries"])
        self.assertEqual(exit_code, 0)

    def test_search_cli(self):
        """--search finds countries."""
        from portmatch.cli import run

        exit_code = run(["--search", "kingdom"])
        self.assertEqual(exit_code, 0)

    def test_version_cli(self):
        """--version shows version."""
        from portmatch.cli import run

        exit_code = run(["--version"])
        self.assertEqual(exit_code, 0)

    def test_unknown_country(self):
        """Unknown country returns exit code 1."""
        from portmatch.cli import run

        exit_code = run(["atlantis"])
        self.assertEqual(exit_code, 1)

    def test_basic_country_lookup(self):
        """Country lookup without devices prints info."""
        from portmatch.cli import run

        exit_code = run(["thailand"])
        self.assertEqual(exit_code, 0)

    def test_country_with_devices(self):
        """Country with devices shows match results."""
        from portmatch.cli import run

        exit_code = run(["thailand", "--devices", "phone-charger", "hair-dryer"])
        self.assertEqual(exit_code, 0)


if __name__ == "__main__":
    unittest.main()
