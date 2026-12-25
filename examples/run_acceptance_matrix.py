#!/usr/bin/env python3
"""Run the reproducible acceptance matrix against this checkout's real CLI.

The matrix (examples/acceptance-matrix.v1.json) points at existing snapshots
and contracts in the repository. Each case is a fresh `python -m gbyz verify`
subprocess; the runner checks the exit code, verdict/error shape and the named
summary counters. It never writes to the EDA or to any snapshot.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "examples" / "acceptance-matrix.v1.json"
MATRIX_SCHEMA = "gbyz.acceptance-matrix.v1"


def _run_verify(case: dict[str, Any]) -> tuple[int, str, str]:
    env = dict(os.environ)
    old_pythonpath = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(ROOT / "src") + (os.pathsep + old_pythonpath if old_pythonpath else "")
    env["PYTHONIOENCODING"] = "utf-8"
    cmd = [
        sys.executable,
        "-m",
        "gbyz",
        "verify",
        "--before",
        str(ROOT / case["before"]),
        "--after",
        str(ROOT / case["after"]),
        "--contract",
        str(ROOT / case["contract"]),
        "--format",
        "json",
    ]
    proc = subprocess.run(
        cmd,
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return proc.returncode, proc.stdout, proc.stderr


def check_expectations(case: dict[str, Any], returncode: int, payload: dict[str, Any]) -> list[str]:
    """Return mismatch descriptions for one case; empty means OK."""
    exp = case["expect"]
    errors: list[str] = []
    if returncode != exp["exit_code"]:
        errors.append(f"exit_code: 实际 {returncode}，期望 {exp['exit_code']}")

    if "verdict" in exp:
        if payload.get("schema") == "gbyz.error.v0":
            errors.append(f"期望判定 {exp['verdict']}，实际是结构化错误")
            return errors
        if payload.get("verdict") != exp["verdict"]:
            errors.append(f"verdict: 实际 {payload.get('verdict')!r}，期望 {exp['verdict']!r}")
        if payload.get("exit_code") != exp["exit_code"]:
            errors.append(f"JSON exit_code: 实际 {payload.get('exit_code')!r}，期望 {exp['exit_code']!r}")
        summary = payload.get("summary") or {}
        for key, want in (exp.get("summary") or {}).items():
            got = summary.get(key)
            if got != want:
                errors.append(f"summary.{key}: 实际 {got!r}，期望 {want!r}")
    else:
        if "verdict" in payload:
            errors.append("ERROR 路径不得输出 verdict")
        if payload.get("ok") is not False:
            errors.append(f"ok: 实际 {payload.get('ok')!r}，期望 False")
        if payload.get("schema") != exp["schema"]:
            errors.append(f"schema: 实际 {payload.get('schema')!r}，期望 {exp['schema']!r}")
        if payload.get("exit_code") != exp["exit_code"]:
            errors.append(f"JSON exit_code: 实际 {payload.get('exit_code')!r}，期望 {exp['exit_code']!r}")
        error = payload.get("error") or {}
        if error.get("kind") != exp["error_kind"]:
            errors.append(f"error.kind: 实际 {error.get('kind')!r}，期望 {exp['error_kind']!r}")
        message = str(error.get("message", ""))
        for needle in exp.get("message_contains", []):
            if needle not in message:
                errors.append(f"error.message 缺少 {needle!r}: {message}")
    return errors


def _observed(payload: dict[str, Any]) -> dict[str, Any]:
    if "verdict" in payload:
        return {
            "verdict": payload.get("verdict"),
            "exit_code": payload.get("exit_code"),
            "summary": payload.get("summary"),
        }
    return {
        "schema": payload.get("schema"),
        "exit_code": payload.get("exit_code"),
        "error_kind": (payload.get("error") or {}).get("kind"),
    }


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="运行改必有证的验收矩阵（真实 gbyz CLI）")
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST), help="验收矩阵 JSON 路径")
    parser.add_argument("--out", default="", help="可选的机器可读结果 JSON 输出路径")
    args = parser.parse_args(argv)

    doc = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    if doc.get("schema") != MATRIX_SCHEMA:
        raise SystemExit(f"不支持的矩阵 schema: {doc.get('schema')!r}")
    cases = doc.get("cases") or []
    if not cases:
        raise SystemExit("矩阵没有用例")

    outcomes: list[dict[str, Any]] = []
    failed = 0
    print(f"改必有证 · 验收矩阵 | 版本 {doc.get('version_tested', '?')} | {len(cases)} 例")
    for case in cases:
        case_id = case["id"]
        returncode, stdout, stderr = _run_verify(case)
        errors: list[str] = []
        payload: dict[str, Any] = {}
        try:
            payload = json.loads(stdout)
        except json.JSONDecodeError as exc:
            errors.append(f"stdout 不是 JSON: {exc}; stderr={stderr.strip()[:200]}")
        if not errors:
            errors.extend(check_expectations(case, returncode, payload))
        if returncode not in (0, 1, 2, 3):
            errors.append(f"未预期的进程退出码: {returncode}")

        status = "OK" if not errors else "MISMATCH"
        if errors:
            failed += 1
        observed = _observed(payload) if payload else None
        outcomes.append(
            {
                "id": case_id,
                "title": case.get("title", ""),
                "status": status,
                "process_exit_code": returncode,
                "observed": observed,
                "errors": errors,
            }
        )
        if errors:
            print(f"[MISMATCH] {case_id} | {case.get('title', '')}")
            for item in errors:
                print(f"    - {item}")
            if payload and "verdict" in payload:
                print(f"    实际: exit={returncode} verdict={payload.get('verdict')} summary={payload.get('summary')}")
        else:
            if "verdict" in payload:
                print(f"[OK] {case_id} exit={returncode:<2} verdict={payload['verdict']:<10} | {case.get('title', '')}")
            else:
                kind = (payload.get("error") or {}).get("kind", "?")
                print(f"[OK] {case_id} exit={returncode:<2} ERROR({kind})    | {case.get('title', '')}")

    passed = len(cases) - failed
    print(f"MATRIX {'OK' if failed == 0 else 'FAIL'}: {passed}/{len(cases)} passed; {failed} mismatch")

    result = {
        "schema": "gbyz.acceptance-matrix.result.v1",
        "matrix": str(Path(args.manifest).resolve().relative_to(ROOT)).replace("\\", "/"),
        "version_tested": doc.get("version_tested"),
        "total": len(cases),
        "passed": passed,
        "failed": failed,
        "cases": outcomes,
    }
    if args.out:
        Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"结果已写入: {args.out}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
