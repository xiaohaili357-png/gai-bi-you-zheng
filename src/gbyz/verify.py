"""Deterministic v0.1 evaluator: contracts, two snapshots, four verdict inputs."""

from __future__ import annotations

import ast
import json
import math
import re
from typing import Any, Callable

from .contract import validate_contract, validate_expression
from .report import build_diagnosis
from .snapshot import FIELD_ALIASES, SNAPSHOT_SCHEMA
from .units import parse_quantity, parse_resistance

RESULT_SCHEMA = "gbyz.result.v0"
EXIT_CODES = {"PASS": 0, "FAIL": 1, "UNVERIFIED": 2, "ERROR": 3}
_MISSING = object()


def _path_for(ref: str, field: str) -> str:
    actual = FIELD_ALIASES.get(field, field)
    return f"components.{ref}.props.{actual}"


def flatten_snapshot(snapshot: dict[str, Any]) -> dict[str, Any]:
    """Flatten selected snapshot values to stable dot-paths for diffing."""

    flat: dict[str, Any] = {}
    for ref, comp in sorted(snapshot.get("components", {}).items()):
        props = comp.get("props", {})
        for key in sorted(props, key=str):
            flat[f"components.{ref}.props.{key}"] = props[key]
        for pin in sorted(comp.get("pins", {}), key=str):
            pin_data = comp["pins"][pin]
            flat[f"components.{ref}.pins.{pin}.name"] = pin_data.get("name", "")
            flat[f"components.{ref}.pins.{pin}.net"] = pin_data.get("net")
    for wire in snapshot.get("wires", []):
        wire_id = wire["id"]
        flat[f"wires.{wire_id}.net"] = wire.get("net", "")
        flat[f"wires.{wire_id}.points"] = wire.get("points")
    return flat


def _network_members(snapshot: dict[str, Any]) -> dict[str, list[str]]:
    nets: dict[str, list[str]] = {}
    for ref, comp in sorted(snapshot.get("components", {}).items()):
        for pin in sorted(comp.get("pins", {}), key=str):
            net = comp["pins"][pin].get("net")
            if net is None or net == "":
                continue  # an unconnected pin does not create a named net
            nets.setdefault(str(net), []).append(f"{ref}.{pin}")
    return {name: sorted(members) for name, members in sorted(nets.items())}


def _value_at(flat: dict[str, Any], path: str) -> Any:
    return flat.get(path, _MISSING)


def _short(value: Any) -> str:
    if value is _MISSING:
        return "<缺失>"
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _apply_bin(op: ast.operator, left: float, right: float) -> float:
    if isinstance(op, ast.Add):
        return left + right
    if isinstance(op, ast.Sub):
        return left - right
    if isinstance(op, ast.Mult):
        return left * right
    if isinstance(op, ast.Div):
        if right == 0:
            raise ZeroDivisionError("除以零")
        return left / right
    if isinstance(op, ast.Pow):
        if abs(right) > 1000:
            raise OverflowError("指数过大")
        value = left**right
        if isinstance(value, complex):
            # Python returns a complex number for e.g. (-1) ** 0.5. This is
            # not a real-valued constraint result; leave it as an evaluation
            # gap (UNVERIFIED) instead of letting a TypeError escape as an
            # internal-error response.
            raise ValueError("乘方结果为非实数（负数不能取非整数次幂）")
        return value
    raise ValueError(f"不支持的运算符 {type(op).__name__}")


def _eval_ast(node: ast.AST, env: dict[str, float]) -> float:
    if isinstance(node, ast.Expression):
        return _eval_ast(node.body, env)
    if isinstance(node, ast.Constant):
        return float(node.value)
    if isinstance(node, ast.Name):
        if node.id not in env:
            raise KeyError(node.id)
        return float(env[node.id])
    if isinstance(node, ast.BinOp):
        return _apply_bin(node.op, _eval_ast(node.left, env), _eval_ast(node.right, env))
    if isinstance(node, ast.UnaryOp):
        operand = _eval_ast(node.operand, env)
        if isinstance(node.op, ast.USub):
            return -operand
        if isinstance(node.op, ast.UAdd):
            return operand
    raise ValueError(f"不支持的表达式节点 {type(node).__name__}")


def _input_names(expr: str) -> list[str]:
    tree = ast.parse(expr, mode="eval")
    return sorted({node.id for node in ast.walk(tree) if isinstance(node, ast.Name)})


def _constraint_env(
    after: dict[str, Any],
    inputs: dict[str, Any],
    gap_sink: Callable[[str, str], None],
) -> dict[str, float]:
    """Resolve contract inputs and every resistance-like component Name."""

    env: dict[str, float] = {}
    for ref, comp in sorted(after.get("components", {}).items()):
        raw = comp.get("props", {}).get("Name")
        try:
            env[ref] = parse_resistance(raw)
        except ValueError:
            # A non-numeric label (e.g. a test point name) is fine unless a
            # constraint actually references it; that is reported by caller.
            pass
    for name, raw in sorted(inputs.items()):
        try:
            value, _unit = parse_quantity(raw, f"契约输入 {name}")
        except ValueError as exc:
            gap_sink(f"constraint.inputs.{name}", f"输入变量 {name} 无法换算: {exc}")
            env.pop(name, None)
            continue
        if name in env:
            gap_sink(
                f"constraint.inputs.{name}",
                f"输入变量 {name} 与元件位号同名，无法确定取值",
            )
            env.pop(name, None)
            continue
        env[name] = value
    return env


def verify_snapshots(
    before: dict[str, Any],
    after: dict[str, Any],
    contract_data: Any,
) -> dict[str, Any]:
    """Evaluate *after* against *before* under an acceptance contract.

    Priority: any confirmed violation -> FAIL; else any missing evidence ->
    UNVERIFIED; else PASS. Malformed contracts raise ContractError.
    """

    contract = validate_contract(contract_data)
    if before.get("schema") != SNAPSHOT_SCHEMA or after.get("schema") != SNAPSHOT_SCHEMA:
        raise ValueError("verify_snapshots 需要 gbyz.snapshot.v0 快照")

    flat_before = flatten_snapshot(before)
    flat_after = flatten_snapshot(after)
    violations: list[dict[str, Any]] = []
    missing: list[dict[str, Any]] = []
    targets_result: list[dict[str, Any]] = []
    constraints_result: list[dict[str, Any]] = []
    allowed_paths: set[str] = set()

    for side, snapshot in (("before", before), ("after", after)):
        if "wires" not in snapshot:
            missing.append(
                {
                    "side": side,
                    "path": "$wires",
                    "message": "快照缺少导线证据（wires），无法确认是否存在未授权走线",
                }
            )

    for gap in before.get("gaps", []):
        missing.append({"side": "before", **gap})
    for gap in after.get("gaps", []):
        missing.append({"side": "after", **gap})

    # 1) Declared target changes.
    for target in contract["targets"]:
        path = _path_for(target["ref"], target["field"])
        allowed_paths.add(path)
        before_value = _value_at(flat_before, path)
        after_value = _value_at(flat_after, path)
        item = {
            **target,
            "path": path,
            "before": None if before_value is _MISSING else before_value,
            "after": None if after_value is _MISSING else after_value,
        }
        if before_value is _MISSING or after_value is _MISSING:
            item["status"] = "UNVERIFIED"
            item["reason"] = "目标字段在快照中缺失"
            if before_value is _MISSING:
                missing.append(
                    {
                        "side": "before",
                        "path": path,
                        "message": f"缺少目标字段 {target['ref']}.{target['field']}",
                    }
                )
            if after_value is _MISSING:
                missing.append(
                    {
                        "side": "after",
                        "path": path,
                        "message": f"缺少目标字段 {target['ref']}.{target['field']}",
                    }
                )
        elif before_value != target["from"]:
            item["status"] = "FAIL"
            item["reason"] = "改前值与契约 from 不一致"
            violations.append(
                {
                    "code": "target_baseline_mismatch",
                    "path": path,
                    "message": (
                        f"{target['ref']}.{target['field']} 改前值 {_short(before_value)}"
                        f" 与契约 from {_short(target['from'])} 不一致"
                    ),
                }
            )
        elif after_value != target["to"]:
            item["status"] = "FAIL"
            item["reason"] = "改后值未达到契约 to"
            violations.append(
                {
                    "code": "target_not_met",
                    "path": path,
                    "message": (
                        f"{target['ref']}.{target['field']} 改后值 {_short(after_value)}"
                        f" 未达到契约 to {_short(target['to'])}"
                    ),
                }
            )
        else:
            item["status"] = "PASS"
            item["reason"] = "目标变化符合契约"
        targets_result.append(item)

    # 2) Any other field/net/component difference is outside the contract.
    changed: list[dict[str, Any]] = []
    unexpected: list[dict[str, Any]] = []
    if not missing:
        before_refs = set(before.get("components", {}))
        after_refs = set(after.get("components", {}))
        for ref in sorted(after_refs - before_refs):
            item = {"path": f"components.{ref}", "before": _MISSING, "after": "present"}
            unexpected.append({"kind": "component_added", **item})
        for ref in sorted(before_refs - after_refs):
            item = {"path": f"components.{ref}", "before": "present", "after": _MISSING}
            unexpected.append({"kind": "component_removed", **item})
        for path in sorted(set(flat_before) | set(flat_after)):
            before_value = _value_at(flat_before, path)
            after_value = _value_at(flat_after, path)
            if before_value == after_value:
                continue
            record = {
                "path": path,
                "before": None if before_value is _MISSING else before_value,
                "after": None if after_value is _MISSING else after_value,
            }
            changed.append(record)
            if path in allowed_paths:
                continue
            unexpected.append({"kind": "unexpected_change", **record})
            violations.append(
                {
                    "code": "unexpected_change",
                    "path": path,
                    "message": (
                        f"契约未允许的字段变化: {path}: "
                        f"{_short(before_value)} -> {_short(after_value)}"
                    ),
                }
            )
    else:
        # Still provide the raw changed list for transparent diagnostics,
        # but do not convert an incomplete comparison into a confirmed FAIL.
        for path in sorted(set(flat_before) | set(flat_after)):
            before_value = _value_at(flat_before, path)
            after_value = _value_at(flat_after, path)
            if before_value != after_value:
                changed.append(
                    {
                        "path": path,
                        "before": None if before_value is _MISSING else before_value,
                        "after": None if after_value is _MISSING else after_value,
                    }
                )

    net_changes: list[dict[str, Any]] = []
    if not missing:
        before_nets = _network_members(before)
        after_nets = _network_members(after)
        for net in sorted(set(before_nets) | set(after_nets)):
            before_members = set(before_nets.get(net, []))
            after_members = set(after_nets.get(net, []))
            added = sorted(after_members - before_members)
            removed = sorted(before_members - after_members)
            if added or removed:
                net_changes.append({"net": net, "added": added, "removed": removed})
                # The pin.net leaf diff above already produced a violation for
                # the same evidence. Add a readable merge-focused record.
                violations.append(
                    {
                        "code": "net_membership_changed",
                        "path": f"net.{net}",
                        "message": (
                            f"网络 {net} 成员变化: 新增 {added or '无'}; 移除 {removed or '无'}"
                        ),
                    }
                )

    # 3) Deterministic constraint checks (arithmetic only, no eval()).
    for constraint in contract["constraints"]:
        expr = constraint["expr"]
        validate_expression(expr)
        names = _input_names(expr)
        # Parsed numeric bounds are derived, not persisted into the contract.
        # Keeping the validated contract raw-shaped makes validation idempotent.
        low, unit = parse_quantity(constraint["range"][0], f"constraint.{constraint['id']}.range[0]")
        high, _ = parse_quantity(constraint["range"][1], f"constraint.{constraint['id']}.range[1]")

        def add_gap(path: str, message: str) -> None:
            missing.append(
                {"side": "after", "path": f"constraint.{constraint['id']}.{path}", "message": message}
            )

        env = _constraint_env(after, constraint["inputs"], add_gap)
        result_item: dict[str, Any] = {
            "id": constraint["id"],
            "expr": expr,
            "range": [low, high],
            "unit": unit,
            "value": None,
            "status": "UNVERIFIED",
        }
        absent = [name for name in names if name not in env]
        if absent:
            for name in absent:
                add_gap(
                    f"variable.{name}",
                    f"约束 {constraint['id']} 的变量 {name} 没有可换算的数值",
                )
            result_item["message"] = f"缺少可换算变量: {', '.join(absent)}"
            constraints_result.append(result_item)
            continue
        try:
            value = _eval_ast(ast.parse(expr, mode="eval"), env)
            if not math.isfinite(value):
                raise OverflowError("结果不是有限数值")
        except (ZeroDivisionError, OverflowError, ValueError) as exc:
            add_gap(f"evaluation", f"约束 {constraint['id']} 无法计算: {exc}")
            result_item["message"] = f"约束无法计算: {exc}"
            constraints_result.append(result_item)
            continue
        result_item["value"] = value
        result_item["variables"] = {name: env[name] for name in names}
        substitution = expr
        for name in sorted(names, key=len, reverse=True):
            substitution = re.sub(
                rf"\b{re.escape(name)}\b", f"{env[name]:.12g}", substitution
            )
        result_item["substitution"] = (
            f"{substitution} = {value:.12g} {unit}"
        )
        if value < low - 1e-12 or value > high + 1e-12:
            result_item["status"] = "FAIL"
            result_item["message"] = (
                f"{constraint['id']} = {value:.12g} {unit} 不在 "
                f"[{low:.12g}, {high:.12g}] {unit} 内"
                f"（{result_item['substitution']}）"
            )
            violations.append(
                {
                    "code": "constraint_failed",
                    "path": f"constraint.{constraint['id']}",
                    "message": result_item["message"],
                }
            )
        else:
            result_item["status"] = "PASS"
            result_item["message"] = (
                f"{constraint['id']} = {value:.12g} {unit} 在 "
                f"[{low:.12g}, {high:.12g}] {unit} 内"
                f"（{result_item['substitution']}）"
            )
        constraints_result.append(result_item)

    if violations:
        verdict = "FAIL"
    elif missing:
        verdict = "UNVERIFIED"
    else:
        verdict = "PASS"

    result = {
        "schema": RESULT_SCHEMA,
        "contract_id": contract["id"],
        "verdict": verdict,
        "exit_code": EXIT_CODES[verdict],
        "summary": {
            "targets": len(targets_result),
            "targets_failed": sum(1 for item in targets_result if item["status"] == "FAIL"),
            "constraints": len(constraints_result),
            "constraints_failed": sum(1 for item in constraints_result if item["status"] == "FAIL"),
            "unexpected_changes": len(unexpected),
            "missing_evidence": len(missing),
            "violations": len(violations),
        },
        "targets": targets_result,
        "diff": {
            "allowed_target_paths": sorted(allowed_paths),
            "changed": changed,
            "unexpected": unexpected,
            "net_membership_changes": net_changes,
            "wire_changes": [
                item for item in changed if str(item.get("path", "")).startswith("wires.")
            ],
        },
        "constraints": constraints_result,
        "violations": violations,
        "missing_evidence": missing,
        "evidence": {
            "before": before.get("source", {}),
            "after": after.get("source", {}),
        },
    }
    result["diagnosis"] = build_diagnosis(result)
    return result
