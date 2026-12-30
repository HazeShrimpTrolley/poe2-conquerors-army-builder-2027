# Changelog

All notable changes to the PoE 2 Conquerors Army Builder are documented here.
The format follows Keep a Changelog and the project uses semantic versioning.

## [1.0.0] - 2026-12-30

Initial release.

### Added

- Python 3.12+ backend (standard library only) with five modules:
  - `counter_matrix.py`: unit catalog (`Raiders`, `Archers`, `Mystics`,
    `Phalanx`, `Cavalry`, `Siege Engines`), strong/weak relationships, and
    `CounterMatrix.get_counters()` returning `CounterInfo`.
  - `army_planner.py`: three factions (Karui Warband, Eternal Empire Legion,
    Maraketh Host) and `ArmyPlanner.compose()` returning `ArmyResult` with
    composition, weaknesses, and counters.
  - `cost_calculator.py`: static recruit and upkeep table and
    `CostCalculator.calculate_cost()` returning `CostResult` with `gold`,
    `supplies`, `keep_total`, unit count, and a per-unit breakdown.
  - `commanders.py`: six-commander roster with bonuses and atlas maps, plus
    `CommanderTracker` lookups and faction filtering.
  - `main.py`: JSON-lines stdio server (`describe`, `compose`, `cost`,
    `counter`, `counters`, `commanders`) and CLI helpers.
- TypeScript + React UI with three tabs:
  - Composition: faction picker, unit count steppers, live weaknesses and
    counters summary, planner notes, and the full counter matrix table.
  - Cost: recruit gold, supplies, daily keep total, and cost breakdown table
    that follows the composition built in the Composition tab.
  - Commanders: roster cards with bonuses and atlas maps, faction filter,
    recruited progress bar, and a session-only recruited mark toggle.
- Electron desktop shell that starts the Python backend and exposes a narrow
  `window.armyBuilder.request()` bridge.
- Unit test suite covering the counter matrix, planner, cost calculator,
  commander tracker, stdio protocol, dispatcher, and CLI.
- Developer notes covering the read-only design, data update workflow, and
  community-sourced data limitations.
- MIT license.
