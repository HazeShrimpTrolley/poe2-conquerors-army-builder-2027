"""Entry point for the PoE 2 Conquerors Army Builder backend.

The backend is a read-only planning calculator. It talks to the desktop UI
over JSON lines on stdin/stdout and offers small CLI helpers for quick checks
from a terminal. It never reads game memory, game files, or network traffic.

stdio protocol (one JSON object per line):
  request : {"id": 1, "method": "compose", "params": {"faction": "karui", "units": {"Raiders": 4}}}
  response: {"id": 1, "ok": true, "result": {...}}
          | {"id": 1, "ok": false, "error": {"code": "bad_request", "message": "..."}}
"""

from __future__ import annotations

import argparse
import json
import sys
import threading
from typing import Any

try:  # running as a package module: python -m backend.main
    from .army_planner import DEFAULT_COMPOSITION, DEFAULT_FACTION, FACTIONS, ArmyPlanner
    from .commanders import CommanderTracker
    from .cost_calculator import CostCalculator
    from .counter_matrix import UNIT_TYPES, CounterMatrix
except ImportError:  # running as a plain script: python src/backend/main.py
    from army_planner import DEFAULT_COMPOSITION, DEFAULT_FACTION, FACTIONS, ArmyPlanner
    from commanders import CommanderTracker
    from cost_calculator import CostCalculator
    from counter_matrix import UNIT_TYPES, CounterMatrix

VERSION = "1.0.0"
APP_NAME = "PoE 2 Conquerors Army Builder"

DEFAULT_UNIT_TYPE = "Raiders"


class UnknownMethodError(Exception):
    """Raised when the UI asks for a method the backend does not provide."""


class Backend:
    """Wires the planner, cost calculator, counter matrix, and commander tracker."""

    def __init__(self) -> None:
        self.counter_matrix = CounterMatrix()
        self.planner = ArmyPlanner(counter_matrix=self.counter_matrix)
        self.costs = CostCalculator()
        self.commanders = CommanderTracker()

    def describe(self) -> dict:
        return {
            "name": APP_NAME,
            "version": VERSION,
            "mode": "read-only",
            "factions": self.planner.list_factions(),
            "units": self.counter_matrix.list_units(),
            "unit_costs": self.costs.list_unit_costs(),
            "defaults": {
                "faction": DEFAULT_FACTION,
                "unit_counts": dict(DEFAULT_COMPOSITION),
            },
        }

    def compose(self, faction: str = DEFAULT_FACTION, units: object = None) -> dict:
        source = dict(DEFAULT_COMPOSITION) if units is None else units
        return self.planner.compose(faction, source).to_dict()

    def cost(self, composition: object = None) -> dict:
        source = dict(DEFAULT_COMPOSITION) if composition is None else composition
        return self.costs.calculate_cost(source).to_dict()

    def counter(self, unit_type: str = DEFAULT_UNIT_TYPE) -> dict:
        return self.counter_matrix.get_counters(unit_type).to_dict()

    def counters(self) -> list[dict]:
        return [info.to_dict() for info in self.counter_matrix.get_matrix()]

    def list_commanders(self) -> list[dict]:
        return [commander.to_dict() for commander in self.commanders.get_commanders()]

    def dispatch(self, method: str, params: dict | None) -> Any:
        params = params or {}
        if not isinstance(params, dict):
            raise ValueError("params must be an object")
        if method == "describe":
            return self.describe()
        if method == "compose":
            return self.compose(
                params.get("faction", DEFAULT_FACTION),
                params.get("units"),
            )
        if method == "cost":
            return self.cost(params.get("composition"))
        if method == "counter":
            return self.counter(params.get("unit_type", DEFAULT_UNIT_TYPE))
        if method == "counters":
            return self.counters()
        if method == "commanders":
            return self.list_commanders()
        raise UnknownMethodError(f"Unknown method: {method}")


class StdioServer:
    """Serves backend methods over newline-delimited JSON on stdin/stdout."""

    def __init__(self, stdin=None, stdout=None) -> None:
        self._stdin = stdin or sys.stdin
        self._stdout = stdout or sys.stdout
        self._write_lock = threading.Lock()
        self.backend = Backend()

    def _write(self, payload: dict) -> None:
        line = json.dumps(payload, ensure_ascii=False)
        with self._write_lock:
            self._stdout.write(line + "\n")
            self._stdout.flush()

    def _write_error(self, request_id: Any, code: str, message: str) -> None:
        self._write({"id": request_id, "ok": False, "error": {"code": code, "message": message}})

    def handle_line(self, line: str) -> None:
        line = line.strip()
        if not line:
            return
        try:
            request = json.loads(line)
        except json.JSONDecodeError as exc:
            self._write_error(None, "parse_error", str(exc))
            return
        if not isinstance(request, dict):
            self._write_error(None, "bad_request", "request must be a JSON object")
            return

        request_id = request.get("id")
        method = request.get("method")
        params = request.get("params")
        if not isinstance(method, str):
            self._write_error(request_id, "bad_request", "method must be a string")
            return

        try:
            result = self.backend.dispatch(method, params)
            self._write({"id": request_id, "ok": True, "result": result})
        except UnknownMethodError as exc:
            self._write_error(request_id, "unknown_method", str(exc))
        except ValueError as exc:
            self._write_error(request_id, "bad_request", str(exc))
        except Exception as exc:  # defensive: never crash the request loop
            self._write_error(request_id, "internal_error", str(exc))

    def serve_forever(self) -> int:
        for line in self._stdin:
            self.handle_line(line)
        return 0


def _force_utf8_streams() -> None:
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8")
            except (ValueError, OSError):
                pass


def _parse_unit_args(values: list[str]) -> dict[str, int]:
    units: dict[str, int] = {}
    for raw in values:
        name, separator, count_text = raw.partition("=")
        if not separator or not name.strip():
            raise SystemExit(f"--unit expects UNIT=COUNT, got: {raw}")
        try:
            count = int(count_text.strip())
        except ValueError:
            raise SystemExit(f"--unit count must be a whole number, got: {raw}")
        units[name.strip()] = count
    return units


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="poe2-army-backend",
        description=f"{APP_NAME} backend (read-only planner)",
    )
    parser.add_argument("--version", action="version", version=f"{APP_NAME} {VERSION}")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("serve", help="run the JSON-lines stdio server (default)")
    sub.add_parser("describe", help="print factions, units, costs, and defaults as JSON")

    compose_cmd = sub.add_parser("compose", help="compose an army and show weaknesses and counters")
    compose_cmd.add_argument("--faction", choices=tuple(FACTIONS), default=DEFAULT_FACTION)
    compose_cmd.add_argument(
        "--unit",
        action="append",
        default=[],
        metavar="UNIT=COUNT",
        help="unit count, repeatable (defaults to the sample composition when omitted)",
    )

    cost_cmd = sub.add_parser("cost", help="calculate recruit and keep costs for a composition")
    cost_cmd.add_argument(
        "--unit",
        action="append",
        default=[],
        metavar="UNIT=COUNT",
        help="unit count, repeatable (defaults to the sample composition when omitted)",
    )

    counter_cmd = sub.add_parser("counter", help="print strengths and weaknesses for one unit type")
    counter_cmd.add_argument("--unit-type", choices=UNIT_TYPES, default=DEFAULT_UNIT_TYPE)

    sub.add_parser("counters", help="print the full counter matrix as JSON")
    sub.add_parser("commanders", help="print the commander roster as JSON")

    return parser


def main(argv: list[str] | None = None) -> int:
    _force_utf8_streams()
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command in (None, "serve"):
        return StdioServer().serve_forever()

    backend = Backend()
    if args.command == "describe":
        print(json.dumps(backend.describe(), ensure_ascii=False, indent=2))
        return 0
    if args.command == "compose":
        units = _parse_unit_args(args.unit) if args.unit else dict(DEFAULT_COMPOSITION)
        print(json.dumps(backend.compose(args.faction, units), ensure_ascii=False, indent=2))
        return 0
    if args.command == "cost":
        units = _parse_unit_args(args.unit) if args.unit else dict(DEFAULT_COMPOSITION)
        print(json.dumps(backend.cost(units), ensure_ascii=False, indent=2))
        return 0
    if args.command == "counter":
        print(json.dumps(backend.counter(args.unit_type), ensure_ascii=False, indent=2))
        return 0
    if args.command == "counters":
        print(json.dumps(backend.counters(), ensure_ascii=False, indent=2))
        return 0
    if args.command == "commanders":
        print(json.dumps(backend.list_commanders(), ensure_ascii=False, indent=2))
        return 0
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
