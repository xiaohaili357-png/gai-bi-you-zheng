"""Acceptance contract validation for the first vertical slice."""

from __future__ import annotations

import ast
import json
import math
from pathlib import Path
from typing import Any

from .errors import ContractError
from .units import parse_quantity

CONTRACT_SCHEMA = "gbyz.contract.v0"

_BIN_OPS = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)
_UNARY_OPS = (ast.UAdd, ast.USub)

_TOP_LEVEL_KEYS = frozenset({"schema", "id", "description", "targets", "constraints"})
_TARGET_KEYS = frozenset({"ref", "field", "from", "to"})
_CONSTRAINT_KEYS = frozenset({"id", "expr", "inputs", "range", "description"})


def _is_scalar(value: Any) -> bool:
    return isinstance(value, (str, int, float, bool)) and value is not None


def _reject_unknown_fields(obj: dict[str, Any], allowed: frozenset[str], where: str) -> None:
    """Fail closed on guesses such as ``constrains`` instead of ignoring them."""

    unknown = sorted(str(key) for key in obj if key not in allowed)
    if unknown:
        raise ContractError(
            f"{where} 含未知字段: {', '.join(unknown)}；允许字段: {', '.join(sorted(allowed))}"
        )


def _text(value: Any, where: str) -> str:
    if not _is_scalar(value):
        raise ContractError(f"{where} 必须是标量文本或数值")
    return str(value)


def validate_expression(expr: str) -> None:
    """Allow arithmetic on named values only; no calls or attribute access."""

    if not isinstance(expr, str) or not expr.strip():
        raise ContractError("约束 expr 必须是非空字符串")
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as exc:
        raise ContractError(f"约束表达式语法错误: {exc}") from exc
    allowed = (
        ast.Expression,
        ast.BinOp,
        ast.UnaryOp,
        ast.Name,
        ast.Constant,
        ast.Load,
        *_BIN_OPS,
        *_UNARY_OPS,
    )
    for node in ast.walk(tree):
        if not isinstance(node, allowed):
            raise ContractError(f"约束表达式只允许算术运算和变量，不接受 {type(node).__name__}")
        if isinstance(node, ast.Constant) and (
            isinstance(node.value, bool) or not isinstance(node.value, (int, float))
        ):
            raise ContractError("约束表达式只允许数值常量")
        if isinstance(node, ast.Name) and not node.id.isidentifier():
            raise ContractError("约束变量名不合法")


def validate_contract(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise ContractError("契约顶层必须是 JSON 对象")
    _reject_unknown_fields(data, _TOP_LEVEL_KEYS, "契约顶层")
    if data.get("schema") != CONTRACT_SCHEMA:
        raise ContractError(f"契约 schema 必须是 {CONTRACT_SCHEMA}")
    contract_id = data.get("id")
    if not isinstance(contract_id, str) or not contract_id.strip():
        raise ContractError("契约缺少非空 id")
    if "description" in data and not isinstance(data["description"], str):
        raise ContractError("契约 description 必须是字符串")

    raw_targets = data.get("targets")
    if not isinstance(raw_targets, list) or not raw_targets:
        raise ContractError("契约 targets 必须是非空数组")
    targets: list[dict[str, str]] = []
    for index, raw in enumerate(raw_targets):
        where = f"targets[{index}]"
        if not isinstance(raw, dict):
            raise ContractError(f"{where} 必须是对象")
        _reject_unknown_fields(raw, _TARGET_KEYS, where)
        for key in ("ref", "field", "from", "to"):
            if key not in raw:
                raise ContractError(f"{where} 缺少 {key}")
        targets.append(
            {
                "ref": _text(raw["ref"], f"{where}.ref"),
                "field": _text(raw["field"], f"{where}.field"),
                "from": _text(raw["from"], f"{where}.from"),
                "to": _text(raw["to"], f"{where}.to"),
            }
        )

    constraints: list[dict[str, Any]] = []
    if "constraints" not in data:
        raise ContractError("契约缺少 constraints；没有约束也必须显式写 []")
    raw_constraints = data["constraints"]
    if not isinstance(raw_constraints, list):
        raise ContractError("契约 constraints 必须是数组")
    seen_ids: set[str] = set()
    for index, raw in enumerate(raw_constraints):
        where = f"constraints[{index}]"
        if not isinstance(raw, dict):
            raise ContractError(f"{where} 必须是对象")
        _reject_unknown_fields(raw, _CONSTRAINT_KEYS, where)
        constraint_id = raw.get("id")
        if not isinstance(constraint_id, str) or not constraint_id.strip():
            raise ContractError(f"{where} 缺少非空 id")
        if constraint_id in seen_ids:
            raise ContractError(f"约束 id 重复: {constraint_id}")
        seen_ids.add(constraint_id)
        expr = raw.get("expr")
        validate_expression(expr)
        inputs = raw.get("inputs", {})
        if not isinstance(inputs, dict):
            raise ContractError(f"{where}.inputs 必须是对象")
        if "description" in raw and not isinstance(raw["description"], str):
            raise ContractError(f"{where}.description 必须是字符串")
        for name in inputs:
            if not isinstance(name, str) or not name.isidentifier():
                raise ContractError(f"{where}.inputs 含非法变量名: {name!r}")
        bounds = raw.get("range")
        if not isinstance(bounds, list) or len(bounds) != 2:
            raise ContractError(f"{where}.range 必须是 [下限, 上限]")
        try:
            low, unit = parse_quantity(bounds[0], f"{where}.range[0]")
            high, unit_high = parse_quantity(bounds[1], f"{where}.range[1]")
        except ValueError as exc:
            raise ContractError(str(exc)) from exc
        if unit != unit_high:
            raise ContractError(f"{where}.range 上下限单位不一致: {unit!r} / {unit_high!r}")
        if not (math.isfinite(low) and math.isfinite(high)) or low > high:
            raise ContractError(f"{where}.range 下限必须不大于上限")
        constraints.append(
            {
                "id": constraint_id,
                "expr": expr,
                "inputs": dict(inputs),
                "range": [bounds[0], bounds[1]],
                **({"description": raw["description"]} if "description" in raw else {}),
            }
        )

    result: dict[str, Any] = {
        "schema": CONTRACT_SCHEMA,
        "id": contract_id,
        "targets": targets,
        "constraints": constraints,
    }
    for key in ("description",):
        if key in data:
            result[key] = data[key]
    return result


def load_contract(path: str | Path) -> dict[str, Any]:
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise ContractError(f"无法读取契约 {path}: {exc}") from exc
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ContractError(f"契约 {path} 不是合法 JSON: {exc}") from exc
    return validate_contract(data)
