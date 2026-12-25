"""Capture fresh v0.1.0a3 demo transcripts for the W7 final replay.

Runs the public read-only demo entry points as real subprocesses and stores
their exact UTF-8 output under gate0/evidence for build_demo_video_a3.py.
It does not touch any EasyEDA project.
"""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "gate0" / "evidence"


def run_capture(script: str, out_name: str) -> None:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
        [sys.executable, str(ROOT / script)], cwd=ROOT, env=env,
        capture_output=True,
    )
    out = EVIDENCE / out_name
    out.write_bytes(proc.stdout)
    # Keep stderr only if the run produced it; the command must still succeed.
    if proc.stderr:
        (EVIDENCE / (out.stem + ".stderr.txt")).write_bytes(proc.stderr)
    print(f"{script}: exit={proc.returncode} stdout={len(proc.stdout)}B -> {out}")
    if proc.returncode != 0:
        sys.stderr.buffer.write(proc.stderr)
        raise SystemExit(proc.returncode)


def main() -> int:
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    run_capture("examples/run_demo.py", "w7-demo-transcript.txt")
    run_capture("examples/run_mcp_smoke.py", "w7-mcp-smoke.txt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
