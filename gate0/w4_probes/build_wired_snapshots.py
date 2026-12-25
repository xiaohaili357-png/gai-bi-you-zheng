"""Attach real W4 wire evidence to immutable W1 snapshots (new files only).

Run from the repository root.  Existing W1 snapshot files are not modified.
"""

import json
from pathlib import Path

from gbyz.snapshot import add_wire_evidence, load_snapshot, read_json

ROOT = Path(__file__).resolve().parents[2]
W1 = ROOT / "gate0" / "w1_probes"
PROBES = ROOT / "gate0" / "probes"
OUT = Path(__file__).resolve().parent / "snapshots"


def write(name, snapshot, wire_name):
    result = add_wire_evidence(snapshot, read_json(OUT.parent / wire_name))
    path = OUT / name
    path.write_text(
        json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    print(name, len(result.get("wires", [])), len(result.get("gaps", [])))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    # Before/after AC-01: wire sets are equal; only R1.Name should differ.
    write("before.snapshot.json", load_snapshot(W1 / "v1-before.snapshot.json"), "wires-ac03.json")
    write("after.snapshot.json", load_snapshot(PROBES / "netlist-v1-after.json"), "wires-after.json")
    write(
        "after-reopened.snapshot.json",
        load_snapshot(PROBES / "reopen-netlist-v1-after.json"),
        "wires-after.json",
    )
    # W1 AC-02: real merge changed pin nets and collapsed the wire groups.
    write(
        "merge2-after.snapshot.json",
        load_snapshot(W1 / "w1-merge2-reopen.snapshot.json"),
        "wires-merge2.json",
    )
    # W4 rep0ducer: extra source-added wire, pin nets unchanged in W1 evidence.
    write(
        "extra-wire-after.snapshot.json",
        load_snapshot(W1 / "w1-merge-after.snapshot.json"),
        "wires-merge.json",
    )


if __name__ == "__main__":
    main()
