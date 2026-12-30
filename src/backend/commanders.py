"""Commander roster tracker data (read-only static list).

Commanders are fictional planning entries with bonuses and the atlas maps
they favor. The tracker exposes the roster and simple lookups; it never reads
game memory or save files, and recruited state lives only in the UI session.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

try:  # running as a package module
    from .army_planner import FACTIONS
except ImportError:  # running with src on sys.path
    from army_planner import FACTIONS


@dataclass(frozen=True)
class Commander:
    """One commander with bonuses and favored atlas maps."""

    name: str
    bonuses: tuple[str, ...]
    atlas_maps: tuple[str, ...]
    title: str = ""
    faction: str = ""
    faction_label: str = ""
    notes: str = ""

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "bonuses": list(self.bonuses),
            "atlas_maps": list(self.atlas_maps),
            "title": self.title,
            "faction": self.faction,
            "faction_label": self.faction_label,
            "notes": self.notes,
        }


# Static roster of six commanders, two per faction. Bonuses and atlas map
# names are community-sourced planning data; see docs/NOTES.md for updates.
COMMANDERS: tuple[Commander, ...] = (
    Commander(
        name="Raki the Bloodbound",
        bonuses=("+10% Raiders attack speed", "+5% Cavalry flank damage"),
        atlas_maps=("Dried Lake Crossing", "Ashen Ridge"),
        title="Karui War-Chief",
        faction="karui",
        faction_label=FACTIONS["karui"].label,
        notes="Aggressive leader for raider-heavy warbands.",
    ),
    Commander(
        name="Tala Storm-Eye",
        bonuses=("+8% Archers range", "+10% Archers recruit gold discount"),
        atlas_maps=("Thunderhead Bluffs", "Saltwind Cove"),
        title="Karui Sky-Caller",
        faction="karui",
        faction_label=FACTIONS["karui"].label,
        notes="Ranged specialist; screen her archers with Raiders.",
    ),
    Commander(
        name="Prefect Valerius",
        bonuses=("+12% Phalanx armor", "+10% Siege Engines damage to walls"),
        atlas_maps=("Emperor's Causeway", "Marble Forum"),
        title="Imperial Prefect",
        faction="eternal_empire",
        faction_label=FACTIONS["eternal_empire"].label,
        notes="Anchors shield lines and siege trains.",
    ),
    Commander(
        name="Legatus Aurelia",
        bonuses=("+8% Mystics spell damage", "+12% supplies recovered per raid"),
        atlas_maps=("Gilded Aqueduct", "The Colosseum"),
        title="Imperial Legatus",
        faction="eternal_empire",
        faction_label=FACTIONS["eternal_empire"].label,
        notes="Sustain-focused leader for mystic-heavy legions.",
    ),
    Commander(
        name="Nassira of the Dunes",
        bonuses=("+10% Archers fire rate", "+8% Raiders movement speed"),
        atlas_maps=("Sunbaked Dunes", "Caravan Route"),
        title="Maraketh Pathfinder",
        faction="maraketh",
        faction_label=FACTIONS["maraketh"].label,
        notes="Fast skirmish leader for mobile hosts.",
    ),
    Commander(
        name="Sekhema the Wind",
        bonuses=("+12% Cavalry speed", "+10% gold from atlas maps"),
        atlas_maps=("Mirage Oasis", "Tradewind Pass"),
        title="Maraketh Outrider",
        faction="maraketh",
        faction_label=FACTIONS["maraketh"].label,
        notes="Cavalry leader who improves map income.",
    ),
)


class CommanderTracker:
    """Read-only access to the commander roster with simple lookups."""

    def __init__(self, commanders: Iterable[Commander] | None = None) -> None:
        source = tuple(COMMANDERS if commanders is None else commanders)
        if not source:
            raise ValueError("at least one commander is required")
        self._commanders: tuple[Commander, ...] = source

    def get_commanders(self) -> list[Commander]:
        """Return every commander in roster order."""
        return list(self._commanders)

    def get_commander(self, name: str) -> Commander:
        """Return one commander by name (case-insensitive)."""
        if not isinstance(name, str):
            raise ValueError("name must be a string")
        key = name.strip().lower()
        for commander in self._commanders:
            if commander.name.lower() == key:
                return commander
        raise ValueError(f"unknown commander '{name}'")

    def filter_by_faction(self, faction: str) -> list[Commander]:
        """Return commanders belonging to one faction key."""
        if not isinstance(faction, str):
            raise ValueError("faction must be a string")
        key = faction.strip().lower()
        known = {commander.faction for commander in self._commanders}
        if key not in known:
            raise ValueError(f"unknown faction '{faction}'. Expected one of: {', '.join(sorted(known))}")
        return [commander for commander in self._commanders if commander.faction == key]
