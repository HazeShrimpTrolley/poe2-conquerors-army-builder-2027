# Developer notes

These notes describe how the PoE 2 Conquerors Army Builder is put together, how to
refresh its data after a game patch, and what the tool does not do.

## Read-only by design

The army builder is a **read-only** planning tool. It works only with:

- the numbers you type into the Composition tab;
- the static tables stored in this repository (`FACTIONS`, `UNIT_TYPES`,
  `STRONG_AGAINST`, `UNIT_COSTS`, `COMMANDERS`).

It does not read game memory, does not open or modify game files, does not attach
to the game client, and does not inspect network traffic. Everything the planner,
calculator, matrix, and tracker report is the result of arithmetic on the static
tables plus your input. Nothing is sent anywhere: the backend and the UI run on
the same machine, and no API keys, accounts, or telemetry are involved.

The `recruited` marks in the Commander tab exist only in the React state of the
current window. Closing the window clears them.

## Architecture

```
src/backend/counter_matrix.py   unit catalog, strong/weak relationships, CounterMatrix
src/backend/army_planner.py     factions, composition, weaknesses/counters, ArmyPlanner
src/backend/cost_calculator.py  unit costs, CostCalculator, CostResult
src/backend/commanders.py       commander roster, CommanderTracker
src/backend/main.py             stdio JSON-lines server + CLI helpers
src/ui/src/...                  React UI (App, ArmyComposer, CostCalculator, CommanderTracker)
src/ui/electron/...             Electron shell that spawns the Python backend
```

The UI never imports Python directly. Electron starts
`python -u src/backend/main.py serve` in the repository root and exchanges one
JSON object per line over stdin/stdout:

```
request : {"id": 1, "method": "compose", "params": {"faction": "karui", "units": {"Raiders": 4}}}
response: {"id": 1, "ok": true, "result": {...}}
error   : {"id": 1, "ok": false, "error": {"code": "bad_request", "message": "..."}}
```

Supported methods: `describe`, `compose`, `cost`, `counter`, `counters`,
`commanders`. Error codes: `parse_error`, `bad_request`, `unknown_method`,
`internal_error`.

`describe` returns everything the UI needs to render itself: faction options,
unit catalog in display order, the unit cost table, and the default faction and
unit counts. `App.tsx` loads `describe` once and keeps the selected faction and
unit counts in shared state, so the Composition and Cost tabs always show the
same army.

Electron picks the Python interpreter from `ARMY_PYTHON` first, then tries
`python` and `python3`. Set `ARMY_PYTHON` if your Python 3.12+ install is not on
`PATH`.

## Running locally

Backend CLI (no dependencies beyond Python 3.12+):

```
python src/backend/main.py describe
python src/backend/main.py compose --faction karui --unit Raiders=4 --unit Archers=2
python src/backend/main.py cost --unit Raiders=4 --unit Archers=2
python src/backend/main.py counter --unit-type Mystics
python src/backend/main.py counters
python src/backend/main.py commanders
python src/backend/main.py serve
```

Tests (stdlib `unittest`, pytest optional):

```
python -m unittest discover -s tests -v
```

Desktop UI:

```
cd src/ui
npm install
npm run build
npm run desktop
```

For live UI development, run `npm run dev` in one terminal (Vite serves on port
5175) and start Electron with `VITE_DEV_SERVER_URL=http://localhost:5175` set.

## Updating data after a patch

All game-facing numbers live in the backend so there is a single source of truth.

### 1. Faction options

Edit `FACTIONS` in `src/backend/army_planner.py`. Each entry is a `Faction`
with `key`, `label`, `style`, `favored_units`, and `notes`. Keep `favored_units`
as canonical unit names. The UI reads this table from `describe`; no UI edit is
needed for new faction text.

### 2. Unit catalog and counter matrix

Edit `UNIT_TYPES` and `STRONG_AGAINST` in `src/backend/counter_matrix.py`.

- `UNIT_TYPES` is the display order used by the planner, the calculator, and
  the matrix table.
- `STRONG_AGAINST` maps each unit type to the unit types it beats.
- `WEAK_AGAINST` is derived from `STRONG_AGAINST` at import time, so do not
  edit it by hand. Changing one side updates the other.
- Keep every name in `STRONG_AGAINST` identical to the canonical
  `UNIT_TYPES` entry. Lookup is case-insensitive, but the tables themselves
  must use exact names.

If you add or remove a unit type, update every place that lists units:

- `UNIT_TYPES` and `STRONG_AGAINST` in `counter_matrix.py`;
- `UNIT_COSTS` in `cost_calculator.py`;
- `DEFAULT_COMPOSITION` in `army_planner.py` (the sample army shown at start);
- `FALLBACK_COUNTS` in `src/ui/src/App.tsx` (used only if `describe` fails
  before the defaults arrive);
- the expected values in `tests/`.

### 3. Unit costs

Edit `UNIT_COSTS` in `src/backend/cost_calculator.py`. Values are planning
estimates: `gold` and `supplies` are one-time recruit costs per unit, `keep` is
daily gold per unit. The table key must match `UNIT_TYPES` exactly.

### 4. Commanders

Edit `COMMANDERS` in `src/backend/commanders.py`. Each `Commander` takes
`name`, `bonuses`, `atlas_maps`, `title`, `faction`, `faction_label`, and
`notes`. `faction` must be a key from `FACTIONS`; `faction_label` is taken from
`FACTIONS[key].label` so the two stay consistent. The roster currently holds
two commanders per faction, which the tests assert.

### 5. Update the version notes

Add an entry to `CHANGELOG.md` describing the data refresh and patch it
corresponds to. Bump `VERSION` in `src/backend/main.py` and `version` in
`src/ui/package.json` and `pyproject.toml` when the change is user-visible.

## Update checklist

1. Change the table(s) in `src/backend/`.
2. Search the repository for the old unit or faction name to catch copies
   (`DEFAULT_COMPOSITION`, `FALLBACK_COUNTS`, tests, docs).
3. Confirm `WEAK_AGAINST` was not hand-edited.
4. Run `python -m unittest discover -s tests -v` and update expected values
   where the data intentionally changed.
5. Run the CLI smoke commands above and check `describe`, `compose`, `cost`,
   `counter`, `counters`, and `commanders`.
6. If UI labels changed, run `npm run typecheck` and `npm run build` in
   `src/ui/`.
7. Add a `CHANGELOG.md` entry.

## Limitations

- **Community-sourced data.** Factions, unit names, matchup edges, costs, and
  commander entries are planning data maintained by the community. They are
  not extracted from the game client and may lag behind a patch. Treat every
  number as an estimate and verify against current game information.
- **Static estimates, not market prices.** Recruit gold, supplies, and daily
  keep come from the fixed `UNIT_COSTS` table. Discounts, events, or balance
  changes are not modeled. Commander bonuses such as recruit discounts are
  shown as roster text only and are not applied to cost totals.
- **Aggregated matchups.** `weaknesses` is the union of what beats any unit
  present, and `counters` is the union of what any unit present beats. Counts
  do not weight these lists: one Raider contributes the same edges as ten.
  A unit type can appear in the `counters` list even when its direct counter is
  also fielded; the planner does not simulate battles.
- **No persistence.** Unit counts, the selected faction, and recruited
  commander marks live in memory for the current window only. There is no
  save file, database, or account sync.
- **Desktop, single connection.** The Electron shell keeps one backend process
  for one window. There is no HTTP server, no remote access, and no multi-user
  state.
- **Not affiliated with the game.** Path of Exile 2 and its expansions belong
  to their respective owners. This is an unofficial fan-made planning tool.

## Troubleshooting

- **"Desktop bridge is not connected"** appears when the page is opened in a
  plain browser instead of the Electron window. Start it with
  `npm run desktop` from `src/ui`.
- **"No Python interpreter found"** means neither `ARMY_PYTHON` nor `python`
  on `PATH` could start the backend. Install Python 3.12+ or set
  `ARMY_PYTHON` to the full path of the interpreter.
- **"unknown unit type"** or **"unknown faction"** means a request used a name
  that is not in the static tables. Check `describe` for the accepted values.
