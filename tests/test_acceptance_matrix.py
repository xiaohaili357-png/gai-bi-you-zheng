"""W9: executable acceptance-matrix manifest and runner checks (no EDA writes)."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "examples" / "acceptance-matrix.v1.json"
RUNNER = ROOT / "examples" / "run_acceptance_matrix.py"


def _load_runner():
    spec = importlib.util.spec_from_file_location("gbyz_acceptance_matrix_runner", RUNNER)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class AcceptanceMatrixTests(unittest.TestCase):
    def test_manifest_declares_all_paths_and_outcome_kinds(self):
        doc = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(doc["schema"], "gbyz.acceptance-matrix.v1")
        cases = doc["cases"]
        self.assertEqual(len(cases), 14)
        self.assertEqual(len({case["id"] for case in cases}), 14)

        verdicts = {case["expect"]["verdict"] for case in cases if "verdict" in case["expect"]}
        self.assertEqual(verdicts, {"PASS", "FAIL", "UNVERIFIED"})
        error_cases = [case for case in cases if "verdict" not in case["expect"]]
        self.assertEqual(len(error_cases), 6)
        self.assertTrue(all(case["expect"]["exit_code"] == 3 for case in error_cases))

        for case in cases:
            for field in ("before", "after", "contract"):
                path = ROOT / case[field]
                if case["id"] == "M14" and field == "contract":
                    self.assertFalse(path.exists(), "M14 must use a deliberately missing contract")
                else:
                    self.assertTrue(path.is_file(), f"{case['id']} missing {field}: {path}")

    def test_expectation_checker_rejects_tampering(self):
        mod = _load_runner()
        doc = json.loads(MANIFEST.read_text(encoding="utf-8"))
        case = doc["cases"][0]
        good = {
            "schema": "gbyz.verify.v0",
            "exit_code": 0,
            "verdict": "PASS",
            "summary": dict(case["expect"]["summary"]),
        }
        self.assertEqual(mod.check_expectations(case, 0, good), [])
        bad_verdict = dict(good, verdict="FAIL")
        self.assertTrue(mod.check_expectations(case, 0, bad_verdict))
        bad_summary = dict(good, summary=dict(good["summary"], violations=1))
        self.assertTrue(mod.check_expectations(case, 0, bad_summary))
        bad_exit = dict(good)
        self.assertTrue(mod.check_expectations(case, 1, bad_exit))
        # A structured error is never an acceptable verdict path.
        self.assertTrue(mod.check_expectations(case, 0, {"schema": "gbyz.error.v0"}))

    def test_repository_matrix_runs_all_cases_and_writes_result(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            out = Path(temp_dir) / "matrix-result.json"
            env = dict(os.environ)
            env["PYTHONPATH"] = str(ROOT / "src") + (
                os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else ""
            )
            env["PYTHONIOENCODING"] = "utf-8"
            proc = subprocess.run(
                [sys.executable, str(RUNNER), "--out", str(out)],
                cwd=str(ROOT),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + "\n" + proc.stderr)
            self.assertIn("MATRIX OK: 14/14 passed; 0 mismatch", proc.stdout)
            result = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(result["total"], 14)
            self.assertEqual(result["passed"], 14)
            self.assertEqual(result["failed"], 0)
            self.assertTrue(all(item["status"] == "OK" for item in result["cases"]))
            self.assertEqual(result["cases"][1]["observed"]["verdict"], "FAIL")
            self.assertEqual(result["cases"][7]["observed"]["error_kind"], "contract")


if __name__ == "__main__":
    unittest.main()
