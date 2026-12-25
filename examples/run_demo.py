#!/usr/bin/env python3
"""可重复运行的改必有证演示入口：三态判定 + 独立错误路径。

只读取仓库内已经存在的 W1 快照与契约，不访问网络、不写 EDA 工程。
在仓库根目录运行 ``python examples/run_demo.py``；全部符合预期时退出 0。
"""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
BEFORE_V1 = "gate0/probes/netlist-v1-before.json"
BEFORE_W1 = "gate0/w1_probes/v1-before.snapshot.json"
CONTRACT = "examples/contracts/gate0-ac01.json"

CASES = [
    (
        "AC-01 · 真实改值：R1 10k -> 20k，改前/改后已重开取证",
        0,
        ["verify", "--before", BEFORE_V1, "--after", "gate0/probes/reopen-netlist-v1-after.json",
         "--contract", CONTRACT, "--format", "text"],
        "PASS",
    ),
    (
        "AC-02 · 真实误接线：DIV_MID 被并入 VIN（目标/约束都 PASS，保护项仍拦下）",
        1,
        ["verify", "--before", BEFORE_W1, "--after", "gate0/w1_probes/w1-merge2-reopen.snapshot.json",
         "--contract", CONTRACT, "--format", "text"],
        "FAIL",
    ),
    (
        "AC-04 · 真实 CLI 超时：REQUEST_TIMEOUT，没有足够证据就不能判通过",
        2,
        ["verify", "--before", BEFORE_W1, "--after", "gate0/w1_probes/w1-ac04-timeout.snapshot.json",
         "--contract", CONTRACT, "--format", "text"],
        "UNVERIFIED",
    ),
    (
        "ERROR · 输入/契约错误独立报告为退出码 3，不混同为设计 FAIL",
        3,
        ["verify", "--before", BEFORE_W1, "--after", "gate0/w1_probes/w1-merge2-reopen.snapshot.json",
         "--contract", "examples/contracts/does-not-exist.json", "--format", "json"],
        "gbyz.error.v0",
    ),
]


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")

    failures = 0
    print("改必有证 · 可重复演示（真实 W1 快照，只读）")
    print(f"仓库根：{ROOT}")
    print("判定边界：exit 0=PASS, 1=FAIL, 2=UNVERIFIED, 3=ERROR")

    for title, expected, args, marker in CASES:
        print("\n" + "=" * 78)
        print(title)
        print("$ gbyz " + " ".join(args))
        proc = subprocess.run(
            [sys.executable, "-m", "gbyz", *args],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        if proc.stdout.strip():
            print(proc.stdout.rstrip())
        if proc.stderr.strip():
            print("[stderr] " + proc.stderr.rstrip())
        ok = proc.returncode == expected and marker in proc.stdout
        if not ok:
            failures += 1
            print(f"[DEMO MISMATCH] expected exit {expected} + marker {marker!r}, got {proc.returncode}")
        else:
            print(f"[DEMO OK] expected exit {proc.returncode}")

    print("\n" + "=" * 78)
    if failures:
        print(f"DEMO FAILED: {failures} case(s) did not match.")
        return 1
    print("DEMO OK: 3 个真实工程判定 + 1 个契约错误路径均符合预期。")
    print("下一步：gbyz verify --help；正式输出可用 --format md 或 json 并保存。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
