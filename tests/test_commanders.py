"""Tests for the read-only commander roster tracker."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from backend.army_planner import FACTIONS  # noqa: E402
from backend.commanders import COMMANDERS, Commander, CommanderTracker  # noqa: E402


class CommanderTrackerTests(unittest.TestCase):
    def setUp(self):
        self.tracker = CommanderTracker()

    def test_six_commanders_in_roster(self):
        commanders = self.tracker.get_commanders()
        self.assertEqual(len(commanders), 6)
        self.assertEqual(commanders, list(COMMANDERS))
        for commander in commanders:
            self.assertIsInstance(commander, Commander)

    def test_two_commanders_per_faction(self):
        commanders = self.tracker.get_commanders()
        for key in FACTIONS:
            names = [commander.name for commander in commanders if commander.faction == key]
            self.assertEqual(len(names), 2, key)

    def test_commander_fields(self):
        expected_names = [
            "Raki the Bloodbound",
            "Tala Storm-Eye",
            "Prefect Valerius",
            "Legatus Aurelia",
            "Nassira of the Dunes",
            "Sekhema the Wind",
        ]
        self.assertEqual([commander.name for commander in self.tracker.get_commanders()], expected_names)
        for commander in self.tracker.get_commanders():
            self.assertEqual(len(commander.bonuses), 2, commander.name)
            self.assertEqual(len(commander.atlas_maps), 2, commander.name)
            self.assertTrue(all(commander.bonuses))
            self.assertTrue(all(commander.atlas_maps))
            self.assertTrue(commander.title)
            self.assertTrue(commander.notes)
            self.assertEqual(commander.faction_label, FACTIONS[commander.faction].label)

    def test_to_dict(self):
        data = self.tracker.get_commanders()[0].to_dict()
        self.assertEqual(data["name"], "Raki the Bloodbound")
        self.assertEqual(data["bonuses"], ["+10% Raiders attack speed", "+5% Cavalry flank damage"])
        self.assertEqual(data["atlas_maps"], ["Dried Lake Crossing", "Ashen Ridge"])
        self.assertEqual(data["faction"], "karui")
        self.assertEqual(data["faction_label"], "Karui Warband")
        self.assertEqual(set(data), {"name", "bonuses", "atlas_maps", "title", "faction", "faction_label", "notes"})

    def test_get_commander_case_insensitive(self):
        commander = self.tracker.get_commander("  prefect valerius ")
        self.assertEqual(commander.name, "Prefect Valerius")
        self.assertEqual(commander.faction, "eternal_empire")

    def test_get_unknown_commander_raises(self):
        with self.assertRaises(ValueError):
            self.tracker.get_commander("Nobody")
        with self.assertRaises(ValueError):
            self.tracker.get_commander(None)  # type: ignore[arg-type]

    def test_filter_by_faction(self):
        karui = self.tracker.filter_by_faction("karui")
        self.assertEqual([commander.name for commander in karui], ["Raki the Bloodbound", "Tala Storm-Eye"])
        maraketh = self.tracker.filter_by_faction("MARAKETH")
        self.assertEqual([commander.name for commander in maraketh], ["Nassira of the Dunes", "Sekhema the Wind"])
        empire = self.tracker.filter_by_faction("eternal_empire")
        self.assertEqual([commander.name for commander in empire], ["Prefect Valerius", "Legatus Aurelia"])

    def test_filter_unknown_faction_raises(self):
        with self.assertRaises(ValueError):
            self.tracker.filter_by_faction("unknown")
        with self.assertRaises(ValueError):
            self.tracker.filter_by_faction(None)  # type: ignore[arg-type]

    def test_get_commanders_returns_fresh_list(self):
        first = self.tracker.get_commanders()
        first.clear()
        self.assertEqual(len(self.tracker.get_commanders()), 6)

    def test_custom_roster(self):
        custom = Commander(
            name="Test Captain",
            bonuses=("+1 test bonus", "+2 test bonus"),
            atlas_maps=("Test Map",),
            faction="karui",
        )
        tracker = CommanderTracker([custom])
        self.assertEqual(tracker.get_commanders(), [custom])
        self.assertEqual(tracker.filter_by_faction("karui"), [custom])
        self.assertEqual(tracker.get_commander("test captain"), custom)

    def test_empty_roster_raises(self):
        with self.assertRaises(ValueError):
            CommanderTracker([])


if __name__ == "__main__":
    unittest.main()
