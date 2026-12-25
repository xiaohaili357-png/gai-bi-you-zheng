#!/usr/bin/env python3
"""Capture W10 arithmetic-domain evidence with the real verify CLI.

The negative-power baseline was captured before the fix in
``baseline-negative-fractional-power.json`` (HEAD c8e8ef2, v0.1.0a4).
This script writes the two contract fixtures and the post-fix responses.
It only reads the existing W4 snapshots; it never touches the EDA.
"""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "gate0" / "evidence"
BEFORE = ROOT / "gate0" / "w4_probes" / "snapshots" / "before.snapshot.json"
AFTER = ROOT / "gate0" / "w4_probes" / "snapshots" / "after.snapshot.json"


def _run(contract: Path) -> tuple[int, str, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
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
            str(AFTER),
            "--contract",
            str(contract),
            "--format",
            "json",
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return proc.returncode, proc.stdout, proc.stderr


def main() -> int:
    base = json.loads((ROOT / "examples" / "contracts" / "gate0-ac01.json").read_text(encoding="utf-8"))

    nonreal = copy.deepcopy(base)
    nonreal["id"] = "w10-negative-fractional-power"
    nonreal["description"] = (
        "W10 probe: valid arithmetic grammar, but negative base with "
        "fractional exponent produces a non-real value."
    )
    nonreal["constraints"][0]["expr"] = "vin ** 0.5"
    nonreal["constraints"][0]["inputs"] = {"vin": "-1 V"}
    nonreal_path = ROOT / "gate0" / "w10_probes" / "negative-fractional-power.contract.json"
    nonreal_path.write_text(json.dumps(nonreal, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    valid = copy.deepcopy(nonreal)
    valid["id"] = "w10-nonnegative-fractional-power"
    valid["description"] = (
        "W10 control: the same fractional power with a non-negative base "
        "is a valid arithmetic constraint and must still PASS."
    )
    valid["constraints"][0]["inputs"] = {"vin": "4 V"}
    valid["constraints"][0]["range"] = ["2 V", "2 V"]
    valid_path = ROOT / "gate0" / "w10_probes" / "nonnegative-fractional-power.contract.json"
    valid_path.write_text(json.dumps(valid, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    for label, path in (
        ("w10-nonreal-power", nonreal_path),
        ("w10-valid-fractional-power", valid_path),
    ):
        code, stdout, stderr = _run(path)
        payload = json.loads(stdout)
        (OUT / f"{label}.json").write_text(
            json.dumps(
                {
                    "schema": "gbyz.w10.capture.v0",
                    "version": "0.1.0a5",
                    "contract": str(path.relative_to(ROOT)).replace("\\", "/"),
                    "exit_code": code,
                    "stderr": stderr,
                    "stdout": payload,
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        print(label, "exit", code, "verdict", payload.get("verdict"), "error", payload.get("error"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
