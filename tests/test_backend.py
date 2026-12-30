"""Tests for the JSON-lines stdio server, dispatcher, and CLI in backend.main."""

import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from backend.main import Backend, StdioServer, _parse_unit_args, main  # noqa: E402


class StdioServerTests(unittest.TestCase):
    def _run(self, requests):
        stdin = io.StringIO("".join(json.dumps(request) + "\n" for request in requests))
        stdout = io.StringIO()
        server = StdioServer(stdin=stdin, stdout=stdout)
        code = server.serve_forever()
        self.assertEqual(code, 0)
        return [json.loads(line) for line in stdout.getvalue().splitlines() if line.strip()]

    def test_describe_returns_options_and_defaults(self):
        lines = self._run([{"id": 1, "method": "describe", "params": {}}])
        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0]["id"], 1)
        self.assertTrue(lines[0]["ok"])
        result = lines[0]["result"]
        self.assertEqual(result["name"], "PoE 2 Conquerors Army Builder")
        self.assertEqual(result["version"], "1.0.0")
        self.assertEqual(result["mode"], "read-only")
        self.assertEqual([row["key"] for row in result["factions"]], ["karui", "eternal_empire", "maraketh"])
        self.assertEqual(
            result["units"],
            ["Raiders", "Archers", "Mystics", "Phalanx", "Cavalry", "Siege Engines"],
        )
        self.assertEqual(len(result["unit_costs"]), 6)
        self.assertEqual(result["defaults"]["faction"], "karui")
        self.assertEqual(
            result["defaults"]["unit_counts"],
            {"Raiders": 4, "Archers": 2, "Mystics": 1, "Phalanx": 3, "Cavalry": 1, "Siege Engines": 1},
        )

    def test_compose_roundtrip(self):
        lines = self._run(
            [
                {
                    "id": 2,
                    "method": "compose",
                    "params": {"faction": "karui", "units": {"Raiders": 4, "Archers": 2}},
                }
            ]
        )
        result = lines[0]["result"]
        self.assertEqual(result["composition"], {"Raiders": 4, "Archers": 2})
        self.assertEqual(result["weaknesses"], ["Raiders", "Cavalry", "Siege Engines"])
        self.assertEqual(result["counters"], ["Archers", "Mystics", "Phalanx"])
        self.assertEqual(result["total_units"], 6)
        self.assertEqual(result["faction_label"], "Karui Warband")

    def test_compose_defaults_when_params_missing(self):
        lines = self._run([{"id": 3, "method": "compose", "params": {}}])
        result = lines[0]["result"]
        self.assertEqual(result["total_units"], 12)
        self.assertEqual(result["faction"], "karui")

    def test_cost_roundtrip(self):
        lines = self._run(
            [
                {
                    "id": 4,
                    "method": "cost",
                    "params": {"composition": {"Raiders": 4, "Archers": 2}},
                }
            ]
        )
        result = lines[0]["result"]
        self.assertEqual(result["gold"], 840)
        self.assertEqual(result["supplies"], 26)
        self.assertEqual(result["keep_total"], 102)
        self.assertEqual(result["total_units"], 6)

    def test_cost_defaults_when_params_missing(self):
        lines = self._run([{"id": 5, "method": "cost", "params": {}}])
        result = lines[0]["result"]
        self.assertEqual(result["gold"], 2260)
        self.assertEqual(result["supplies"], 77)
        self.assertEqual(result["keep_total"], 286)

    def test_counter_roundtrip(self):
        lines = self._run([{"id": 6, "method": "counter", "params": {"unit_type": "Mystics"}}])
        result = lines[0]["result"]
        self.assertEqual(result["strong_against"], ["Phalanx", "Cavalry"])
        self.assertEqual(result["weak_against"], ["Raiders", "Archers"])
        self.assertEqual(result["unit_type"], "Mystics")

    def test_counters_roundtrip(self):
        lines = self._run([{"id": 7, "method": "counters", "params": {}}])
        rows = lines[0]["result"]
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows[0]["unit_type"], "Raiders")
        self.assertEqual(rows[-1]["unit_type"], "Siege Engines")

    def test_commanders_roundtrip(self):
        lines = self._run([{"id": 8, "method": "commanders", "params": {}}])
        rows = lines[0]["result"]
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows[0]["name"], "Raki the Bloodbound")
        self.assertEqual(len(rows[0]["bonuses"]), 2)
        self.assertEqual(len(rows[0]["atlas_maps"]), 2)

    def test_unknown_method_returns_error(self):
        lines = self._run([{"id": 9, "method": "does.not.exist", "params": {}}])
        self.assertFalse(lines[0]["ok"])
        self.assertEqual(lines[0]["error"]["code"], "unknown_method")

    def test_bad_request_returns_error(self):
        lines = self._run(
            [{"id": 10, "method": "compose", "params": {"faction": "unknown", "units": {}}}]
        )
        self.assertFalse(lines[0]["ok"])
        self.assertEqual(lines[0]["error"]["code"], "bad_request")

    def test_bad_counts_return_error(self):
        lines = self._run(
            [{"id": 11, "method": "cost", "params": {"composition": {"Raiders": -1}}}]
        )
        self.assertFalse(lines[0]["ok"])
        self.assertEqual(lines[0]["error"]["code"], "bad_request")

    def test_non_object_params_return_error(self):
        lines = self._run([{"id": 12, "method": "compose", "params": ["Raiders", 4]}])
        self.assertFalse(lines[0]["ok"])
        self.assertEqual(lines[0]["error"]["code"], "bad_request")

    def test_method_must_be_string(self):
        lines = self._run([{"id": 13, "method": 5, "params": {}}])
        self.assertFalse(lines[0]["ok"])
        self.assertEqual(lines[0]["error"]["code"], "bad_request")

    def test_non_object_request_returns_error(self):
        stdin = io.StringIO("[1, 2, 3]\n")
        stdout = io.StringIO()
        StdioServer(stdin=stdin, stdout=stdout).serve_forever()
        line = json.loads(stdout.getvalue().strip())
        self.assertFalse(line["ok"])
        self.assertEqual(line["error"]["code"], "bad_request")

    def test_invalid_json_returns_parse_error(self):
        stdin = io.StringIO("not json at all\n")
        stdout = io.StringIO()
        server = StdioServer(stdin=stdin, stdout=stdout)
        server.serve_forever()
        line = json.loads(stdout.getvalue().strip())
        self.assertEqual(line["error"]["code"], "parse_error")

    def test_blank_lines_are_ignored_and_loop_continues(self):
        stdin = io.StringIO("\nnot json\n" + json.dumps({"id": 14, "method": "counter", "params": {}}) + "\n")
        stdout = io.StringIO()
        StdioServer(stdin=stdin, stdout=stdout).serve_forever()
        lines = [json.loads(line) for line in stdout.getvalue().splitlines() if line.strip()]
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0]["error"]["code"], "parse_error")
        self.assertTrue(lines[1]["ok"])
        self.assertEqual(lines[1]["result"]["unit_type"], "Raiders")


class BackendTests(unittest.TestCase):
    def test_dispatch_describe(self):
        backend = Backend()
        result = backend.dispatch("describe", {})
        self.assertEqual(result["mode"], "read-only")

    def test_dispatch_compose(self):
        backend = Backend()
        result = backend.dispatch(
            "compose", {"faction": "karui", "units": {"Raiders": 4, "Archers": 2}}
        )
        self.assertEqual(result["total_units"], 6)
        self.assertEqual(result["weaknesses"], ["Raiders", "Cavalry", "Siege Engines"])
        self.assertEqual(result["counters"], ["Archers", "Mystics", "Phalanx"])

    def test_dispatch_compose_none_params(self):
        backend = Backend()
        result = backend.dispatch("compose", None)
        self.assertEqual(result["total_units"], 12)

    def test_dispatch_cost(self):
        backend = Backend()
        result = backend.dispatch("cost", {"composition": {"Phalanx": 3}})
        self.assertEqual(result["gold"], 540)
        self.assertEqual(result["supplies"], 18)
        self.assertEqual(result["keep_total"], 66)

    def test_dispatch_counter(self):
        backend = Backend()
        result = backend.dispatch("counter", {"unit_type": "Cavalry"})
        self.assertEqual(result["strong_against"], ["Siege Engines", "Raiders"])
        self.assertEqual(result["weak_against"], ["Mystics", "Phalanx"])

    def test_dispatch_counters(self):
        backend = Backend()
        rows = backend.dispatch("counters", None)
        self.assertEqual(len(rows), 6)

    def test_dispatch_commanders(self):
        backend = Backend()
        rows = backend.dispatch("commanders", None)
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows[2]["name"], "Prefect Valerius")

    def test_dispatch_rejects_unknown_faction(self):
        backend = Backend()
        with self.assertRaises(ValueError):
            backend.dispatch("compose", {"faction": "unknown", "units": {}})

    def test_dispatch_rejects_unknown_unit(self):
        backend = Backend()
        with self.assertRaises(ValueError):
            backend.dispatch("counter", {"unit_type": "Dragons"})


class CliTests(unittest.TestCase):
    def _run_cli(self, argv):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = main(argv)
        return code, json.loads(buffer.getvalue())

    def test_parse_unit_args(self):
        units = _parse_unit_args(["Raiders=4", "Siege Engines=1"])
        self.assertEqual(units, {"Raiders": 4, "Siege Engines": 1})

    def test_parse_unit_args_rejects_bad_format(self):
        with self.assertRaises(SystemExit):
            _parse_unit_args(["Raiders"])
        with self.assertRaises(SystemExit):
            _parse_unit_args(["Raiders=abc"])

    def test_cli_describe(self):
        code, payload = self._run_cli(["describe"])
        self.assertEqual(code, 0)
        self.assertEqual(payload["mode"], "read-only")

    def test_cli_compose(self):
        code, payload = self._run_cli(
            ["compose", "--faction", "karui", "--unit", "Raiders=4", "--unit", "Archers=2"]
        )
        self.assertEqual(code, 0)
        self.assertEqual(payload["total_units"], 6)
        self.assertEqual(payload["weaknesses"], ["Raiders", "Cavalry", "Siege Engines"])

    def test_cli_compose_defaults(self):
        code, payload = self._run_cli(["compose"])
        self.assertEqual(code, 0)
        self.assertEqual(payload["total_units"], 12)
        self.assertEqual(payload["faction"], "karui")

    def test_cli_cost(self):
        code, payload = self._run_cli(["cost", "--unit", "Raiders=4", "--unit", "Archers=2"])
        self.assertEqual(code, 0)
        self.assertEqual(payload["gold"], 840)
        self.assertEqual(payload["supplies"], 26)
        self.assertEqual(payload["keep_total"], 102)

    def test_cli_counter(self):
        code, payload = self._run_cli(["counter", "--unit-type", "Mystics"])
        self.assertEqual(code, 0)
        self.assertEqual(payload["strong_against"], ["Phalanx", "Cavalry"])
        self.assertEqual(payload["weak_against"], ["Raiders", "Archers"])

    def test_cli_counters(self):
        code, payload = self._run_cli(["counters"])
        self.assertEqual(code, 0)
        self.assertEqual(len(payload), 6)

    def test_cli_commanders(self):
        code, payload = self._run_cli(["commanders"])
        self.assertEqual(code, 0)
        self.assertEqual(len(payload), 6)


if __name__ == "__main__":
    unittest.main()
