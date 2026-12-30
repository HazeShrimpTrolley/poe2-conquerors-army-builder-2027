"""Army composition planner (read-only calculator).

The planner combines a faction choice with a list of unit counts and reports
the composition, the enemy unit types that threaten it, and the enemy unit
types it can beat. It works only with the numbers supplied by the user and
the static tables in this repository; it never reads game memory, game files,
or network traffic.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterable, Mapping

try:  # running as a package module
    from .counter_matrix import UNIT_TYPES, CounterMatrix, normalize_unit_type
except ImportError:  # running with src on sys.path
    from counter_matrix import UNIT_TYPES, CounterMatrix, normalize_unit_type

DEFAULT_FACTION = "karui"

DEFAULT_COMPOSITION: dict[str, int] = {
    "Raiders": 4,
    "Archers": 2,
    "Mystics": 1,
    "Phalanx": 3,
    "Cavalry": 1,
    "Siege Engines": 1,
}


@dataclass(frozen=True)
class Faction:
    """Static description of one playable army faction."""

    key: str
    label: str
    style: str
    favored_units: tuple[str, ...]
    notes: str

    def to_dict(self) -> dict:
        data = asdict(self)
        data["favored_units"] = list(self.favored_units)
        return data


@dataclass(frozen=True)
class ArmyResult:
    """Composition summary for one faction and unit selection."""

    composition: dict[str, int]
    weaknesses: list[str]
    counters: list[str]
    faction: str
    faction_label: str
    total_units: int
    favored_units: list[str]
    notes: list[str]

    def to_dict(self) -> dict:
        return asdict(self)


# Three faction variants. Favored units are suggestions only; any unit can be
# recruited under any faction. See docs/NOTES.md for update steps.
FACTIONS: dict[str, Faction] = {
    "karui": Faction(
        key="karui",
        label="Karui Warband",
        style="Shock raids and fast flanking",
        favored_units=("Raiders", "Cavalry"),
        notes=(
            "Karui warbands favor Raiders and Cavalry; pair them with Archers "
            "for ranged cover."
        ),
    ),
    "eternal_empire": Faction(
        key="eternal_empire",
        label="Eternal Empire Legion",
        style="Disciplined shield lines and siege craft",
        favored_units=("Phalanx", "Siege Engines"),
        notes=(
            "Imperial legions lean on Phalanx and Siege Engines; add Mystics "
            "to break enemy cavalry."
        ),
    ),
    "maraketh": Faction(
        key="maraketh",
        label="Maraketh Host",
        style="Mobile skirmishers and ranged pressure",
        favored_units=("Archers", "Mystics"),
        notes=(
            "Maraketh hosts favor Archers and Mystics; screen them with Raiders "
            "against enemy Cavalry."
        ),
    ),
}

def _check_count(value: object, unit: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"count for {unit} must be a whole number")
    if value < 0:
        raise ValueError(f"count for {unit} must be zero or positive")
    return value


def _normalize_units(units: object) -> dict[str, int]:
    """Accept a mapping or a list of {unit, count} entries.

    Returns canonical unit names mapped to summed counts (including zeros).
    """
    if units is None:
        return {}
    entries: list[tuple[object, object]] = []
    if isinstance(units, Mapping):
        entries = list(units.items())
    elif isinstance(units, Iterable) and not isinstance(units, (str, bytes, bytearray)):
        for item in units:
            if isinstance(item, Mapping) and "unit" in item and "count" in item:
                entries.append((item["unit"], item["count"]))
            elif isinstance(item, (list, tuple)) and len(item) == 2:
                entries.append((item[0], item[1]))
            else:
                raise ValueError("each unit entry must be {unit, count} or a [unit, count] pair")
    else:
        raise ValueError("units must be a mapping of unit counts or a list of {unit, count} entries")

    counts: dict[str, int] = {}
    for raw_unit, raw_count in entries:
        if not isinstance(raw_unit, str):
            raise ValueError("unit names must be strings")
        canonical = normalize_unit_type(raw_unit)
        count = _check_count(raw_count, canonical)
        counts[canonical] = counts.get(canonical, 0) + count
    return counts


class ArmyPlanner:
    """Composes an army and evaluates its matchups (read-only)."""

    def __init__(
        self,
        factions: Mapping[str, Faction] | None = None,
        counter_matrix: CounterMatrix | None = None,
    ) -> None:
        source = FACTIONS if factions is None else factions
        if not source:
            raise ValueError("at least one faction is required")
        self._factions: dict[str, Faction] = {
            str(key).strip().lower(): profile for key, profile in source.items()
        }
        self._lookup: dict[str, tuple[str, Faction]] = {}
        for key, profile in self._factions.items():
            self._lookup[key] = (key, profile)
            self._lookup.setdefault(profile.key.strip().lower(), (key, profile))
        self.counter_matrix = counter_matrix or CounterMatrix()

    def _faction(self, faction: str) -> tuple[str, Faction]:
        if not isinstance(faction, str):
            raise ValueError("faction must be a string")
        key = faction.strip().lower()
        if key not in self._lookup:
            options = ", ".join(self._factions)
            raise ValueError(f"unknown faction '{faction}'. Expected one of: {options}")
        return self._lookup[key]

    def list_factions(self) -> list[dict]:
        """Return all faction options for the UI."""
        return [profile.to_dict() for profile in self._factions.values()]

    def compose(self, faction: str, units: object) -> ArmyResult:
        """Compose an army for a faction and report its weaknesses and counters.

        ``units`` may be a mapping such as ``{"Raiders": 4, "Archers": 2}`` or
        a list such as ``[{"unit": "Raiders", "count": 4}]``. Unit names are
        matched case-insensitively. Units with a zero count are omitted from
        ``composition``.

        ``weaknesses`` lists enemy unit types that beat at least one unit in
        the composition. ``counters`` lists enemy unit types that at least one
        unit in the composition can beat. The two lists are in catalog order.
        """
        key, profile = self._faction(faction)
        counts = _normalize_units(units)
        composition = {unit: counts[unit] for unit in UNIT_TYPES if counts.get(unit, 0) > 0}

        weakness_set: set[str] = set()
        counter_set: set[str] = set()
        for unit in composition:
            info = self.counter_matrix.get_counters(unit)
            weakness_set.update(info.weak_against)
            counter_set.update(info.strong_against)

        weaknesses = [unit for unit in UNIT_TYPES if unit in weakness_set]
        counters = [unit for unit in UNIT_TYPES if unit in counter_set]
        total_units = sum(composition.values())

        notes = [profile.notes]
        if total_units == 0:
            notes.append("No units selected yet: add recruits to see weaknesses and counters.")
        else:
            notes.append(
                f"{total_units} recruits across {len(composition)} unit types. "
                "Weaknesses and counters combine every unit present."
            )
            missing_favored = [unit for unit in profile.favored_units if unit not in composition]
            if missing_favored:
                notes.append(
                    f"{profile.label} favors {', '.join(profile.favored_units)}; "
                    f"not selected: {', '.join(missing_favored)}."
                )

        return ArmyResult(
            composition=composition,
            weaknesses=weaknesses,
            counters=counters,
            faction=key,
            faction_label=profile.label,
            total_units=total_units,
            favored_units=list(profile.favored_units),
            notes=notes,
        )
