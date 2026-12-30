"""Army recruit cost calculator (read-only planning math).

Turns a unit composition into the gold and supplies needed to recruit it and
the daily gold needed to keep it fielded. Figures are planning estimates from
the static cost table below, not live game prices.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterable, Mapping

try:  # running as a package module
    from .counter_matrix import UNIT_TYPES, normalize_unit_type
except ImportError:  # running with src on sys.path
    from counter_matrix import UNIT_TYPES, normalize_unit_type


@dataclass(frozen=True)
class UnitCost:
    """Recruit and upkeep cost for one unit."""

    unit: str
    gold: int
    supplies: int
    keep: int


@dataclass(frozen=True)
class CostLine:
    """Cost contribution of one unit type in a composition."""

    unit: str
    count: int
    gold: int
    supplies: int
    keep: int


@dataclass(frozen=True)
class CostResult:
    """Total recruit and upkeep cost for a composition."""

    gold: int
    supplies: int
    keep_total: int
    total_units: int = 0
    breakdown: tuple[CostLine, ...] = ()

    def to_dict(self) -> dict:
        return {
            "gold": self.gold,
            "supplies": self.supplies,
            "keep_total": self.keep_total,
            "total_units": self.total_units,
            "breakdown": [asdict(line) for line in self.breakdown],
        }


# Static cost table: gold and supplies are spent once to recruit one unit;
# keep is the daily gold upkeep for one unit on campaign. See docs/NOTES.md
# for update steps.
UNIT_COSTS: dict[str, UnitCost] = {
    "Raiders": UnitCost(unit="Raiders", gold=150, supplies=4, keep=18),
    "Archers": UnitCost(unit="Archers", gold=120, supplies=5, keep=15),
    "Mystics": UnitCost(unit="Mystics", gold=220, supplies=8, keep=28),
    "Phalanx": UnitCost(unit="Phalanx", gold=180, supplies=6, keep=22),
    "Cavalry": UnitCost(unit="Cavalry", gold=260, supplies=10, keep=35),
    "Siege Engines": UnitCost(unit="Siege Engines", gold=400, supplies=15, keep=55),
}

_UNIT_COST_LOOKUP = {unit.lower(): cost for unit, cost in UNIT_COSTS.items()}


def _check_count(value: object, unit: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"count for {unit} must be a whole number")
    if value < 0:
        raise ValueError(f"count for {unit} must be zero or positive")
    return value


def _normalize_composition(composition: object) -> dict[str, int]:
    """Accept a mapping or a list of {unit, count} entries.

    Returns canonical unit names mapped to summed counts (including zeros).
    """
    if composition is None:
        return {}
    entries: list[tuple[object, object]] = []
    if isinstance(composition, Mapping):
        entries = list(composition.items())
    elif isinstance(composition, Iterable) and not isinstance(composition, (str, bytes, bytearray)):
        for item in composition:
            if isinstance(item, Mapping) and "unit" in item and "count" in item:
                entries.append((item["unit"], item["count"]))
            elif isinstance(item, (list, tuple)) and len(item) == 2:
                entries.append((item[0], item[1]))
            else:
                raise ValueError("each composition entry must be {unit, count} or a [unit, count] pair")
    else:
        raise ValueError(
            "composition must be a mapping of unit counts or a list of {unit, count} entries"
        )

    counts: dict[str, int] = {}
    for raw_unit, raw_count in entries:
        if not isinstance(raw_unit, str):
            raise ValueError("unit names must be strings")
        canonical = normalize_unit_type(raw_unit)
        count = _check_count(raw_count, canonical)
        counts[canonical] = counts.get(canonical, 0) + count
    return counts


class CostCalculator:
    """Calculates recruit and upkeep costs for a unit composition (read-only)."""

    def calculate_cost(self, composition: object) -> CostResult:
        """Return gold, supplies, and keep totals for the given composition.

        ``composition`` may be a mapping such as ``{"Raiders": 4, "Phalanx": 3}``
        or a list such as ``[{"unit": "Raiders", "count": 4}]``. Unit names are
        matched case-insensitively. Zero counts contribute nothing and are left
        out of ``breakdown``.

        - ``gold``: one-time gold spent to recruit every unit.
        - ``supplies``: one-time supplies spent to recruit every unit.
        - ``keep_total``: daily gold needed to keep the whole army fielded.
        """
        counts = _normalize_composition(composition)
        breakdown: list[CostLine] = []
        gold_total = 0
        supplies_total = 0
        keep_total = 0
        total_units = 0

        for unit in UNIT_TYPES:
            count = counts.get(unit, 0)
            if count <= 0:
                continue
            cost = UNIT_COSTS[unit]
            line_gold = count * cost.gold
            line_supplies = count * cost.supplies
            line_keep = count * cost.keep
            breakdown.append(
                CostLine(
                    unit=unit,
                    count=count,
                    gold=line_gold,
                    supplies=line_supplies,
                    keep=line_keep,
                )
            )
            gold_total += line_gold
            supplies_total += line_supplies
            keep_total += line_keep
            total_units += count

        return CostResult(
            gold=gold_total,
            supplies=supplies_total,
            keep_total=keep_total,
            total_units=total_units,
            breakdown=tuple(breakdown),
        )

    def get_unit_cost(self, unit: str) -> UnitCost:
        """Return the static cost entry for one unit type."""
        if not isinstance(unit, str):
            raise ValueError("unit must be a string")
        key = unit.strip().lower()
        if key not in _UNIT_COST_LOOKUP:
            raise ValueError(
                f"unknown unit type '{unit}'. Expected one of: {', '.join(UNIT_COSTS)}"
            )
        return _UNIT_COST_LOOKUP[key]

    def list_unit_costs(self) -> list[dict]:
        """Return the unit cost table in catalog order for the UI."""
        return [asdict(UNIT_COSTS[unit]) for unit in UNIT_TYPES if unit in UNIT_COSTS]
