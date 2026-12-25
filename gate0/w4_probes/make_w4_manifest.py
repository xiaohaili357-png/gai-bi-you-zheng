"""Build the W4 evidence manifest from files already on disk (read-only)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "gate0" / "evidence" / "w4-manifest.json"


def entry(path: Path) -> dict[str, object]:
    data = path.read_bytes()
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


evidence_names = [
    "w4-ac01-pass.json",
    "w4-ac01-pass.md",
    "w4-ac02-merge2-fail.json",
    "w4-ac02-merge2-fail.md",
    "w4-extra-wire-fail.json",
    "w4-extra-wire-fail.md",
    "w4-missing-wires-unverified.json",
    "w4-old-a2-extra-wire-false-pass.json",
    "w4-unittest.txt",
    "w4-demo-transcript.txt",
    "w4-mcp-smoke.txt",
]
probe_globs = [
    "wires-*.json",
    "read-wires.js",
    "build_wired_snapshots.py",
]
probes = []
for pattern in probe_globs:
    probes.extend(sorted((ROOT / "gate0" / "w4_probes").glob(pattern)))
probes.extend(sorted((ROOT / "gate0" / "w4_probes" / "snapshots").glob("*.snapshot.json")))

manifest = {
    "schema": "gbyz.w4.evidence-manifest.v0",
    "version": "0.1.0a3",
    "scope": (
        "W4 wire-aware snapshot and fail-closed missing-wire handling over existing real "
        "EDA evidence; no new EDA write or electrical conclusion"
    ),
    "evidence": {name: entry(ROOT / "gate0" / "evidence" / name) for name in evidence_names},
    "probes": {str(p.relative_to(ROOT)).replace("\\", "/"): entry(p) for p in probes},
    "unittest_total": 36,
    "unittest_passed": 36,
    "exit_codes": {
        "AC-01 W4 PASS": 0,
        "AC-02 W4 merge2 FAIL": 1,
        "extra wire FAIL": 1,
        "missing wires UNVERIFIED": 2,
        "old-a2 extra wire false PASS": 0,
    },
    "note": "No new EDA write in W4; old W1-W3 snapshots are preserved as historical evidence.",
}
OUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"saved: {OUT}  evidence={len(manifest['evidence'])} probes={len(manifest['probes'])}")
