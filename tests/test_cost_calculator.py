"""Tests for the read-only recruit and keep cost calculator."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from backend.army_planner import DEFAULT_COMPOSITION  # noqa: E402
from backend.cost_calculator import (  # noqa: E402
    UNIT_COSTS,
    CostCalculator,
    CostLine,
    CostResult,
    UnitCost,
)


class CostCalculatorTests(unittest.TestCase):
    def setUp(self):
        self.calculator = CostCalculator()

    def test_unit_cost_table(self):
        expected = {
            "Raiders": (150, 4, 18),
            "Archers": (120, 5, 15),
            "Mystics": (220, 8, 28),
            "Phalanx": (180, 6, 22),
            "Cavalry": (260, 10, 35),
            "Siege Engines": (400, 15, 55),
        }
        self.assertEqual(list(UNIT_COSTS), list(expected))
        for unit, (gold, supplies, keep) in expected.items():
            cost = UNIT_COSTS[unit]
            self.assertIsInstance(cost, UnitCost)
            self.assertEqual((cost.unit, cost.gold, cost.supplies, cost.keep), (unit, gold, supplies, keep))

    def test_calculate_cost_raiders_and_archers(self):
        result = self.calculator.calculate_cost({"Raiders": 4, "Archers": 2})
        self.assertIsInstance(result, CostResult)
        self.assertEqual(result.gold, 840)
        self.assertEqual(result.supplies, 26)
        self.assertEqual(result.keep_total, 102)
        self.assertEqual(result.total_units, 6)
        self.assertEqual(len(result.breakdown), 2)
        first = result.breakdown[0]
        self.assertIsInstance(first, CostLine)
        self.assertEqual((first.unit, first.count, first.gold, first.supplies, first.keep), ("Raiders", 4, 600, 16, 72))
        second = result.breakdown[1]
        self.assertEqual((second.unit, second.count, second.gold, second.supplies, second.keep), ("Archers", 2, 240, 10, 30))

    def test_calculate_cost_default_composition(self):
        result = self.calculator.calculate_cost(DEFAULT_COMPOSITION)
        self.assertEqual(result.gold, 2260)
        self.assertEqual(result.supplies, 77)
        self.assertEqual(result.keep_total, 286)
        self.assertEqual(result.total_units, 12)
        self.assertEqual(
            [line.unit for line in result.breakdown],
            ["Raiders", "Archers", "Mystics", "Phalanx", "Cavalry", "Siege Engines"],
        )
        self.assertEqual(sum(line.gold for line in result.breakdown), result.gold)
        self.assertEqual(sum(line.supplies for line in result.breakdown), result.supplies)
        self.assertEqual(sum(line.keep for line in result.breakdown), result.keep_total)

    def test_empty_composition(self):
        result = self.calculator.calculate_cost({})
        self.assertEqual((result.gold, result.supplies, result.keep_total), (0, 0, 0))
        self.assertEqual(result.total_units, 0)
        self.assertEqual(result.breakdown, ())

    def test_none_composition(self):
        result = self.calculator.calculate_cost(None)
        self.assertEqual(result.gold, 0)
        self.assertEqual(result.total_units, 0)

    def test_zero_counts_are_skipped(self):
        result = self.calculator.calculate_cost({"Raiders": 0, "Siege Engines": 1, "Archers": 0})
        self.assertEqual(result.gold, 400)
        self.assertEqual(result.supplies, 15)
        self.assertEqual(result.keep_total, 55)
        self.assertEqual(result.total_units, 1)
        self.assertEqual([line.unit for line in result.breakdown], ["Siege Engines"])

    def test_list_input_and_case_insensitivity(self):
        result = self.calculator.calculate_cost(
            [{"unit": "siege engines", "count": 1}, {"unit": "RAIDERS", "count": 2}, ["raiders", 1]]
        )
        # Raiders: 3 x 150 = 450 gold, 3 x 4 = 12 supplies, 3 x 18 = 54 keep.
        # Siege Engines: 400 gold, 15 supplies, 55 keep.
        self.assertEqual(result.gold, 850)
        self.assertEqual(result.supplies, 27)
        self.assertEqual(result.keep_total, 109)
        self.assertEqual(result.total_units, 4)
        self.assertEqual([line.unit for line in result.breakdown], ["Raiders", "Siege Engines"])

    def test_get_unit_cost(self):
        cost = self.calculator.get_unit_cost("  MYSTICS ")
        self.assertEqual(cost, UnitCost(unit="Mystics", gold=220, supplies=8, keep=28))
        with self.assertRaises(ValueError):
            self.calculator.get_unit_cost("Dragons")
        with self.assertRaises(ValueError):
            self.calculator.get_unit_cost(None)  # type: ignore[arg-type]

    def test_list_unit_costs(self):
        rows = self.calculator.list_unit_costs()
        self.assertEqual(
            [row["unit"] for row in rows],
            ["Raiders", "Archers", "Mystics", "Phalanx", "Cavalry", "Siege Engines"],
        )
        self.assertEqual(rows[0], {"unit": "Raiders", "gold": 150, "supplies": 4, "keep": 18})

    def test_to_dict(self):
        data = self.calculator.calculate_cost({"Raiders": 4, "Archers": 2}).to_dict()
        self.assertEqual(data["gold"], 840)
        self.assertEqual(data["supplies"], 26)
        self.assertEqual(data["keep_total"], 102)
        self.assertEqual(data["total_units"], 6)
        self.assertEqual(
            data["breakdown"][0],
            {"unit": "Raiders", "count": 4, "gold": 600, "supplies": 16, "keep": 72},
        )

    def test_unknown_unit_raises(self):
        with self.assertRaises(ValueError):
            self.calculator.calculate_cost({"Dragons": 2})

    def test_invalid_counts_raise(self):
        with self.assertRaises(ValueError):
            self.calculator.calculate_cost({"Raiders": -2})
        with self.assertRaises(ValueError):
            self.calculator.calculate_cost({"Raiders": True})
        with self.assertRaises(ValueError):
            self.calculator.calculate_cost({"Raiders": 1.5})
        with self.assertRaises(ValueError):
            self.calculator.calculate_cost({"Raiders": "1"})

    def test_invalid_composition_container_raises(self):
        with self.assertRaises(ValueError):
            self.calculator.calculate_cost("Raiders=4")
        with self.assertRaises(ValueError):
            self.calculator.calculate_cost(10)
        with self.assertRaises(ValueError):
            self.calculator.calculate_cost([{"unit": "Raiders"}])


if __name__ == "__main__":
    unittest.main()
