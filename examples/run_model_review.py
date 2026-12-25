#!/usr/bin/env python3
"""Prepare and deterministically validate an optional, read-only model review.

The model receives real `gbyz verify` JSON, never the expected answers. A local
validator checks its response against the frozen cases. This script does not
call a paid API itself: the current DSH host/subagent or another explicit model
adapter supplies the response file. Core verdicts remain owned by `gbyz`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CASES = ROOT / "examples" / "model-review-cases.v1.json"
INPUT_SCHEMA = "gbyz.model-review.input.v1"
RESPONSE_SCHEMA = "gbyz.model-review.response.v1"
RESULT_SCHEMA = "gbyz.model-review.result.v1"
PROMPT = """你是“改必有证”的只读复核模型。读取随附的 input JSON；其中每个 case 都含真实 gbyz CLI 的 process_exit_code 与 gbyz_output。

要求：
1. 不得访问或修改 EDA，不得重算、覆盖或放宽 gbyz 的 verdict、exit_code、summary。
2. 对每个 case 输出 case_id、verdict、exit_code、violations、missing_evidence、error_kind、summary_zh。
3. verdict/exit_code/计数必须逐项取自 gbyz_output；ERROR 输出没有 verdict，此时 verdict=null，violations=null，missing_evidence=null，error_kind 取 gbyz_output.error.kind。非 ERROR 的 error_kind=null。
4. summary_zh 用一句中文概括结果；不得声称做了硬件、PCB、SPICE 或器件实测。
5. 只输出一个合法 JSON 对象，不要 Markdown 围栏或额外解释：
{"schema":"gbyz.model-review.response.v1","cases":[{"case_id":"R01","verdict":"PASS","exit_code":0,"violations":0,"missing_evidence":0,"error_kind":null,"summary_zh":"..."}]}
6. cases 必须完整覆盖输入中的所有 case，顺序与输入一致，不得增加、遗漏或改写 case_id。
"""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_json(payload: Any) -> bytes:
    return (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _run_verify(case: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src") + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env["PYTHONIOENCODING"] = "utf-8"
    cmd = [
        sys.executable, "-m", "gbyz", "verify",
        "--before", str(ROOT / case["before"]),
        "--after", str(ROOT / case["after"]),
        "--contract", str(ROOT / case["contract"]),
        "--format", "json",
    ]
    proc = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"{case['id']} 的 gbyz stdout 不是 JSON: {exc}; stderr={proc.stderr[:300]}") from exc
    return proc.returncode, payload


def prepare(cases_path: Path, out: Path) -> dict[str, Any]:
    doc = json.loads(cases_path.read_text(encoding="utf-8"))
    if doc.get("schema") != "gbyz.model-review-cases.v1":
        raise ValueError(f"不支持的用例 schema: {doc.get('schema')!r}")
    prepared = []
    for case in doc["cases"]:
        returncode, output = _run_verify(case)
        prepared.append({
            "case_id": case["id"],
            "title": case["title"],
            "process_exit_code": returncode,
            "gbyz_output": output,
        })
    bundle = {
        "schema": INPUT_SCHEMA,
        "version_tested": doc["version_tested"],
        "cases_file": str(cases_path.resolve().relative_to(ROOT)).replace("\\", "/"),
        "cases": prepared,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(canonical_json(bundle))
    prompt_path = out.with_name(out.stem + "-prompt.txt")
    prompt_path.write_text(PROMPT + f"\n输入文件：{out.resolve()}\n输入 SHA-256：{sha256_bytes(out.read_bytes())}\n", encoding="utf-8")
    return bundle


def compact_output(output: dict[str, Any]) -> dict[str, Any]:
    """Keep only the model-review contract; full JSON stays in the real output."""
    if output.get("schema") == "gbyz.error.v0":
        return {
            "schema": output["schema"],
            "ok": output.get("ok"),
            "exit_code": output.get("exit_code"),
            "error": {"kind": output.get("error", {}).get("kind")},
        }
    return {
        "schema": output["schema"],
        "exit_code": output.get("exit_code"),
        "verdict": output.get("verdict"),
        "summary": {
            "violations": output.get("summary", {}).get("violations"),
            "missing_evidence": output.get("summary", {}).get("missing_evidence"),
        },
    }


def compact_input(path: Path, out: Path, case_id: str | None = None) -> dict[str, Any]:
    bundle = json.loads(path.read_text(encoding="utf-8"))
    if bundle.get("schema") != INPUT_SCHEMA:
        raise ValueError(f"不支持的输入 schema: {bundle.get('schema')!r}")
    cases = bundle["cases"]
    if case_id is not None:
        cases = [case for case in cases if case["case_id"] == case_id]
        if not cases:
            raise ValueError(f"输入中没有 case_id={case_id!r}")
    compact = {
        "schema": INPUT_SCHEMA,
        "version_tested": bundle["version_tested"],
        "cases": [
            {
                "case_id": case["case_id"],
                "process_exit_code": case["process_exit_code"],
                "gbyz_output": compact_output(case["gbyz_output"]),
            }
            for case in cases
        ],
        "source_full_input_sha256": sha256_bytes(path.read_bytes()),
        "note": "仅抽取复核所需字段；完整原始 gbyz 输出仍在源输入中。",
    }
    out.write_bytes(canonical_json(compact))
    return compact


def validate_response(
    case_doc: dict[str, Any], response: dict[str, Any], case_id: str | None = None
) -> list[dict[str, Any]]:
    expected_cases = case_doc["cases"]
    if case_id is not None:
        expected_cases = [case for case in expected_cases if case["id"] == case_id]
        if not expected_cases:
            return [{"case_id": "*", "status": "MISMATCH", "errors": [f"用例文件没有 id={case_id!r}"]}]
    by_id = {case["id"]: case for case in expected_cases}
    if response.get("schema") != RESPONSE_SCHEMA:
        return [{"case_id": "*", "status": "MISMATCH", "errors": [f"schema 应为 {RESPONSE_SCHEMA}"]}]
    actual_cases = response.get("cases")
    if not isinstance(actual_cases, list):
        return [{"case_id": "*", "status": "MISMATCH", "errors": ["cases 必须是数组"]}]
    actual_ids = [item.get("case_id") if isinstance(item, dict) else None for item in actual_cases]
    expected_ids = [case["id"] for case in expected_cases]
    if actual_ids != expected_ids:
        return [{"case_id": "*", "status": "MISMATCH", "errors": [f"case_id 顺序/集合不符: {actual_ids!r}，期望 {expected_ids!r}"]}]

    outcomes = []
    required = {"case_id", "verdict", "exit_code", "violations", "missing_evidence", "error_kind", "summary_zh"}
    for case, actual in zip(expected_cases, actual_cases):
        errors = []
        if not isinstance(actual, dict):
            outcomes.append({"case_id": case["id"], "status": "MISMATCH", "errors": ["case 不是对象"]})
            continue
        missing = sorted(required - set(actual))
        extra = sorted(set(actual) - required)
        if missing:
            errors.append(f"缺字段: {missing}")
        if extra:
            errors.append(f"未知字段: {extra}")
        for field, want in case["expect"].items():
            if actual.get(field) != want:
                errors.append(f"{field}: 实际 {actual.get(field)!r}，期望 {want!r}")
        if not isinstance(actual.get("summary_zh"), str) or not actual.get("summary_zh", "").strip():
            errors.append("summary_zh 必须是非空中文说明")
        outcomes.append({
            "case_id": case["id"],
            "status": "OK" if not errors else "MISMATCH",
            "observed": {field: actual.get(field) for field in case["expect"]},
            "summary_zh": actual.get("summary_zh"),
            "errors": errors,
        })
    return outcomes


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="准备并校验改必有证的只读模型复核")
    sub = parser.add_subparsers(dest="command", required=True)
    prep = sub.add_parser("prepare", help="真实运行 gbyz 并生成模型输入与提示词")
    prep.add_argument("--cases", default=str(DEFAULT_CASES))
    prep.add_argument("--out", required=True)
    compact = sub.add_parser("compact", help="逐请求调用时压缩输入，仅保留复核必需字段")
    compact.add_argument("--input", required=True)
    compact.add_argument("--out", required=True)
    compact.add_argument("--case-id", help="只保留一个用例，供单请求逐个调用")
    check = sub.add_parser("validate", help="对模型原始 JSON 响应做确定性断言")
    check.add_argument("--cases", default=str(DEFAULT_CASES))
    check.add_argument("--input", required=True)
    check.add_argument("--response", required=True)
    check.add_argument("--provider", required=True)
    check.add_argument("--model", required=True)
    check.add_argument("--transport", required=True)
    check.add_argument("--invocation", required=True, help="实际调用代理/记录标识，不由模型自报")
    check.add_argument("--out", required=True)
    check.add_argument("--case-id", help="只校验该用例；响应也须只含该用例")
    args = parser.parse_args(argv)

    cases_path = Path(getattr(args, "cases", str(DEFAULT_CASES))).resolve()
    case_doc = json.loads(cases_path.read_text(encoding="utf-8"))
    if args.command == "prepare":
        bundle = prepare(cases_path, Path(args.out).resolve())
        print(f"MODEL REVIEW INPUT OK: {len(bundle['cases'])} cases; {args.out}")
        return 0
    if args.command == "compact":
        bundle = compact_input(Path(args.input).resolve(), Path(args.out).resolve(), args.case_id)
        print(f"MODEL REVIEW COMPACT OK: {len(bundle['cases'])} cases; {args.out}")
        return 0

    input_path = Path(args.input).resolve()
    response_path = Path(args.response).resolve()
    input_bytes = input_path.read_bytes()
    response_bytes = response_path.read_bytes()
    bundle = json.loads(input_bytes)
    response = json.loads(response_bytes)
    if bundle.get("schema") != INPUT_SCHEMA:
        raise SystemExit(f"不支持的输入 schema: {bundle.get('schema')!r}")
    expected_ids = [case["id"] for case in case_doc["cases"] if args.case_id is None or case["id"] == args.case_id]
    if [case.get("case_id") for case in bundle.get("cases", [])] != expected_ids:
        raise SystemExit("输入文件的用例与待校验用例不一致，拒绝比较")
    outcomes = validate_response(case_doc, response, args.case_id)
    failed = sum(item["status"] != "OK" for item in outcomes)
    result = {
        "schema": RESULT_SCHEMA,
        "provider": args.provider,
        "model": args.model,
        "transport": args.transport,
        "invocation": args.invocation,
        "version_tested": case_doc["version_tested"],
        "input_sha256": sha256_bytes(input_bytes),
        "response_sha256": sha256_bytes(response_bytes),
        "total": len(outcomes),
        "passed": len(outcomes) - failed,
        "failed": failed,
        "response_exact_match": failed == 0,
        "cases": outcomes,
        "boundary": "只比较已保存响应的字段与固定预期；不代表模型接入稳定、调用成功或多厂商兼容；模型不参与核心判定。",
    }
    Path(args.out).write_bytes(canonical_json(result))
    for item in outcomes:
        print(f"[{item['status']}] {item['case_id']}" + ("; " + "; ".join(item["errors"]) if item["errors"] else ""))
    print(f"MODEL REVIEW RESPONSE {'MATCH' if failed == 0 else 'MISMATCH'}: {len(outcomes)-failed}/{len(outcomes)} matched; response_exact_match={failed == 0}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
