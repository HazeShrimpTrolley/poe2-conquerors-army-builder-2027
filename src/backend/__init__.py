"""PoE 2 Conquerors Army Builder backend package (read-only planners)."""

from .army_planner import (
    DEFAULT_COMPOSITION,
    DEFAULT_FACTION,
    FACTIONS,
    ArmyPlanner,
    ArmyResult,
    Faction,
)
from .commanders import COMMANDERS, Commander, CommanderTracker
from .cost_calculator import UNIT_COSTS, CostCalculator, CostLine, CostResult, UnitCost
from .counter_matrix import UNIT_TYPES, CounterInfo, CounterMatrix

__all__ = [
    "ArmyPlanner",
    "ArmyResult",
    "COMMANDERS",
    "Commander",
    "CommanderTracker",
    "CostCalculator",
    "CostLine",
    "CostResult",
    "CounterInfo",
    "CounterMatrix",
    "DEFAULT_COMPOSITION",
    "DEFAULT_FACTION",
    "FACTIONS",
    "Faction",
    "UNIT_COSTS",
    "UNIT_TYPES",
    "UnitCost",
]

__version__ = "1.0.0"
