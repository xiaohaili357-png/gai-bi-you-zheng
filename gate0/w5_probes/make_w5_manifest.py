"""Build the W5 evidence manifest from files already on disk (read-only)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "gate0" / "evidence" / "w5-manifest.json"


def entry(path: Path) -> dict[str, object]:
    data = path.read_bytes()
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


evidence_names = [
    "w5-bad-unit-verify.json",
    "w5-bad-unit-verify.md",
    "w5-bad-unit-verify.stdout",
    "w5-bad-unit-reopen-verify.json",
    "w5-bad-unit-reopen-verify.stdout",
    "w5-removed-r1-verify.json",
    "w5-removed-r1-verify.md",
    "w5-removed-r1-verify.stdout",
    "w5-removed-r1-reopen-verify.json",
    "w5-removed-r1-reopen-verify.stdout",
    "w5-unittest.txt",
]

probe_dir = ROOT / "gate0" / "w5_probes"
probes = sorted(p for p in probe_dir.iterdir() if p.is_file())
probes.extend(sorted((ROOT / "tests").glob("test_w5_real.py")))
probes.extend(sorted((ROOT / "docs").glob("w5-abnormal-evidence-2026-12-25.md")))

manifest = {
    "schema": "gbyz.w5.evidence-manifest.v0",
    "version": "0.1.0a3",
    "scope": (
        "W5 real API abnormal-response evidence: invalid unit and missing target "
        "component field, over existing 0.1.0a3 verdict code; no code semantic change"
    ),
    "evidence": {name: entry(ROOT / "gate0" / "evidence" / name) for name in evidence_names},
    "probes": {str(p.relative_to(ROOT)).replace("\\", "/"): entry(p) for p in probes},
    "unittest_total": 39,
    "unittest_passed": 39,
    "exit_codes": {
        "W5 bad unit FAIL": 1,
        "W5 bad unit reopen FAIL": 1,
        "W5 removed R1 UNVERIFIED": 2,
        "W5 removed R1 reopen UNVERIFIED": 2,
    },
    "not_counted_attempts": [
        "gate0/w5-missing-name (Name omitted from update properties; editor restored 20k)",
        "gate0/w5-empty-props (properties:{}; editor restored Name 20k)",
    ],
    "note": "W5 writes only in disposable copies; no change to main projects, verdict algorithm or exit codes.",
}
OUT.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"saved: {OUT}  evidence={len(manifest['evidence'])} probes={len(manifest['probes'])}")
