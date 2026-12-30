"""Tests for the read-only army composition planner."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from backend.army_planner import (  # noqa: E402
    DEFAULT_COMPOSITION,
    DEFAULT_FACTION,
    FACTIONS,
    ArmyPlanner,
    ArmyResult,
    Faction,
)


class ArmyPlannerTests(unittest.TestCase):
    def setUp(self):
        self.planner = ArmyPlanner()

    def test_three_factions(self):
        self.assertEqual(list(FACTIONS), ["karui", "eternal_empire", "maraketh"])
        self.assertEqual(FACTIONS["karui"].label, "Karui Warband")
        self.assertEqual(FACTIONS["eternal_empire"].label, "Eternal Empire Legion")
        self.assertEqual(FACTIONS["maraketh"].label, "Maraketh Host")
        self.assertEqual(FACTIONS["karui"].favored_units, ("Raiders", "Cavalry"))
        self.assertEqual(FACTIONS["eternal_empire"].favored_units, ("Phalanx", "Siege Engines"))
        self.assertEqual(FACTIONS["maraketh"].favored_units, ("Archers", "Mystics"))
        self.assertEqual(DEFAULT_FACTION, "karui")

    def test_compose_raiders_and_archers(self):
        result = self.planner.compose("karui", {"Raiders": 4, "Archers": 2})
        self.assertIsInstance(result, ArmyResult)
        self.assertEqual(result.composition, {"Raiders": 4, "Archers": 2})
        self.assertEqual(result.weaknesses, ["Raiders", "Cavalry", "Siege Engines"])
        self.assertEqual(result.counters, ["Archers", "Mystics", "Phalanx"])
        self.assertEqual(result.faction, "karui")
        self.assertEqual(result.faction_label, "Karui Warband")
        self.assertEqual(result.total_units, 6)
        self.assertEqual(result.favored_units, ["Raiders", "Cavalry"])
        self.assertTrue(result.notes)

    def test_compose_default_composition(self):
        result = self.planner.compose(DEFAULT_FACTION, dict(DEFAULT_COMPOSITION))
        self.assertEqual(result.composition, DEFAULT_COMPOSITION)
        self.assertEqual(result.total_units, 12)
        # Every unit type is present, so every unit type can threaten and be beaten.
        self.assertEqual(
            result.weaknesses,
            ["Raiders", "Archers", "Mystics", "Phalanx", "Cavalry", "Siege Engines"],
        )
        self.assertEqual(
            result.counters,
            ["Raiders", "Archers", "Mystics", "Phalanx", "Cavalry", "Siege Engines"],
        )

    def test_single_unit_counters(self):
        result = self.planner.compose("maraketh", {"Mystics": 1})
        self.assertEqual(result.composition, {"Mystics": 1})
        self.assertEqual(result.weaknesses, ["Raiders", "Archers"])
        self.assertEqual(result.counters, ["Phalanx", "Cavalry"])
        self.assertEqual(result.faction_label, "Maraketh Host")
        self.assertEqual(result.total_units, 1)

    def test_zero_counts_are_omitted(self):
        result = self.planner.compose("karui", {"Raiders": 2, "Archers": 0, "Mystics": 0})
        self.assertEqual(result.composition, {"Raiders": 2})
        self.assertEqual(result.total_units, 2)
        self.assertEqual(result.weaknesses, ["Cavalry", "Siege Engines"])
        self.assertEqual(result.counters, ["Archers", "Mystics"])

    def test_empty_army_is_allowed(self):
        result = self.planner.compose("eternal_empire", {})
        self.assertEqual(result.composition, {})
        self.assertEqual(result.weaknesses, [])
        self.assertEqual(result.counters, [])
        self.assertEqual(result.total_units, 0)
        self.assertEqual(result.faction, "eternal_empire")
        self.assertTrue(any("No units selected" in note for note in result.notes))

    def test_none_units_is_empty_army(self):
        result = self.planner.compose("karui", None)
        self.assertEqual(result.total_units, 0)
        self.assertEqual(result.composition, {})

    def test_list_input_sums_duplicates(self):
        result = self.planner.compose(
            "karui",
            [{"unit": "raiders", "count": 2}, {"unit": "Raiders", "count": 1}, ["Archers", 1]],
        )
        self.assertEqual(result.composition, {"Raiders": 3, "Archers": 1})
        self.assertEqual(result.total_units, 4)

    def test_faction_is_case_insensitive(self):
        result = self.planner.compose("  ETERNAL_EMPIRE ", {"Phalanx": 1})
        self.assertEqual(result.faction, "eternal_empire")
        self.assertEqual(result.weaknesses, ["Archers", "Mystics"])
        self.assertEqual(result.counters, ["Cavalry", "Siege Engines"])

    def test_favored_units_note_when_missing(self):
        result = self.planner.compose("karui", {"Archers": 1})
        self.assertTrue(any("not selected" in note for note in result.notes))

    def test_unknown_faction_raises(self):
        with self.assertRaises(ValueError):
            self.planner.compose("unknown", {})
        with self.assertRaises(ValueError):
            self.planner.compose(None, {})  # type: ignore[arg-type]

    def test_unknown_unit_raises(self):
        with self.assertRaises(ValueError):
            self.planner.compose("karui", {"Dragons": 1})

    def test_invalid_counts_raise(self):
        with self.assertRaises(ValueError):
            self.planner.compose("karui", {"Raiders": -1})
        with self.assertRaises(ValueError):
            self.planner.compose("karui", {"Raiders": True})
        with self.assertRaises(ValueError):
            self.planner.compose("karui", {"Raiders": 2.5})
        with self.assertRaises(ValueError):
            self.planner.compose("karui", {"Raiders": "4"})

    def test_invalid_units_container_raises(self):
        with self.assertRaises(ValueError):
            self.planner.compose("karui", "Raiders=4")
        with self.assertRaises(ValueError):
            self.planner.compose("karui", 4)
        with self.assertRaises(ValueError):
            self.planner.compose("karui", [{"unit": "Raiders"}])

    def test_list_factions(self):
        rows = self.planner.list_factions()
        self.assertEqual([row["key"] for row in rows], ["karui", "eternal_empire", "maraketh"])
        self.assertEqual(rows[0]["favored_units"], ["Raiders", "Cavalry"])

    def test_to_dict(self):
        data = self.planner.compose("karui", {"Raiders": 4, "Archers": 2}).to_dict()
        self.assertEqual(data["composition"], {"Raiders": 4, "Archers": 2})
        self.assertEqual(data["weaknesses"], ["Raiders", "Cavalry", "Siege Engines"])
        self.assertEqual(data["counters"], ["Archers", "Mystics", "Phalanx"])
        self.assertEqual(data["total_units"], 6)
        self.assertIn("notes", data)

    def test_custom_factions(self):
        custom = {
            "nomads": Faction(
                key="nomads",
                label="Desert Nomads",
                style="Hit and run",
                favored_units=("Archers",),
                notes="Custom test faction.",
            )
        }
        planner = ArmyPlanner(factions=custom)
        result = planner.compose("nomads", {"Archers": 2})
        self.assertEqual(result.faction, "nomads")
        self.assertEqual(result.faction_label, "Desert Nomads")
        self.assertEqual(result.favored_units, ["Archers"])
        # A custom planner must not accept the built-in factions.
        with self.assertRaises(ValueError):
            planner.compose("karui", {})

    def test_empty_faction_table_raises(self):
        with self.assertRaises(ValueError):
            ArmyPlanner(factions={})


if __name__ == "__main__":
    unittest.main()
