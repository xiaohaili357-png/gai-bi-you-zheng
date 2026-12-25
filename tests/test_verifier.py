from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from gbyz.contract import ContractError, load_contract, validate_contract  # noqa: E402
from gbyz.errors import SnapshotFormatError  # noqa: E402
from gbyz.snapshot import (  # noqa: E402
    load_snapshot,
    normalize_netlist_response,
    read_json,
)
from gbyz.verify import verify_snapshots  # noqa: E402

PROBES = ROOT / "gate0" / "probes"
CONTRACT = ROOT / "examples" / "contracts" / "gate0-ac01.json"


def _before():
    return load_snapshot(PROBES / "netlist-v1-before.json")


def _after():
    return load_snapshot(PROBES / "netlist-v1-after.json")


def _contract():
    return json.loads(CONTRACT.read_text(encoding="utf-8"))


def _reversed_dicts(value):
    if isinstance(value, dict):
        return {k: _reversed_dicts(v) for k, v in reversed(list(value.items()))}
    if isinstance(value, list):
        return [_reversed_dicts(v) for v in value]
    return value


class Gate0AcceptanceTests(unittest.TestCase):
    def test_ac01_real_change_passes_and_names_only_expected_diff(self):
        result = verify_snapshots(_before(), _after(), _contract())
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(result["exit_code"], 0)
        self.assertEqual(result["summary"]["violations"], 0)
        self.assertEqual(result["summary"]["missing_evidence"], 0)
        self.assertEqual(result["targets"][0]["status"], "PASS")
        self.assertEqual(result["targets"][0]["before"], "10k")
        self.assertEqual(result["targets"][0]["after"], "20k")
        self.assertEqual(len(result["constraints"]), 1)
        self.assertEqual(result["constraints"][0]["status"], "PASS")
        self.assertAlmostEqual(result["constraints"][0]["value"], 4.0)
        self.assertEqual(
            result["diff"]["changed"],
            [
                {
                    "path": "components.R1.props.Name",
                    "before": "10k",
                    "after": "20k",
                }
            ],
        )
        self.assertEqual(result["diff"]["unexpected"], [])
        self.assertEqual(result["diff"]["net_membership_changes"], [])

    def test_ac01_reopened_snapshot_also_passes(self):
        reopened = load_snapshot(PROBES / "reopen-netlist-v1-after.json")
        result = verify_snapshots(_before(), reopened, _contract())
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(result["diff"]["changed"][0]["path"], "components.R1.props.Name")

    def test_ac02_wire_merge_fails_and_names_affected_nets(self):
        after = copy.deepcopy(_after())
        # Simulate a wrong wire/edit merging R2's ground pin into DIV_MID.
        after["components"]["R2"]["pins"]["2"]["net"] = "DIV_MID"
        result = verify_snapshots(_before(), after, _contract())
        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(result["exit_code"], 1)
        self.assertEqual(result["targets"][0]["status"], "PASS")  # target alone passed
        self.assertEqual(result["constraints"][0]["status"], "PASS")
        self.assertIn(
            "components.R2.pins.2.net",
            [item["path"] for item in result["diff"]["unexpected"]],
        )
        nets = {item["net"]: item for item in result["diff"]["net_membership_changes"]}
        self.assertIn("R2.2", nets["DIV_MID"]["added"])
        self.assertIn("R2.2", nets["GND"]["removed"])
        self.assertTrue(
            any(v["code"] == "net_membership_changed" for v in result["violations"])
        )

    def test_ac03_ok_receipt_but_unchanged_value_fails(self):
        contract = copy.deepcopy(_contract())
        # Keep constraint generous so that this test isolates the missing target
        # change, not an expected Vout consequence.
        contract["constraints"][0]["range"] = ["0 V", "20 V"]
        result = verify_snapshots(_before(), copy.deepcopy(_before()), contract)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(result["exit_code"], 1)
        self.assertEqual(result["targets"][0]["status"], "FAIL")
        self.assertEqual(
            [v["code"] for v in result["violations"]], ["target_not_met"]
        )
        self.assertEqual(result["constraints"][0]["status"], "PASS")
        self.assertEqual(result["diff"]["changed"], [])

    def test_ac04_missing_target_field_is_unverified_not_pass(self):
        after = copy.deepcopy(_after())
        del after["components"]["R1"]["props"]["Name"]
        result = verify_snapshots(_before(), after, _contract())
        self.assertEqual(result["verdict"], "UNVERIFIED")
        self.assertEqual(result["exit_code"], 2)
        self.assertEqual(result["violations"], [])
        self.assertEqual(result["targets"][0]["status"], "UNVERIFIED")
        self.assertGreater(result["summary"]["missing_evidence"], 0)
        self.assertTrue(
            any(item["path"] == "components.R1.props.Name" for item in result["missing_evidence"])
        )

    def test_ac04_unknown_or_bad_unit_is_unverified_not_pass(self):
        contract = copy.deepcopy(_contract())
        contract["constraints"][0]["inputs"]["vin"] = "12 furlongs"
        result = verify_snapshots(_before(), _after(), contract)
        self.assertEqual(result["verdict"], "UNVERIFIED")
        self.assertEqual(result["targets"][0]["status"], "PASS")
        self.assertEqual(result["constraints"][0]["status"], "UNVERIFIED")
        self.assertEqual(result["violations"], [])
        self.assertTrue(
            any("inputs.vin" in item["path"] for item in result["missing_evidence"])
        )

    def test_ac04_timeout_style_ok_false_response_is_unverified(self):
        unavailable = normalize_netlist_response({"ok": False, "logs": "read timed out"})
        self.assertEqual(unavailable["components"], {})
        self.assertEqual(unavailable["gaps"][0]["path"], "$response.ok")
        result = verify_snapshots(_before(), unavailable, _contract())
        self.assertEqual(result["verdict"], "UNVERIFIED")
        self.assertEqual(result["exit_code"], 2)
        self.assertEqual(result["violations"], [])
        self.assertEqual(result["targets"][0]["status"], "UNVERIFIED")

    def test_ac04_timeout_without_logs_keeps_cli_error_code(self):
        response = {
            "ok": False,
            "error": {
                "code": "REQUEST_TIMEOUT",
                "message": "request 'invoke' timed out after 300ms",
            },
        }
        unavailable = normalize_netlist_response(response)
        self.assertEqual(unavailable["components"], {})
        self.assertEqual(unavailable["gaps"][0]["path"], "$response.ok")
        self.assertIn("REQUEST_TIMEOUT", unavailable["gaps"][0]["message"])
        result = verify_snapshots(_before(), unavailable, _contract())
        self.assertEqual(result["verdict"], "UNVERIFIED")
        self.assertEqual(result["exit_code"], 2)
        self.assertEqual(result["violations"], [])

    def test_ac05_target_met_but_constraint_fails(self):
        contract = copy.deepcopy(_contract())
        contract["constraints"][0]["range"] = ["4.5 V", "5.5 V"]
        result = verify_snapshots(_before(), _after(), contract)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(result["exit_code"], 1)
        self.assertEqual(result["targets"][0]["status"], "PASS")
        self.assertEqual(result["constraints"][0]["status"], "FAIL")
        self.assertAlmostEqual(result["constraints"][0]["value"], 4.0)
        self.assertEqual(
            [v["code"] for v in result["violations"]], ["constraint_failed"]
        )
        self.assertEqual(result["diff"]["unexpected"], [])

    def test_ac06_repeated_and_reordered_inputs_give_identical_result(self):
        baseline = verify_snapshots(_before(), _after(), _contract())
        reordered = verify_snapshots(
            _reversed_dicts(_before()), _reversed_dicts(_after()), _contract()
        )
        again = verify_snapshots(_before(), _after(), _contract())
        encode = lambda x: json.dumps(x, ensure_ascii=False, sort_keys=True)
        self.assertEqual(encode(baseline), encode(reordered))
        self.assertEqual(encode(baseline), encode(again))
        self.assertEqual(baseline["verdict"], "PASS")

    def test_snapshot_normalization_removes_volatile_page_fields(self):
        before = _before()
        after = _after()
        self.assertEqual(before["gaps"], [])
        self.assertEqual(after["gaps"], [])
        self.assertEqual(sorted(before["components"]), ["R1", "R2", "TP1"])
        self.assertEqual(before["components"]["R1"]["props"]["Name"], "10k")
        self.assertEqual(after["components"]["R1"]["props"]["Name"], "20k")
        self.assertEqual(
            before["components"]["R2"]["pins"],
            {"1": {"name": "1", "net": "DIV_MID"}, "2": {"name": "2", "net": "GND"}},
        )
        self.assertNotIn("pages", before)
        self.assertNotIn("info", before)


class ContractGuardTests(unittest.TestCase):
    def test_schema_is_checked(self):
        bad = _contract()
        bad["schema"] = "other"
        with self.assertRaises(ContractError):
            validate_contract(bad)

    def test_expression_calls_and_attribute_access_are_rejected(self):
        for expr in ("__import__('os').system('x')", "R1.real + 1", "(lambda: 1)()"):
            bad = _contract()
            bad["constraints"][0]["expr"] = expr
            with self.assertRaises(ContractError):
                validate_contract(bad)

    def test_bad_range_raises_contract_error(self):
        bad = _contract()
        bad["constraints"][0]["range"] = ["5 V", "3 V"]
        with self.assertRaises(ContractError):
            validate_contract(bad)

    def test_invalid_json_raises_snapshot_format_error(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "bad.json"
            path.write_text("{not json", encoding="utf-8")
            with self.assertRaises(SnapshotFormatError):
                load_snapshot(path)


class CliExitCodeTests(unittest.TestCase):
    def _run(self, args):
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "src")
        env["PYTHONIOENCODING"] = "utf-8"
        return subprocess.run(
            [sys.executable, "-X", "utf8", "-m", "gbyz", *args],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def test_cli_pass_fail_unverified_exit_codes(self):
        pass_run = self._run(
            [
                "verify",
                "--before",
                str(PROBES / "netlist-v1-before.json"),
                "--after",
                str(PROBES / "netlist-v1-after.json"),
                "--contract",
                str(CONTRACT),
                "--format",
                "json",
            ]
        )
        self.assertEqual(pass_run.returncode, 0, pass_run.stderr)
        self.assertEqual(json.loads(pass_run.stdout)["verdict"], "PASS")

        with tempfile.TemporaryDirectory() as td:
            temp = Path(td)
            fail_contract = _contract()
            fail_contract["constraints"][0]["range"] = ["4.5 V", "5.5 V"]
            fail_path = temp / "fail-contract.json"
            fail_path.write_text(json.dumps(fail_contract), encoding="utf-8")
            fail_run = self._run(
                [
                    "verify",
                    "--before",
                    str(PROBES / "netlist-v1-before.json"),
                    "--after",
                    str(PROBES / "netlist-v1-after.json"),
                    "--contract",
                    str(fail_path),
                ]
            )
            self.assertEqual(fail_run.returncode, 1, fail_run.stderr)
            self.assertIn("FAIL", fail_run.stdout)

            missing = _after()
            del missing["components"]["R1"]["props"]["Name"]
            missing_path = temp / "missing-name.snapshot.json"
            missing_path.write_text(json.dumps(missing), encoding="utf-8")
            unverified_run = self._run(
                [
                    "verify",
                    "--before",
                    str(PROBES / "netlist-v1-before.json"),
                    "--after",
                    str(missing_path),
                    "--contract",
                    str(CONTRACT),
                ]
            )
            self.assertEqual(unverified_run.returncode, 2, unverified_run.stderr)
            self.assertIn("UNVERIFIED", unverified_run.stdout)

            bad_run = self._run(
                [
                    "verify",
                    "--before",
                    str(PROBES / "netlist-v1-before.json"),
                    "--after",
                    str(PROBES / "netlist-v1-after.json"),
                    "--contract",
                    str(missing_path),
                ]
            )
            self.assertEqual(bad_run.returncode, 3, bad_run.stderr)
            self.assertIn("ERROR", bad_run.stderr)

    def test_cli_normalize_is_reusable_snapshot(self):
        with tempfile.TemporaryDirectory() as td:
            out_path = Path(td) / "snapshot.json"
            run = self._run(
                [
                    "normalize",
                    "--response",
                    str(PROBES / "netlist-v1-before.json"),
                    "--out",
                    str(out_path),
                ]
            )
            self.assertEqual(run.returncode, 0, run.stderr)
            snap = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertEqual(snap["schema"], "gbyz.snapshot.v0")
            self.assertEqual(list(snap["components"]), ["R1", "R2", "TP1"])
            self.assertEqual(snap["gaps"], [])


if __name__ == "__main__":
    unittest.main()
