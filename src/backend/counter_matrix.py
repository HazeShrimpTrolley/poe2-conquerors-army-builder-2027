"""Counter matrix for army unit types (read-only static data).

Each unit type is strong against two unit types and weak against two unit
types. The relationships form a regular directed graph: in catalog order each
unit beats the next two units and loses to the two before it. Weak
relationships are derived from ``STRONG_AGAINST`` so the matrix always stays
symmetric.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

UNIT_TYPES: tuple[str, ...] = (
    "Raiders",
    "Archers",
    "Mystics",
    "Phalanx",
    "Cavalry",
    "Siege Engines",
)

# Strong relationships, in catalog order. See docs/NOTES.md for update steps.
STRONG_AGAINST: dict[str, tuple[str, ...]] = {
    "Raiders": ("Archers", "Mystics"),
    "Archers": ("Mystics", "Phalanx"),
    "Mystics": ("Phalanx", "Cavalry"),
    "Phalanx": ("Cavalry", "Siege Engines"),
    "Cavalry": ("Siege Engines", "Raiders"),
    "Siege Engines": ("Raiders", "Archers"),
}

WEAK_AGAINST: dict[str, tuple[str, ...]] = {
    unit: tuple(other for other in UNIT_TYPES if unit in STRONG_AGAINST[other])
    for unit in UNIT_TYPES
}

_UNIT_LOOKUP = {unit.lower(): unit for unit in UNIT_TYPES}


@dataclass(frozen=True)
class CounterInfo:
    """What one unit type beats and what beats it."""

    strong_against: tuple[str, ...]
    weak_against: tuple[str, ...]
    unit_type: str = ""

    def to_dict(self) -> dict:
        data = asdict(self)
        data["strong_against"] = list(self.strong_against)
        data["weak_against"] = list(self.weak_against)
        return data


def normalize_unit_type(unit_type: str) -> str:
    if not isinstance(unit_type, str):
        raise ValueError("unit_type must be a string")
    key = unit_type.strip().lower()
    if key not in _UNIT_LOOKUP:
        raise ValueError(
            f"unknown unit type '{unit_type}'. Expected one of: {', '.join(UNIT_TYPES)}"
        )
    return _UNIT_LOOKUP[key]


class CounterMatrix:
    """Read-only lookup table for unit strengths and weaknesses."""

    def get_counters(self, unit_type: str) -> CounterInfo:
        """Return strengths and weaknesses for one unit type."""
        canonical = normalize_unit_type(unit_type)
        return CounterInfo(
            strong_against=STRONG_AGAINST[canonical],
            weak_against=WEAK_AGAINST[canonical],
            unit_type=canonical,
        )

    def list_units(self) -> list[str]:
        """Unit types in catalog order."""
        return list(UNIT_TYPES)

    def get_matrix(self) -> list[CounterInfo]:
        """Counter info for every unit type in catalog order."""
        return [self.get_counters(unit) for unit in UNIT_TYPES]
