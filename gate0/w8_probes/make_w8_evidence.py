"""Create W8 contract-guard fixtures/results from the current source tree.

Runs only local verification over saved W4 snapshots; it performs no EDA call.
Everything written here is deterministic given the input contract fixtures.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
CONTRACT_DIR = HERE / "contracts"
EVIDENCE = ROOT / "gate0" / "evidence"
BASE = json.loads((ROOT / "examples" / "contracts" / "gate0-ac01.json").read_text(encoding="utf-8-sig"))
BEFORE = ROOT / "gate0" / "w4_probes" / "snapshots" / "before.snapshot.json"
AFTER_PASS = ROOT / "gate0" / "w4_probes" / "snapshots" / "after.snapshot.json"
AFTER_FAIL = ROOT / "gate0" / "w4_probes" / "snapshots" / "merge2-after.snapshot.json"
BASE_PATH = ROOT / "examples" / "contracts" / "gate0-ac01.json"


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_verify(contract_path: Path, after_path: Path) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [
            sys.executable,
            "-X",
            "utf8",
            "-m",
            "gbyz",
            "verify",
            "--before",
            str(BEFORE),
            "--after",
            str(after_path),
            "--contract",
            str(contract_path),
            "--format",
            "json",
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def main() -> int:
    CONTRACT_DIR.mkdir(parents=True, exist_ok=True)
    EVIDENCE.mkdir(parents=True, exist_ok=True)

    fixtures: dict[str, dict] = {}
    bad = copy.deepcopy(BASE)
    bad["constrains"] = bad.pop("constraints")
    fixtures["typo-top-constrains"] = bad

    bad = copy.deepcopy(BASE)
    bad["targets"][0]["ref_typo"] = "R1"
    fixtures["unknown-target-key"] = bad

    bad = copy.deepcopy(BASE)
    bad["constraints"][0]["range_typo"] = ["0 V", "20 V"]
    fixtures["unknown-constraint-key"] = bad

    bad = copy.deepcopy(BASE)
    del bad["constraints"]
    fixtures["missing-constraints"] = bad

    bad = copy.deepcopy(BASE)
    bad["description"] = ["not", "text"]
    fixtures["bad-description-type"] = bad

    good = copy.deepcopy(BASE)
    good["constraints"] = []
    fixtures["explicit-empty-constraints"] = good

    paths: dict[str, Path] = {}
    for name, value in fixtures.items():
        path = CONTRACT_DIR / f"{name}.json"
        write_json(path, value)
        paths[name] = path

    cases: list[dict] = []

    # Golden positive path: the real a3 contract still passes the real snapshot.
    cp = run_verify(BASE_PATH, AFTER_PASS)
    assert cp.returncode == 0, (cp.returncode, cp.stderr)
    passed = json.loads(cp.stdout)
    assert passed["verdict"] == "PASS" and passed["exit_code"] == 0
    write_json(EVIDENCE / "w8-golden-ac01-pass.json", passed)
    cases.append(
        {
            "id": "W8-A1",
            "name": "valid-sample-contract-still-PASS",
            "exit": cp.returncode,
            "verdict": passed["verdict"],
            "violations": passed["summary"]["violations"],
            "missing_evidence": passed["summary"]["missing_evidence"],
        }
    )

    # Golden negative path: valid contract unchanged and real wire merge still fails with 12.
    cp = run_verify(BASE_PATH, AFTER_FAIL)
    assert cp.returncode == 1, (cp.returncode, cp.stderr)
    failed = json.loads(cp.stdout)
    assert failed["verdict"] == "FAIL" and failed["exit_code"] == 1
    assert failed["summary"]["violations"] == 12
    write_json(EVIDENCE / "w8-golden-ac02-fail.json", failed)
    cases.append(
        {
            "id": "W8-A2",
            "name": "valid-sample-contract-still-FAIL-12-on-real-wire-merge",
            "exit": cp.returncode,
            "verdict": failed["verdict"],
            "violations": failed["summary"]["violations"],
            "missing_evidence": failed["summary"]["missing_evidence"],
        }
    )

    # Every malformed contract must be a structured contract error, never a design verdict.
    malformed = [
        ("W8-A3", "typo-top-constrains", "constrains"),
        ("W8-A4", "unknown-target-key", "ref_typo"),
        ("W8-A5", "unknown-constraint-key", "range_typo"),
        ("W8-A6", "missing-constraints", "缺少 constraints"),
        ("W8-A7", "bad-description-type", "description 必须是字符串"),
    ]
    for case_id, name, needle in malformed:
        cp = run_verify(paths[name], AFTER_PASS)
        assert cp.returncode == 3, (name, cp.returncode, cp.stdout, cp.stderr)
        err = json.loads(cp.stdout)
        assert err["schema"] == "gbyz.error.v0" and err["ok"] is False
        assert err["exit_code"] == 3 and err["error"]["kind"] == "contract"
        assert needle in err["error"]["message"], (name, err["error"]["message"])
        assert "verdict" not in err
        write_json(EVIDENCE / f"w8-{name}.stdout.json", err)
        cases.append(
            {
                "id": case_id,
                "name": name,
                "exit": cp.returncode,
                "schema": err["schema"],
                "error_kind": err["error"]["kind"],
                "message": err["error"]["message"],
                "has_verdict": "verdict" in err,
            }
        )

    # An explicit empty constraints list is valid authoring input (not a typo).
    cp = run_verify(paths["explicit-empty-constraints"], AFTER_PASS)
    assert cp.returncode == 0, (cp.returncode, cp.stdout, cp.stderr)
    empty = json.loads(cp.stdout)
    assert empty["verdict"] == "PASS" and len(empty["constraints"]) == 0
    write_json(EVIDENCE / "w8-explicit-empty-constraints.json", empty)
    cases.append(
        {
            "id": "W8-A8",
            "name": "explicit-empty-constraints-PASS",
            "exit": cp.returncode,
            "verdict": empty["verdict"],
            "constraints": len(empty["constraints"]),
        }
    )

    # Idempotence of validated contract (validate_contract(validate_contract(raw))).
    sys.path.insert(0, str(ROOT / "src"))
    from gbyz.contract import validate_contract  # noqa: PLC0415

    normalized = validate_contract(copy.deepcopy(BASE))
    again = validate_contract(copy.deepcopy(normalized))
    assert again == normalized
    cases.append(
        {
            "id": "W8-A9",
            "name": "validate_contract-is-idempotent-after-derived-fields-removed",
            "ok": True,
        }
    )

    # Unit test suite, captured to a UTF-8 text artifact.
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    ut = subprocess.run(
        [sys.executable, "-X", "utf8", "-m", "unittest", "discover", "-s", "tests", "-v"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    combined = ut.stdout + ut.stderr
    (EVIDENCE / "w8-unittest.txt").write_text(combined, encoding="utf-8")
    assert ut.returncode == 0 and "Ran 43 tests" in combined and "\nOK" in combined, combined[-1000:]

    baseline = EVIDENCE / "w8-baseline-a3-typo-accepted.json"
    baseline_data = json.loads(baseline.read_text(encoding="utf-8"))
    assert baseline_data["exit_code"] == 0 and baseline_data["verdict"] == "PASS"
    assert baseline_data["constraints"] == [] and baseline_data["summary"]["constraints"] == 0
    cases.append(
        {
            "id": "W8-A10",
            "name": "a3-baseline-silently-accepted-misspelled-constraints-as-PASS",
            "baseline_commit": "b1d6e8f",
            "exit": 0,
            "verdict": "PASS",
            "constraints": 0,
            "note": "Historical baseline generated in an isolated detached worktree; a3 accepted the typo and silently ran zero constraints. Current a4 rejects the same fixture as ERROR/3 (W8-A3).",
        }
    )

    manifest = {
        "schema": "gbyz.w8.contract-guard-manifest.v0",
        "date": "2026-12-25",
        "version": "0.1.0a4",
        "baseline_commit": "b1d6e8f",
        "scope": "Contract parsing fails closed on unknown fields; explicit constraints required; derived bounds are no longer persisted in normalized contract; verdict rules unchanged",
        "unit_tests": {"exit": ut.returncode, "count": 43, "ok": True},
        "cases": cases,
        "fixtures": {
            p.name: {"bytes": p.stat().st_size, "sha256": sha256(p)} for p in sorted(paths.values())
        },
        "evidence": {
            name: {"bytes": (EVIDENCE / name).stat().st_size, "sha256": sha256(EVIDENCE / name)}
            for name in [
                "w8-golden-ac01-pass.json",
                "w8-golden-ac02-fail.json",
                "w8-explicit-empty-constraints.json",
                "w8-unittest.txt",
                "w8-baseline-a3-typo-accepted.json",
            ]
        },
    }
    write_json(EVIDENCE / "w8-manifest.json", manifest)
    print(json.dumps({"cases": cases, "tests": 43}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
