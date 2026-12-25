"""Normalize the official JLCEDA netlist JSON into a small stable snapshot.

Only evidence-bearing fields are kept. Page timestamps and other volatile
presentation fields are intentionally excluded from the comparison view.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .errors import SnapshotFormatError

SNAPSHOT_SCHEMA = "gbyz.snapshot.v0"

# Contract-facing field names -> actual JLCEDA netlist component-property keys.
FIELD_ALIASES = {
    "value": "Name",
    "device": "DeviceName",
    "footprint": "FootprintName",
    "description": "Description",
}


def _gap(path: str, message: str) -> dict[str, str]:
    return {"path": path, "message": message}


def _empty_snapshot(source: dict[str, Any], gaps: list[dict[str, str]]) -> dict[str, Any]:
    return {"schema": SNAPSHOT_SCHEMA, "source": source, "components": {}, "gaps": gaps}


def read_json(path: str | Path) -> Any:
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise SnapshotFormatError(f"无法读取 JSON 文件 {path}: {exc}") from exc
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise SnapshotFormatError(f"{path} 不是合法 JSON: {exc}") from exc


def _source_from_info(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        return {}
    info = value.get("info")
    if not isinstance(info, dict):
        return {}
    keys = ("documentType", "uuid", "tabId", "parentProjectUuid")
    return {k: info[k] for k in keys if isinstance(info.get(k), (str, int, float, bool))}


def _cli_failure_message(payload: Any) -> str:
    logs = payload.get("logs", "") if isinstance(payload, dict) else ""
    if isinstance(logs, list):
        logs = " ".join(str(part) for part in logs)
    if not isinstance(logs, str):
        logs = str(logs)
    logs = " ".join(logs.split())
    if logs:
        return logs[:500]
    error = payload.get("error") if isinstance(payload, dict) else None
    if isinstance(error, dict):
        code = str(error.get("code") or "").strip()
        message = str(error.get("message") or "").strip()
        detail = ": ".join(part for part in (code, message) if part)
        if detail:
            return detail[:500]
    return "无错误日志"


def normalize_netlist_response(payload: Any) -> dict[str, Any]:
    """Return a normalized snapshot, including explicit evidence gaps.

    Invalid transport/JSON structure raises SnapshotFormatError. A structurally
    valid response that simply did not produce usable netlist data is returned
    as a snapshot with ``gaps``, so the evaluator can say UNVERIFIED rather
    than confusing unavailable evidence with a design failure.
    """

    if not isinstance(payload, dict):
        raise SnapshotFormatError("网表响应顶层必须是 JSON 对象")

    source = _source_from_info(payload.get("value"))
    if payload.get("ok") is not True:
        return _empty_snapshot(
            source,
            [_gap("$response.ok", f"CLI 未返回成功回执: {_cli_failure_message(payload)}")],
        )

    value = payload.get("value")
    if not isinstance(value, dict):
        return _empty_snapshot(source, [_gap("$response.value", "响应缺少 value 对象")])

    raw = value.get("jlceda")
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return _empty_snapshot(
            source, [_gap("$response.value.jlceda", "官方 JLCEDA 网表字段缺失或为空")]
        )
    if isinstance(raw, str):
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise SnapshotFormatError(
                f"value.jlceda 是字符串但不是合法 JSON: {exc}"
            ) from exc
    elif isinstance(raw, dict):
        parsed = raw
    else:
        raise SnapshotFormatError("value.jlceda 必须是 JSON 字符串或对象")

    if not isinstance(parsed, dict) or not isinstance(parsed.get("components"), dict):
        return _empty_snapshot(
            source, [_gap("$response.value.jlceda.components", "网表缺少 components 映射")]
        )

    gaps: list[dict[str, str]] = []
    components: dict[str, dict[str, Any]] = {}
    raw_components = parsed["components"]
    for uid in sorted(raw_components, key=str):
        raw_comp = raw_components[uid]
        if not isinstance(raw_comp, dict):
            gaps.append(_gap(f"$components.{uid}", "元件记录不是对象，已跳过"))
            continue
        raw_props = raw_comp.get("props")
        if not isinstance(raw_props, dict):
            gaps.append(_gap(f"$components.{uid}.props", "元件缺少 props 对象"))
            continue
        designator = raw_props.get("Designator")
        if not isinstance(designator, str) or not designator:
            gaps.append(_gap(f"$components.{uid}.props.Designator", "元件缺少 Designator"))
            continue
        if designator in components:
            raise SnapshotFormatError(f"网表中位号重复: {designator}")

        props: dict[str, Any] = {}
        for key in sorted(raw_props, key=str):
            item = raw_props[key]
            text_key = str(key)
            if item is None:
                props[text_key] = None
                gaps.append(
                    _gap(
                        f"components.{designator}.props.{text_key}",
                        f"元件 {designator} 的属性 {text_key} 为 null",
                    )
                )
            elif isinstance(item, (str, int, float, bool)):
                props[text_key] = item
            else:
                # Preserve unexpected structured content stably; this does not
                # by itself make a required scalar field unavailable.
                props[text_key] = json.dumps(
                    item, ensure_ascii=False, sort_keys=True, separators=(",", ":")
                )

        raw_pins = raw_comp.get("pinInfoMap")
        pins: dict[str, dict[str, Any]] = {}
        if not isinstance(raw_pins, dict):
            gaps.append(
                _gap(f"$components.{uid}.pinInfoMap", f"元件 {designator} 缺少引脚网表映射")
            )
        else:
            for pin_key in sorted(raw_pins, key=str):
                raw_pin = raw_pins[pin_key]
                if not isinstance(raw_pin, dict):
                    gaps.append(
                        _gap(
                            f"components.{designator}.pins.{pin_key}",
                            "引脚记录不是对象",
                        )
                    )
                    continue
                number = raw_pin.get("number", pin_key)
                number_text = str(number)
                net = raw_pin.get("net")
                name = raw_pin.get("name", "")
                pins[number_text] = {"name": str(name), "net": net}
                if "net" not in raw_pin or (net is not None and not isinstance(net, str)):
                    gaps.append(
                        _gap(
                            f"components.{designator}.pins.{number_text}.net",
                            f"引脚 {designator}.{number_text} 缺少可用的网络字段",
                        )
                    )

        components[designator] = {"props": props, "pins": pins}

    return {
        "schema": SNAPSHOT_SCHEMA,
        "source": source,
        "components": {key: components[key] for key in sorted(components)},
        "gaps": gaps,
    }


def _validate_normalized(snapshot: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(snapshot.get("components"), dict):
        raise SnapshotFormatError("规范化快照缺少 components 对象")
    for ref, comp in snapshot["components"].items():
        if not isinstance(comp, dict) or not isinstance(comp.get("props"), dict):
            raise SnapshotFormatError(f"规范化快照的 {ref} 缺少 props")
        if not isinstance(comp.get("pins", {}), dict):
            raise SnapshotFormatError(f"规范化快照的 {ref}.pins 必须是对象")
    gaps = snapshot.get("gaps", [])
    if not isinstance(gaps, list):
        raise SnapshotFormatError("规范化快照的 gaps 必须是列表")
    return snapshot


def load_snapshot(path: str | Path) -> dict[str, Any]:
    """Load either an official netlist response or a normalized snapshot."""

    payload = read_json(path)
    if isinstance(payload, dict) and payload.get("schema") == SNAPSHOT_SCHEMA:
        return _validate_normalized(payload)
    return normalize_netlist_response(payload)
