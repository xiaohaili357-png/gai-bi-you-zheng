"""W2 reporting aids: deterministic diagnosis, provenance and Markdown output."""

from __future__ import annotations

import hashlib
import subprocess
from collections import Counter
from pathlib import Path
from typing import Any

DIAGNOSIS_SCHEMA = "gbyz.diagnosis.v0"

_CODE_ORDER = {
    "target_baseline_mismatch": 0,
    "target_not_met": 1,
    "unexpected_change": 2,
    "constraint_failed": 3,
    "net_membership_changed": 4,
}

_CODE_HINT = {
    "target_baseline_mismatch": (
        "核对 --before 是否为契约起点（from 指定的状态）；"
        "不要用中间态或已被业务改动过的快照作 before。"
    ),
    "target_not_met": (
        "核对目标字段的改后实际值；写入回执 ok:true 不等于值已生效，应以重读快照为准。"
    ),
    "unexpected_change": (
        "按 diff.unexpected 的 path 逐条核对未允许的变化并回退；"
        "目标 PASS 不代表保护项通过。"
    ),
    "constraint_failed": (
        "查看 constraints[].substitution、value 与 range，"
        "确认是设计、输入假设还是测试验收带设置导致越界。"
    ),
    "net_membership_changed": (
        "按 net_membership_changes 核对受影响网络的 added/removed 成员，定位误接或断接。"
    ),
}


def build_diagnosis(result: dict[str, Any]) -> dict[str, Any]:
    """Summarize why the verdict is not (or is) PASS, in stable order.

    This is a presentation layer only: it never changes the verdict, adds
    violations, or turns missing evidence into a pass.
    """

    violations = result.get("violations") or []
    missing = result.get("missing_evidence") or []
    counts = Counter(str(item.get("code", "unknown")) for item in violations)
    ordered_codes = sorted(counts, key=lambda code: (_CODE_ORDER.get(code, 99), code))

    if violations:
        top_code = ordered_codes[0]
        primary_violation = next(
            (item for item in violations if str(item.get("code")) == top_code), violations[0]
        )
        primary = {
            "code": top_code,
            "path": primary_violation.get("path"),
            "message": primary_violation.get("message"),
        }
        basis = "violation"
        headline = (
            f"已确认 {len(violations)} 条违例：存在违例即判 FAIL，"
            "其他检查 PASS 不能覆盖。"
        )
    elif missing:
        first_missing = missing[0]
        primary = {
            "code": "missing_evidence",
            "path": first_missing.get("path"),
            "side": first_missing.get("side"),
            "message": first_missing.get("message"),
        }
        basis = "missing_evidence"
        headline = (
            f"没有确认的违例，但缺少 {len(missing)} 项证据："
            "只能判 UNVERIFIED，不能判 PASS。"
        )
    else:
        primary = None
        basis = "all_checks_passed"
        headline = "全部契约检查通过：无违例且无证据缺口。"

    next_checks: list[str] = []
    for code in ordered_codes:
        next_checks.append(_CODE_HINT.get(code, "查看 violations 中对应条目及 path。"))
    if missing:
        if violations:
            next_checks.append("同时补齐 missing_evidence；已有违例时整体仍为 FAIL。")
        else:
            next_checks.append("按 missing_evidence 的 path 补齐字段或输入后重跑；缺证不得判 PASS。")
    if not next_checks:
        next_checks.append(
            "保留 before、after、契约文件和本次输出；本次 PASS 仅对这份契约的检查范围成立。"
        )

    missing_by_side = dict(
        sorted(Counter(str(item.get("side", "unknown")) for item in missing).items())
    )
    return {
        "schema": DIAGNOSIS_SCHEMA,
        "basis": basis,
        "headline": headline,
        "primary": primary,
        "violations_by_code": {code: counts[code] for code in ordered_codes},
        "missing_by_side": missing_by_side,
        "next_checks": next_checks,
    }


def build_provenance(
    paths: dict[str, str], argv: list[str], *, version: str
) -> dict[str, Any]:
    """Record exact input bytes and the canonical re-run command.

    Only file digests (no timestamps) are recorded, so the same invocation is
    byte-for-byte reproducible. Extra CLI options such as --out are omitted
    from the canonical command because they do not affect the verdict.
    """

    inputs: dict[str, dict[str, Any]] = {}
    for name in ("before", "after", "contract"):
        raw_path = str(paths[name])
        data = Path(raw_path).read_bytes()
        inputs[name] = {
            "path": raw_path,
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
    return {
        "tool": "gbyz",
        "version": version,
        "inputs": inputs,
        "reproduce": {"argv": list(argv), "command": subprocess.list2cmdline(list(argv))},
    }


def _cell(value: Any) -> str:
    return str(value).replace("`", "'").replace("\n", " ").replace("|", "\\|")


def _code(value: Any) -> str:
    return "`" + _cell(value).replace("\\|", "|") + "`"


def render_markdown(result: dict[str, Any], provenance: dict[str, Any] | None = None) -> str:
    """Render one self-contained, deterministic Markdown evidence report."""

    lines: list[str] = [
        "# 改必有证 · 验收报告",
        "",
        f"**判定：{result['verdict']}** ｜ 退出码：{result['exit_code']} ｜ "
        f"契约：{_code(result.get('contract_id', '?'))}",
    ]
    diagnosis = result.get("diagnosis") or build_diagnosis(result)
    lines += ["", f"> {diagnosis.get('headline', '')}", ""]

    lines += ["## 目标变化", ""]
    for item in result.get("targets", []):
        lines.append(
            f"- **{item['status']}** {_code(item['ref'] + '.' + item['field'])}："
            f"{_code(item.get('before'))} → {_code(item.get('after'))}；"
            f"期望 {_code(item.get('from'))} → {_code(item.get('to'))}。"
            f"{item.get('reason', '')}"
        )
    if not result.get("targets"):
        lines.append("- （无）")

    lines += ["", "## 约束复算", ""]
    for item in result.get("constraints", []):
        lines.append(f"- **{item['status']}** {_code(item['id'])}：{item.get('message', '')}")
    if not result.get("constraints"):
        lines.append("- （无）")

    lines += ["", "## 违例（需要先处理）", ""]
    for item in result.get("violations", []):
        lines.append(
            f"- **{_cell(item.get('code', 'unknown'))}** "
            f"{_code(item.get('path', '?'))}：{_cell(item.get('message', ''))}"
        )
    if not result.get("violations"):
        lines.append("- 无。")

    if result.get("missing_evidence"):
        lines += ["", "## 缺失证据（不得据此判 PASS）", ""]
        for item in result["missing_evidence"]:
            lines.append(
                f"- **{item.get('side', '?')}** {_code(item.get('path', '?'))}："
                f"{_cell(item.get('message', ''))}"
            )

    lines += ["", "## 下一步核对", ""]
    lines += [f"- {tip}" for tip in diagnosis.get("next_checks", [])]

    lines += ["", "## 证据与复现", ""]
    if provenance:
        lines.append(
            f"- 工具：`{provenance.get('tool', 'gbyz')} {provenance.get('version', '')}`"
        )
        for name, info in provenance.get("inputs", {}).items():
            lines.append(
                f"- {name}: {_code(info['path'])}；{info['bytes']} B；"
                f"SHA-256 {_code(info['sha256'])}"
            )
        command = provenance.get("reproduce", {}).get("command", "")
        if command:
            lines += ["", "复现命令（在记录时的目录执行）：", "", "```powershell", command, "```"]
    else:
        lines.append("- 未提供文件来源信息（直接调用 render_markdown／verify_snapshots）。")

    lines += [
        "",
        "## 汇总",
        "",
        ", ".join(f"{key}={value}" for key, value in result.get("summary", {}).items()),
        "",
    ]
    return "\n".join(lines)
