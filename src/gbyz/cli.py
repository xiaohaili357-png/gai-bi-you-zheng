"""Command line entry point for the v0.1 vertical slice."""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path
from typing import Any

from . import __version__
from .contract import load_contract
from .errors import ContractError, SnapshotFormatError
from .report import build_provenance, render_markdown
from .snapshot import (
    add_wire_evidence,
    load_snapshot,
    normalize_netlist_response,
    read_json,
)
from .verify import EXIT_CODES, verify_snapshots


def render_text(result: dict[str, Any]) -> str:
    lines = [
        f"判定: {result['verdict']} (exit {result['exit_code']})",
        f"契约: {result['contract_id']}",
    ]
    diagnosis = result.get("diagnosis") or {}
    if diagnosis.get("headline"):
        lines.append(f"诊断: {diagnosis['headline']}")
    for item in result.get("targets", []):
        lines.append(
            f"[{item['status']}] target {item['ref']}.{item['field']}: "
            f"{item.get('before')!r} -> {item.get('after')!r} "
            f"(期望 {item['from']!r} -> {item['to']!r})"
        )
        if item.get("reason"):
            lines.append(f"    {item['reason']}")
    for item in result.get("constraints", []):
        lines.append(f"[{item['status']}] constraint {item['id']}: {item.get('message', '')}")
    for change in result.get("diff", {}).get("net_membership_changes", []):
        lines.append(
            f"    网络 {change['net']}: 新增 {change.get('added', [])}; "
            f"移除 {change.get('removed', [])}"
        )
    for item in result.get("violations", []):
        lines.append(f"违反 [{item.get('code', '?')}]: {item.get('message', '')}")
    for item in result.get("missing_evidence", []):
        lines.append(f"缺证据 [{item.get('side', '?')} {item.get('path', '?')}]: {item.get('message', '')}")
    lines.append(
        "汇总: "
        + ", ".join(f"{key}={value}" for key, value in result.get("summary", {}).items())
    )
    tips = diagnosis.get("next_checks") or []
    if tips:
        lines.append("下一步核对:")
        lines.extend(f"  - {tip}" for tip in tips)
    return "\n".join(lines)


def _write_output(args: argparse.Namespace, text: str) -> None:
    if args.out:
        target = Path(args.out)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text + ("" if text.endswith("\n") else "\n"), encoding="utf-8")


def _error_kind(exc: BaseException) -> str:
    if isinstance(exc, ContractError):
        return "contract"
    if isinstance(exc, SnapshotFormatError):
        return "snapshot"
    if isinstance(exc, ValueError):
        return "evaluation"
    return "internal"


def _emit_error(args: argparse.Namespace, exc: BaseException) -> int:
    """Text errors stay on stderr; --format json emits one stderr-free object."""

    kind = _error_kind(exc)
    if getattr(args, "format", None) == "json":
        payload = {
            "schema": "gbyz.error.v0",
            "ok": False,
            "exit_code": EXIT_CODES["ERROR"],
            "error": {"kind": kind, "message": str(exc)},
        }
        print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
    else:
        print(f"ERROR[{kind}]: {exc}", file=sys.stderr)
    if getattr(args, "debug", False):
        traceback.print_exception(exc, file=sys.stderr)
    return EXIT_CODES["ERROR"]


def _verify_provenance(args: argparse.Namespace) -> dict[str, Any]:
    # --out, --debug and any unknown-local option do not affect the verdict.
    canonical = [
        "gbyz", "verify",
        "--before", args.before,
        "--after", args.after,
        "--contract", args.contract,
        "--format", args.format,
    ]
    return build_provenance(
        {"before": args.before, "after": args.after, "contract": args.contract},
        canonical,
        version=__version__,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gbyz",
        description="改必有证：嘉立创 EDA 原理图变更契约验收 CLI（v0.1 垂直切片）",
    )
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)

    verify = sub.add_parser("verify", help="对改前/改后快照执行契约验收")
    verify.add_argument("--before", required=True, help="改前官方网表响应或规范化快照 JSON")
    verify.add_argument("--after", required=True, help="改后官方网表响应或规范化快照 JSON")
    verify.add_argument("--contract", required=True, help="gbyz.contract.v0 契约 JSON")
    verify.add_argument("--format", choices=("text", "json", "md"), default="text")
    verify.add_argument("--out", help="可选：把输出另写到指定 UTF-8 文件")
    verify.add_argument("--debug", action="store_true", help="异常时把 traceback 打到 stderr")

    normalize = sub.add_parser("normalize", help="把官方 JLCEDA 网表响应规范化为快照 JSON")
    normalize.add_argument("--response", required=True, help="官方 read-netlist 响应 JSON")
    normalize.add_argument(
        "--wires",
        help="可选（验收时必需）：官方 sch_PrimitiveWire.getAll() 的 invoke 响应 JSON",
    )
    normalize.add_argument("--out", help="可选：规范化快照输出文件")
    normalize.add_argument("--debug", action="store_true", help="异常时把 traceback 打到 stderr")

    return parser


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "normalize":
        try:
            snapshot = normalize_netlist_response(read_json(args.response))
            if args.wires:
                snapshot = add_wire_evidence(snapshot, read_json(args.wires))
        except Exception as exc:
            return _emit_error(args, exc)
        text = json.dumps(snapshot, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        _write_output(args, text)
        if not args.out:
            print(text, end="")
        return 0

    try:
        contract = load_contract(args.contract)
        before = load_snapshot(args.before)
        after = load_snapshot(args.after)
        result = verify_snapshots(before, after, contract)
    except Exception as exc:
        return _emit_error(args, exc)

    provenance = _verify_provenance(args)
    evidence = dict(result)
    evidence["provenance"] = provenance

    if args.format == "json":
        text = json.dumps(evidence, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    elif args.format == "md":
        text = render_markdown(evidence, provenance)
    else:
        text = render_text(evidence) + "\n"
    print(text, end="")
    _write_output(args, text)
    return result["exit_code"]
