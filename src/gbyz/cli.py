"""Command line entry point for the v0.1 vertical slice."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import __version__
from .contract import load_contract
from .errors import ContractError, SnapshotFormatError
from .snapshot import load_snapshot, normalize_netlist_response, read_json
from .verify import EXIT_CODES, verify_snapshots


def render_text(result: dict[str, Any]) -> str:
    lines = [
        f"判定: {result['verdict']} (exit {result['exit_code']})",
        f"契约: {result['contract_id']}",
    ]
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
    return "\n".join(lines)


def _write_output(args: argparse.Namespace, text: str) -> None:
    if args.out:
        target = Path(args.out)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text + ("" if text.endswith("\n") else "\n"), encoding="utf-8")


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
    verify.add_argument("--format", choices=("text", "json"), default="text")
    verify.add_argument("--out", help="可选：把输出另写到指定 UTF-8 文件")

    normalize = sub.add_parser("normalize", help="把官方 JLCEDA 网表响应规范化为快照 JSON")
    normalize.add_argument("--response", required=True, help="官方 read-netlist 响应 JSON")
    normalize.add_argument("--out", help="可选：规范化快照输出文件")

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
        except SnapshotFormatError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return EXIT_CODES["ERROR"]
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
    except (ContractError, SnapshotFormatError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return EXIT_CODES["ERROR"]
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return EXIT_CODES["ERROR"]

    if args.format == "json":
        text = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        print(text, end="")
    else:
        text = render_text(result) + "\n"
        print(text, end="")
    _write_output(args, text)
    return result["exit_code"]
