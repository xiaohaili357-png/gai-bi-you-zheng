"""Small, deliberately limited SI helpers for the first vertical slice.

These are not a general dimensional-analysis engine. They recognise a small
set of resistance and voltage suffixes and return base SI numbers.
"""

from __future__ import annotations

import math
import re
from typing import Any

_NUMBER = re.compile(
    r"^([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*(.*?)\s*$"
)


def _split(raw: Any, what: str) -> tuple[float, str]:
    if isinstance(raw, bool) or raw is None:
        raise ValueError(f"{what}必须是数值或带单位的文本")
    if isinstance(raw, (int, float)):
        value = float(raw)
        unit = ""
    elif isinstance(raw, str):
        match = _NUMBER.fullmatch(raw.strip())
        if not match:
            raise ValueError(f"{what}无法解析为数值: {raw!r}")
        value = float(match.group(1))
        unit = match.group(2).strip()
    else:
        raise ValueError(f"{what}必须是数值或字符串")
    if not math.isfinite(value):
        raise ValueError(f"{what}不是有限数值")
    return value, unit


def parse_voltage(raw: Any) -> tuple[float, str]:
    """Return (volts, 'V'); a bare number is treated as volts."""

    value, unit = _split(raw, "电压")
    clean = unit.replace(" ", "").replace("μ", "u").replace("µ", "u")
    factors = {
        "": 1.0,
        "V": 1.0,
        "v": 1.0,
        "mV": 1e-3,
        "mv": 1e-3,
        "uV": 1e-6,
        "uv": 1e-6,
    }
    if clean not in factors:
        raise ValueError(f"无法识别的电压单位: {unit!r}")
    result = value * factors[clean]
    if not math.isfinite(result):
        raise ValueError("电压换算结果不是有限数值")
    return result, "V"


def parse_resistance(raw: Any) -> float:
    """Return ohms for common schematic value strings such as 10k or 4.7 kΩ."""

    value, unit = _split(raw, "电阻")
    clean = unit.replace(" ", "").replace("μ", "u").replace("µ", "u")
    upper = clean.upper().replace("Ω", "Ω")
    if clean in {"", "Ω", "ω", "ohm", "ohms", "Ohm", "Ohms", "R", "r"}:
        factor = 1.0
    elif clean in {"k", "K", "kΩ", "KΩ", "kω", "Kω", "kohm", "kOhm", "KOHM", "Kohms"}:
        factor = 1e3
    elif clean in {"M", "MΩ", "Mω", "Meg", "meg", "MEG", "megohm", "MegOhm"}:
        factor = 1e6
    elif clean in {"m", "mΩ", "mω", "milli", "milliohm"}:
        factor = 1e-3
    else:
        raise ValueError(f"无法识别的电阻单位: {unit!r}")
    result = value * factor
    if not math.isfinite(result):
        raise ValueError("电阻换算结果不是有限数值")
    return result


def parse_quantity(raw: Any, what: str = "约束输入") -> tuple[float, str]:
    """Parse a bare number, voltage, or resistance into base SI units."""

    try:
        return parse_voltage(raw)
    except ValueError as voltage_error:
        try:
            return parse_resistance(raw), "Ω"
        except ValueError:
            raise ValueError(
                f"{what}无法解析为数值/单位（{raw!r}）"
            ) from voltage_error

