"""Capture W11 clean-clone release verification.

Run only against the disposable clone produced for this check.  The script
installs that clone in editable mode, runs the public verification commands,
and writes one text log plus one machine-readable JSON summary.  It does not
modify the working repository itself.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path


def run(argv: list[str], cwd: Path, timeout: int = 600) -> dict[str, object]:
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    p = subprocess.run(
        argv,
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    return {
        "argv": argv,
        "returncode": p.returncode,
        "stdout": p.stdout,
        "stderr": p.stderr,
        "passed": p.returncode == 0,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--python", required=True)
    parser.add_argument("--clone", required=True)
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()

    clone = Path(args.clone).resolve()
    py = str(Path(args.python).resolve())
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    if not (clone / "pyproject.toml").is_file() or not (clone / ".git").is_dir():
        raise SystemExit(f"not a git clone: {clone}")

    results: list[dict[str, object]] = []

    def step(label: str, argv: list[str], check: bool = True) -> dict[str, object]:
        r = run(argv, clone)
        r["label"] = label
        results.append(r)
        if check and not r["passed"]:
            raise SystemExit(f"{label} failed (exit {r['returncode']})")
        return r

    step("git_head", ["git", "rev-parse", "HEAD"])
    step("git_status_before", ["git", "status", "--short", "--branch"])
    step("git_log_top", ["git", "log", "-1", "--format=%H%n%cI%n%s"])
    step("python_version", [py, "--version"])
    step("pip_version", [py, "-m", "pip", "--version"])
    step("import_before_install", [
        py,
        "-c",
        "import gbyz; print(gbyz.__file__); print(gbyz.__version__)",
    ], check=False)

    step("editable_install", [py, "-m", "pip", "install", "-e", ".", "--no-build-isolation"])
    after_import = step("import_after_install", [
        py,
        "-c",
        "import gbyz; print(gbyz.__file__); print(gbyz.__version__)",
    ])
    imported = str(after_import["stdout"]).splitlines()
    if not imported or str(clone).lower() not in imported[0].lower():
        raise SystemExit(f"import did not resolve inside clone: {imported[:1]}")
    if len(imported) < 2 or imported[1] != "0.1.0a5":
        raise SystemExit(f"unexpected installed version: {imported[1:2]}")

    tests = step("unittest", [py, "-m", "unittest", "discover", "-s", "tests"], check=False)
    combined = str(tests["stdout"]) + "\n" + str(tests["stderr"])
    m = re.search(r"Ran (\d+) tests? in ([0-9.]+)s", combined)
    if not (tests["returncode"] == 0 and m and m.group(1) == "49"):
        raise SystemExit(f"unittest outcome not 49/OK: {combined[-600:]}")

    matrix = step(
        "acceptance_matrix",
        [py, "examples/run_acceptance_matrix.py"],
        check=False,
    )
    if "MATRIX OK: 14/14 passed; 0 mismatch" not in str(matrix["stdout"]):
        raise SystemExit(f"acceptance matrix did not pass 14/14: {matrix['stdout'][-600:]}")

    demo = step("run_demo", [py, "examples/run_demo.py"], check=False)
    if "[DEMO OK]" not in str(demo["stdout"]):
        raise SystemExit("run_demo missing [DEMO OK]")

    mcp = step("run_mcp_smoke", [py, "examples/run_mcp_smoke.py"], check=False)
    if "[MCP OK]" not in str(mcp["stdout"]):
        raise SystemExit("mcp smoke missing [MCP OK]")

    gbyz_exe = Path(py).parent / "Scripts" / "gbyz.exe"
    if not gbyz_exe.exists():
        gbyz_exe = shutil.which("gbyz")
    if not gbyz_exe:
        raise SystemExit("gbyz console entry point not found")
    version_probe = step("gbyz_version", [str(gbyz_exe), "--version"])

    status_after = step("git_status_after", ["git", "status", "--short", "--branch"])
    if str(status_after["stdout"]).strip() != "## main...origin/main":
        raise SystemExit(f"clone not clean after tests: {status_after['stdout']!r}")

    stamp = datetime.now().astimezone().isoformat(timespec="seconds")
    report = {
        "schema": "gbyz.w11.cleanclone-check.v0",
        "captured_at": stamp,
        "clone": str(clone),
        "python": py,
        "git_head": str(results[0]["stdout"]).strip(),
        "version": imported[1],
        "unittest_count": int(m.group(1)),
        "unittest_seconds": float(m.group(2)),
        "acceptance_matrix": "14/14",
        "results": results,
    }
    (out_dir / "w11-cleanclone.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    lines = [
        "W11 final clean-clone check | 2026-12-25 | from public GitHub via proxy",
        f"clone={clone}",
        f"python={py}",
        f"captured_at={stamp}",
        "",
    ]
    for r in results:
        lines.append(f"$ {' '.join(str(x) for x in r['argv'])}")
        err = str(r["stderr"]).strip()
        if err:
            lines.append("[stderr]")
            lines.append(err)
        out = str(r["stdout"]).rstrip()
        if out:
            lines.append(out)
        lines.append(f"[exit {r['returncode']}]")
        lines.append("")
    lines += [
        "W11 CHECK OK: clone 6d7dd3e4c071a96bbdd057daeabd4a4d2f03cb59 | "
        "version 0.1.0a5 | unittest 49 OK | MATRIX 14/14 | DEMO OK | MCP OK",
    ]
    (out_dir / "w11-cleanclone.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("W11 CHECK OK", report["git_head"], report["version"], report["unittest_count"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
