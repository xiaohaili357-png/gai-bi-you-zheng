"""W12: optional model review is evidence-checked and cannot change gbyz verdicts."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "examples" / "model-review-cases.v1.json"
RUNNER = ROOT / "examples" / "run_model_review.py"


def _load_runner():
    spec = importlib.util.spec_from_file_location("gbyz_model_review_runner", RUNNER)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _valid_response(doc):
    return {
        "schema": "gbyz.model-review.response.v1",
        "cases": [
            dict(case["expect"], case_id=case["id"], summary_zh=f"{case['id']} 只读复核说明")
            for case in doc["cases"]
        ],
    }


class ModelReviewTests(unittest.TestCase):
    def setUp(self):
        self.mod = _load_runner()
        self.doc = json.loads(CASES.read_text(encoding="utf-8"))

    def test_cases_cover_four_result_kinds_without_exposing_answers_in_prompt(self):
        cases = self.doc["cases"]
        self.assertEqual(self.doc["schema"], "gbyz.model-review-cases.v1")
        self.assertEqual([case["id"] for case in cases], ["R01", "R02", "R03", "R04"])
        self.assertEqual([case["expect"]["verdict"] for case in cases], ["PASS", "FAIL", "UNVERIFIED", None])
        self.assertNotIn("expect", self.mod.PROMPT)
        self.assertIn("不得重算、覆盖或放宽", self.mod.PROMPT)
        for case in cases[:3]:
            for field in ("before", "after", "contract"):
                self.assertTrue((ROOT / case[field]).is_file())
        self.assertFalse((ROOT / cases[3]["contract"]).exists())

    def test_validator_accepts_exact_review_and_rejects_model_overrule(self):
        response = _valid_response(self.doc)
        outcomes = self.mod.validate_response(self.doc, response)
        self.assertTrue(all(item["status"] == "OK" for item in outcomes))

        response["cases"][1]["verdict"] = "PASS"
        response["cases"][1]["exit_code"] = 0
        outcomes = self.mod.validate_response(self.doc, response)
        self.assertEqual(outcomes[1]["status"], "MISMATCH")
        self.assertTrue(any("verdict" in error for error in outcomes[1]["errors"]))
        self.assertTrue(any("exit_code" in error for error in outcomes[1]["errors"]))

    def test_validator_rejects_missing_cases_and_error_path_fake_counts(self):
        response = _valid_response(self.doc)
        response["cases"] = response["cases"][:3]
        outcomes = self.mod.validate_response(self.doc, response)
        self.assertEqual(outcomes[0]["status"], "MISMATCH")
        self.assertIn("case_id", outcomes[0]["errors"][0])

        response = _valid_response(self.doc)
        response["cases"][3]["verdict"] = "FAIL"
        response["cases"][3]["violations"] = 1
        outcomes = self.mod.validate_response(self.doc, response)
        self.assertEqual(outcomes[3]["status"], "MISMATCH")

    def test_prepare_excludes_expected_answers_and_cli_validate_writes_result(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            model_input = temp / "input.json"
            response_path = temp / "response.json"
            result_path = temp / "result.json"
            bundle = self.mod.prepare(CASES, model_input)
            self.assertEqual(bundle["schema"], "gbyz.model-review.input.v1")
            self.assertEqual(len(bundle["cases"]), 4)
            self.assertTrue(all("expect" not in case for case in bundle["cases"]))
            self.assertTrue(all("expect" not in case["gbyz_output"] for case in bundle["cases"]))
            self.assertEqual(bundle["cases"][0]["gbyz_output"]["verdict"], "PASS")
            self.assertEqual(bundle["cases"][1]["gbyz_output"]["summary"]["violations"], 12)
            self.assertEqual(bundle["cases"][2]["gbyz_output"]["summary"]["missing_evidence"], 5)
            self.assertEqual(bundle["cases"][3]["gbyz_output"]["error"]["kind"], "contract")
            response_path.write_bytes(self.mod.canonical_json(_valid_response(self.doc)))
            proc = subprocess.run(
                [sys.executable, str(RUNNER), "validate", "--cases", str(CASES),
                 "--input", str(model_input), "--response", str(response_path),
                 "--provider", "unit-test", "--model", "synthetic", "--transport", "fixture",
                 "--invocation", "test", "--out", str(result_path)],
                cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + "\n" + proc.stderr)
            self.assertIn("MODEL REVIEW RESPONSE MATCH: 4/4 matched; response_exact_match=True", proc.stdout)
            result = json.loads(result_path.read_text(encoding="utf-8"))
            self.assertTrue(result["response_exact_match"])
            self.assertNotIn("provider_verified", result)
            self.assertEqual(result["passed"], 4)
            self.assertEqual(result["provider"], "unit-test")

    def test_single_case_compact_and_validation_support_serial_requests(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            model_input = temp / "input.json"
            prepared = self.mod.prepare(CASES, temp / "full.json")
            model_input.write_bytes(self.mod.canonical_json(prepared))
            compact = self.mod.compact_input(model_input, temp / "compact.json", "R01")
            self.assertEqual([case["case_id"] for case in compact["cases"]], ["R01"])
            self.assertNotIn("expect", json.dumps(compact, ensure_ascii=False))
            one_response = _valid_response(self.doc)
            one_response["cases"] = one_response["cases"][:1]
            outcomes = self.mod.validate_response(self.doc, one_response, "R01")
            self.assertEqual([item["status"] for item in outcomes], ["OK"])
            all_response = _valid_response(self.doc)
            outcomes = self.mod.validate_response(self.doc, all_response, "R01")
            self.assertEqual(outcomes[0]["status"], "MISMATCH")


if __name__ == "__main__":
    unittest.main()
