from __future__ import annotations

import copy
import hashlib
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
    add_wire_evidence,
    load_snapshot,
    normalize_netlist_response,
    normalize_wire_response,
    read_json,
)
from gbyz.verify import verify_snapshots  # noqa: E402

PROBES = ROOT / "gate0" / "probes"
W1_PROBES = ROOT / "gate0" / "w1_probes"
W4_SNAPSHOTS = ROOT / "gate0" / "w4_probes" / "snapshots"
CONTRACT = ROOT / "examples" / "contracts" / "gate0-ac01.json"


def _before():
    return load_snapshot(W4_SNAPSHOTS / "before.snapshot.json")


def _after():
    return load_snapshot(W4_SNAPSHOTS / "after.snapshot.json")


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
        reopened = load_snapshot(W4_SNAPSHOTS / "after-reopened.snapshot.json")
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


class WireAwareSnapshotTests(unittest.TestCase):
    def test_extra_wire_only_is_rejected_even_when_pin_nets_are_unchanged(self):
        before = load_snapshot(W4_SNAPSHOTS / "before.snapshot.json")
        after = load_snapshot(W4_SNAPSHOTS / "extra-wire-after.snapshot.json")
        result = verify_snapshots(before, after, _contract())
        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(result["exit_code"], 1)
        self.assertEqual(result["targets"][0]["status"], "PASS")
        self.assertEqual(result["constraints"][0]["status"], "PASS")
        self.assertEqual(result["summary"]["missing_evidence"], 0)
        self.assertEqual(result["summary"]["unexpected_changes"], 2)
        self.assertEqual(result["summary"]["violations"], 2)
        paths = [item["path"] for item in result["diff"]["unexpected"]]
        self.assertEqual(
            paths,
            [
                "wires.3b0e0350e63d3d4c.net",
                "wires.3b0e0350e63d3d4c.points",
            ],
        )
        self.assertEqual(
            [item["path"] for item in result["diff"]["wire_changes"]], paths
        )
        self.assertTrue(all(v["code"] == "unexpected_change" for v in result["violations"]))

    def test_missing_wire_evidence_is_unverified_not_pass(self):
        before = _before()
        del before["wires"]
        result = verify_snapshots(before, _after(), _contract())
        self.assertEqual(result["verdict"], "UNVERIFIED")
        self.assertEqual(result["exit_code"], 2)
        self.assertEqual(result["violations"], [])
        self.assertTrue(
            any(
                item["side"] == "before" and item["path"] == "$wires"
                for item in result["missing_evidence"]
            )
        )

    def test_failed_wire_api_read_is_recorded_as_gap(self):
        snapshot = add_wire_evidence(
            _after(), {"ok": False, "error": {"code": "REQUEST_TIMEOUT", "message": "x"}}
        )
        self.assertEqual(snapshot["wires"], [])
        self.assertTrue(any(g["path"] == "$wires.ok" for g in snapshot["gaps"]))
        result = verify_snapshots(_before(), snapshot, _contract())
        self.assertEqual(result["verdict"], "UNVERIFIED")
        self.assertEqual(result["exit_code"], 2)
        self.assertEqual(result["violations"], [])
        self.assertTrue(
            any(
                item["side"] == "after" and item["path"] == "$wires.ok"
                for item in result["missing_evidence"]
            )
        )

    def test_wire_normalization_sorts_ids_and_drops_only_adjacent_duplicate_points(self):
        payload = {
            "ok": True,
            "value": [
                {"id": "b", "net": "GND", "line": [0, 0, 0, 0, 10, 0]},
                {"id": "a", "net": None, "line": [1, 2, 3, 4]},
            ],
        }
        wires = normalize_wire_response(payload)
        self.assertEqual([w["id"] for w in wires], ["a", "b"])
        self.assertEqual(wires[0]["net"], "")
        self.assertEqual(wires[0]["points"], [[1, 2], [3, 4]])
        self.assertEqual(wires[1]["points"], [[0, 0], [10, 0]])
        payload["value"].reverse()
        self.assertEqual(normalize_wire_response(payload), wires)

    def test_malformed_wire_points_raise_snapshot_format_error(self):
        with self.assertRaises(SnapshotFormatError):
            normalize_wire_response(
                {"ok": True, "value": [{"id": "w", "net": "", "line": [0, 0, 10]}]}
            )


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

    def test_unknown_fields_are_rejected_at_every_level(self):
        bad = _contract()
        bad["constrains"] = []
        with self.assertRaisesRegex(ContractError, r"未知字段.*constrains"):
            validate_contract(bad)

        bad = _contract()
        bad["targets"][0]["ref_typo"] = "R1"
        with self.assertRaisesRegex(ContractError, r"targets\[0\].*未知字段.*ref_typo"):
            validate_contract(bad)

        bad = _contract()
        bad["constraints"][0]["range_typo"] = ["0 V", "20 V"]
        with self.assertRaisesRegex(ContractError, r"constraints\[0\].*未知字段.*range_typo"):
            validate_contract(bad)

    def test_constraints_key_must_be_explicit_even_when_empty(self):
        missing = _contract()
        del missing["constraints"]
        with self.assertRaisesRegex(ContractError, "缺少 constraints"):
            validate_contract(missing)
        explicit_empty = _contract()
        explicit_empty["constraints"] = []
        self.assertEqual(validate_contract(explicit_empty)["constraints"], [])

    def test_description_must_be_text(self):
        bad = _contract()
        bad["description"] = ["not", "text"]
        with self.assertRaisesRegex(ContractError, "description 必须是字符串"):
            validate_contract(bad)
        bad = _contract()
        bad["constraints"][0]["description"] = 12
        with self.assertRaisesRegex(ContractError, r"constraints\[0\]\.description"):
            validate_contract(bad)

    def test_invalid_json_raises_snapshot_format_error(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "bad.json"
            path.write_text("{not json", encoding="utf-8")
            with self.assertRaises(SnapshotFormatError):
                load_snapshot(path)

    def test_non_real_power_is_unverified_gap_not_internal_error(self):
        contract = _contract()
        contract["constraints"][0]["expr"] = "vin ** 0.5"
        contract["constraints"][0]["inputs"] = {"vin": "-1 V"}
        result = verify_snapshots(_before(), _after(), contract)
        self.assertEqual(result["verdict"], "UNVERIFIED")
        self.assertEqual(result["exit_code"], 2)
        self.assertEqual(result["violations"], [])
        self.assertEqual(result["constraints"][0]["status"], "UNVERIFIED")
        self.assertIn("约束无法计算", result["constraints"][0]["message"])
        self.assertTrue(
            any(item["path"].endswith(".evaluation") for item in result["missing_evidence"])
        )

    def test_non_negative_fractional_power_still_evaluates(self):
        contract = _contract()
        contract["constraints"][0]["expr"] = "vin ** 0.5"
        contract["constraints"][0]["inputs"] = {"vin": "4 V"}
        contract["constraints"][0]["range"] = ["2 V", "2 V"]
        result = verify_snapshots(_before(), _after(), contract)
        self.assertEqual(result["verdict"], "PASS")
        self.assertEqual(result["constraints"][0]["status"], "PASS")
        self.assertAlmostEqual(result["constraints"][0]["value"], 2.0)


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
                str(W4_SNAPSHOTS / "before.snapshot.json"),
                "--after",
                str(W4_SNAPSHOTS / "after.snapshot.json"),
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
                    str(W4_SNAPSHOTS / "before.snapshot.json"),
                    "--after",
                    str(W4_SNAPSHOTS / "after.snapshot.json"),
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
                    str(W4_SNAPSHOTS / "before.snapshot.json"),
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
                    str(W4_SNAPSHOTS / "before.snapshot.json"),
                    "--after",
                    str(W4_SNAPSHOTS / "after.snapshot.json"),
                    "--contract",
                    str(missing_path),
                ]
            )
            self.assertEqual(bad_run.returncode, 3, bad_run.stderr)
            self.assertIn("ERROR", bad_run.stderr)

    def test_cli_non_real_power_is_unverified_not_internal_error(self):
        with tempfile.TemporaryDirectory() as td:
            bad = _contract()
            bad["constraints"][0]["expr"] = "vin ** 0.5"
            bad["constraints"][0]["inputs"] = {"vin": "-1 V"}
            path = Path(td) / "non-real-power.json"
            path.write_text(json.dumps(bad), encoding="utf-8")
            run = self._run(
                [
                    "verify",
                    "--before",
                    str(W4_SNAPSHOTS / "before.snapshot.json"),
                    "--after",
                    str(W4_SNAPSHOTS / "after.snapshot.json"),
                    "--contract",
                    str(path),
                    "--format",
                    "json",
                ]
            )
            self.assertEqual(run.returncode, 2, run.stderr)
            data = json.loads(run.stdout)
            self.assertEqual(data["verdict"], "UNVERIFIED")
            self.assertEqual(data["constraints"][0]["status"], "UNVERIFIED")
            self.assertNotIn("error", data)
            self.assertEqual(run.stderr, "")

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

    def test_cli_normalize_with_wires_attaches_real_wire_evidence(self):
        with tempfile.TemporaryDirectory() as td:
            out_path = Path(td) / "snapshot.json"
            run = self._run(
                [
                    "normalize",
                    "--response",
                    str(PROBES / "netlist-v1-before.json"),
                    "--wires",
                    str(ROOT / "gate0" / "w4_probes" / "wires-ac03.json"),
                    "--out",
                    str(out_path),
                ]
            )
            self.assertEqual(run.returncode, 0, run.stderr)
            snap = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertEqual(snap["schema"], "gbyz.snapshot.v0")
            self.assertEqual(len(snap["wires"]), 5)
            self.assertEqual(snap["gaps"], [])

    def test_cli_json_includes_diagnosis_and_file_provenance(self):
        run = self._run(
            [
                "verify",
                "--before", str(W4_SNAPSHOTS / "before.snapshot.json"),
                "--after", str(W4_SNAPSHOTS / "after.snapshot.json"),
                "--contract", str(CONTRACT),
                "--format", "json",
            ]
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        data = json.loads(run.stdout)
        self.assertEqual(data["verdict"], "PASS")  # reporting fields are additive
        self.assertEqual(data["diagnosis"]["schema"], "gbyz.diagnosis.v0")
        self.assertEqual(data["diagnosis"]["basis"], "all_checks_passed")
        self.assertIsNone(data["diagnosis"]["primary"])
        self.assertEqual(data["provenance"]["tool"], "gbyz")
        for name in ("before", "after", "contract"):
            info = data["provenance"]["inputs"][name]
            path = Path(info["path"])
            if not path.is_absolute():
                path = ROOT / path
            raw = path.read_bytes()
            self.assertEqual(info["bytes"], len(raw))
            self.assertEqual(info["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(data["provenance"]["reproduce"]["argv"][0], "gbyz")

    def test_cli_markdown_is_actionable_deterministic_and_records_argv(self):
        args = [
            "verify",
            "--before", str(W4_SNAPSHOTS / "before.snapshot.json"),
            "--after", str(W4_SNAPSHOTS / "merge2-after.snapshot.json"),
            "--contract", str(CONTRACT),
            "--format", "md",
        ]
        with tempfile.TemporaryDirectory() as td:
            p1 = Path(td) / "run1.md"
            p2 = Path(td) / "run2.md"
            r1 = self._run([*args, "--out", str(p1)])
            r2 = self._run([*args, "--out", str(p2)])
            self.assertEqual(r1.returncode, 1, r1.stderr)
            self.assertEqual(r1.stdout, p1.read_text(encoding="utf-8"))
            self.assertEqual(p1.read_bytes(), p2.read_bytes())
            self.assertIn("**判定：FAIL**", r1.stdout)
            self.assertIn("unexpected_change", r1.stdout)
            self.assertIn("net_membership_changed", r1.stdout)
            self.assertIn("## 下一步核对", r1.stdout)
            self.assertIn("SHA-256", r1.stdout)
            self.assertIn("gbyz verify --before", r1.stdout)
            self.assertIn("--format md", r1.stdout)
            # The canonical reproduction command must not contain a temporary --out path.
            self.assertNotIn(str(p1), r1.stdout)

    def test_cli_unverified_diagnosis_keeps_missing_evidence_upfront(self):
        run = self._run(
            [
                "verify",
                "--before", str(W4_SNAPSHOTS / "before.snapshot.json"),
                "--after", str(W1_PROBES / "w1-ac04-timeout.snapshot.json"),
                "--contract", str(CONTRACT),
                "--format", "json",
            ]
        )
        self.assertEqual(run.returncode, 2, run.stderr)
        data = json.loads(run.stdout)
        self.assertEqual(data["verdict"], "UNVERIFIED")
        self.assertEqual(data["diagnosis"]["basis"], "missing_evidence")
        self.assertIsNotNone(data["diagnosis"]["primary"])
        self.assertEqual(data["diagnosis"]["violations_by_code"], {})
        self.assertEqual(data["summary"]["violations"], 0)

    def test_cli_json_errors_are_structured_and_debug_is_opt_in(self):
        with tempfile.TemporaryDirectory() as td:
            bad = Path(td) / "bad-contract.json"
            bad.write_text('{"schema": "not-gbyz"}', encoding="utf-8")
            args = [
                "verify",
                "--before", str(W4_SNAPSHOTS / "before.snapshot.json"),
                "--after", str(W4_SNAPSHOTS / "after.snapshot.json"),
                "--contract", str(bad),
                "--format", "json",
            ]
            run = self._run(args)
            self.assertEqual(run.returncode, 3)
            self.assertEqual(run.stderr, "")
            err = json.loads(run.stdout)
            self.assertEqual(err["schema"], "gbyz.error.v0")
            self.assertFalse(err["ok"])
            self.assertEqual(err["exit_code"], 3)
            self.assertEqual(err["error"]["kind"], "contract")
            self.assertTrue(err["error"]["message"])
            debug_run = self._run([*args, "--debug"])
            self.assertEqual(debug_run.returncode, 3)
            self.assertIn("Traceback", debug_run.stderr)
            bad_snapshot = self._run(
                [
                    "verify",
                    "--before", str(Path(td) / "does-not-exist.json"),
                    "--after", str(W4_SNAPSHOTS / "after.snapshot.json"),
                    "--contract", str(CONTRACT),
                    "--format", "json",
                ]
            )
            self.assertEqual(json.loads(bad_snapshot.stdout)["error"]["kind"], "snapshot")

    def test_cli_misspelled_contract_key_is_error_3_not_a_verdict(self):
        with tempfile.TemporaryDirectory() as td:
            typo = _contract()
            typo["constrains"] = typo.pop("constraints")
            path = Path(td) / "typo-contract.json"
            path.write_text(json.dumps(typo), encoding="utf-8")
            run = self._run(
                [
                    "verify",
                    "--before", str(W4_SNAPSHOTS / "before.snapshot.json"),
                    "--after", str(W4_SNAPSHOTS / "after.snapshot.json"),
                    "--contract", str(path),
                    "--format", "json",
                ]
            )
            self.assertEqual(run.returncode, 3, run.stderr)
            data = json.loads(run.stdout)
            self.assertEqual(data["schema"], "gbyz.error.v0")
            self.assertFalse(data["ok"])
            self.assertEqual(data["error"]["kind"], "contract")
            self.assertIn("constrains", data["error"]["message"])
            self.assertNotIn("verdict", data)

    def test_diagnosis_violation_counts_match_real_w1_fail(self):
        from gbyz.verify import verify_snapshots

        before = load_snapshot(W4_SNAPSHOTS / "before.snapshot.json")
        after = load_snapshot(W4_SNAPSHOTS / "merge2-after.snapshot.json")
        result = verify_snapshots(before, after, _contract())
        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(result["diagnosis"]["basis"], "violation")
        self.assertEqual(
            result["diagnosis"]["violations_by_code"],
            {"unexpected_change": 10, "net_membership_changed": 2},
        )
        self.assertEqual(result["diagnosis"]["primary"]["code"], "unexpected_change")
        self.assertEqual(result["summary"]["violations"], 12)


if __name__ == "__main__":
    unittest.main()
