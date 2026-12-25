"""W5: real EDA responses with an invalid unit or a missing target field.

These tests consume snapshots from real, isolated CLI/API probes.  They pin the
existing verdict semantics: a confirmed target mismatch is FAIL even if a
constraint can no longer be computed; a missing target field is UNVERIFIED and
never PASS.
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from gbyz.snapshot import load_snapshot  # noqa: E402
from gbyz.verify import verify_snapshots  # noqa: E402

W5 = ROOT / "gate0" / "w5_probes"
W4 = ROOT / "gate0" / "w4_probes" / "snapshots"
CONTRACT = ROOT / "examples" / "contracts" / "gate0-ac01.json"


class W5RealAbnormalEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = load_snapshot(W4 / "before.snapshot.json")
        cls.contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
        cls.bad_unit = load_snapshot(W5 / "bad-unit-after.snapshot.json")
        cls.removed = load_snapshot(W5 / "removed-r1-after.snapshot.json")

    def test_real_invalid_unit_on_target_is_confirmed_fail_with_missing_constraint(self):
        result = verify_snapshots(self.before, self.bad_unit, self.contract)
        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(result["exit_code"], 1)
        self.assertEqual(result["summary"]["targets_failed"], 1)
        self.assertEqual(result["summary"]["constraints_failed"], 0)
        self.assertEqual(result["summary"]["missing_evidence"], 1)
        self.assertEqual(result["summary"]["violations"], 1)
        self.assertEqual(result["targets"][0]["status"], "FAIL")
        self.assertEqual(result["targets"][0]["after"], "20 kF")
        self.assertEqual(result["constraints"][0]["status"], "UNVERIFIED")
        self.assertEqual(result["violations"][0]["code"], "target_not_met")
        self.assertEqual(
            result["missing_evidence"][0]["path"],
            "constraint.vout_nominal.variable.R1",
        )

    def test_real_removed_component_missing_target_field_is_unverified_not_pass(self):
        result = verify_snapshots(self.before, self.removed, self.contract)
        self.assertEqual(result["verdict"], "UNVERIFIED")
        self.assertEqual(result["exit_code"], 2)
        self.assertEqual(result["summary"]["violations"], 0)
        self.assertEqual(result["summary"]["missing_evidence"], 2)
        self.assertEqual(result["targets"][0]["status"], "UNVERIFIED")
        self.assertIsNone(result["targets"][0]["after"])
        self.assertEqual(
            [item["path"] for item in result["missing_evidence"]],
            [
                "components.R1.props.Name",
                "constraint.vout_nominal.variable.R1",
            ],
        )

    def test_reopened_real_abnormal_snapshots_are_unchanged(self):
        self.assertEqual(
            self.bad_unit,
            load_snapshot(W5 / "bad-unit-reopen.snapshot.json"),
        )
        self.assertEqual(
            self.removed,
            load_snapshot(W5 / "removed-r1-reopen.snapshot.json"),
        )


if __name__ == "__main__":
    unittest.main()
