"""Tests for the read-only counter matrix."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from backend.counter_matrix import (  # noqa: E402
    STRONG_AGAINST,
    UNIT_TYPES,
    WEAK_AGAINST,
    CounterInfo,
    CounterMatrix,
    normalize_unit_type,
)


class CounterMatrixTests(unittest.TestCase):
    def setUp(self):
        self.matrix = CounterMatrix()

    def test_unit_catalog_order(self):
        self.assertEqual(
            UNIT_TYPES,
            ("Raiders", "Archers", "Mystics", "Phalanx", "Cavalry", "Siege Engines"),
        )
        self.assertEqual(self.matrix.list_units(), list(UNIT_TYPES))

    def test_mystics_counters(self):
        info = self.matrix.get_counters("Mystics")
        self.assertIsInstance(info, CounterInfo)
        self.assertEqual(info.unit_type, "Mystics")
        self.assertEqual(info.strong_against, ("Phalanx", "Cavalry"))
        self.assertEqual(info.weak_against, ("Raiders", "Archers"))

    def test_expected_edges(self):
        self.assertEqual(self.matrix.get_counters("Raiders").strong_against, ("Archers", "Mystics"))
        self.assertEqual(self.matrix.get_counters("Raiders").weak_against, ("Cavalry", "Siege Engines"))
        self.assertEqual(self.matrix.get_counters("Archers").strong_against, ("Mystics", "Phalanx"))
        self.assertEqual(self.matrix.get_counters("Archers").weak_against, ("Raiders", "Siege Engines"))
        self.assertEqual(self.matrix.get_counters("Phalanx").strong_against, ("Cavalry", "Siege Engines"))
        self.assertEqual(self.matrix.get_counters("Phalanx").weak_against, ("Archers", "Mystics"))
        self.assertEqual(self.matrix.get_counters("Cavalry").strong_against, ("Siege Engines", "Raiders"))
        self.assertEqual(self.matrix.get_counters("Cavalry").weak_against, ("Mystics", "Phalanx"))
        self.assertEqual(self.matrix.get_counters("Siege Engines").strong_against, ("Raiders", "Archers"))
        self.assertEqual(self.matrix.get_counters("Siege Engines").weak_against, ("Phalanx", "Cavalry"))

    def test_every_unit_beats_two_and_loses_to_two(self):
        for unit in UNIT_TYPES:
            info = self.matrix.get_counters(unit)
            self.assertEqual(len(info.strong_against), 2, unit)
            self.assertEqual(len(info.weak_against), 2, unit)
            self.assertNotIn(unit, info.strong_against)
            self.assertNotIn(unit, info.weak_against)

    def test_weak_against_is_derived_from_strong(self):
        for unit in UNIT_TYPES:
            expected = tuple(
                other for other in UNIT_TYPES if unit in STRONG_AGAINST[other]
            )
            self.assertEqual(WEAK_AGAINST[unit], expected)
            self.assertEqual(self.matrix.get_counters(unit).weak_against, expected)

    def test_matrix_is_symmetric(self):
        for winner in UNIT_TYPES:
            for loser in STRONG_AGAINST[winner]:
                self.assertIn(winner, WEAK_AGAINST[loser])
                self.assertIn(winner, self.matrix.get_counters(loser).weak_against)

    def test_case_insensitive_and_trimmed(self):
        info = self.matrix.get_counters("  siege engines ")
        self.assertEqual(info.unit_type, "Siege Engines")
        self.assertEqual(normalize_unit_type("ARCHERS"), "Archers")
        self.assertEqual(normalize_unit_type("mystics"), "Mystics")

    def test_unknown_unit_raises(self):
        with self.assertRaises(ValueError):
            self.matrix.get_counters("Dragons")
        with self.assertRaises(ValueError):
            self.matrix.get_counters("")

    def test_non_string_unit_raises(self):
        with self.assertRaises(ValueError):
            normalize_unit_type(None)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            normalize_unit_type(5)  # type: ignore[arg-type]

    def test_get_matrix_in_catalog_order(self):
        rows = self.matrix.get_matrix()
        self.assertEqual([row.unit_type for row in rows], list(UNIT_TYPES))

    def test_to_dict(self):
        data = self.matrix.get_counters("Raiders").to_dict()
        self.assertEqual(
            data,
            {
                "strong_against": ["Archers", "Mystics"],
                "weak_against": ["Cavalry", "Siege Engines"],
                "unit_type": "Raiders",
            },
        )


if __name__ == "__main__":
    unittest.main()
