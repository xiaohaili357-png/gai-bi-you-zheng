"""Normalize the real remove-R1 response into a W4-compatible wired snapshot."""

import json
from pathlib import Path

from gbyz.snapshot import add_wire_evidence, normalize_netlist_response

HERE = Path(__file__).resolve().parent


def main():
    response = json.loads((HERE / "removed-r1-response.json").read_text(encoding="utf-8"))
    if response.get("ok") is not True:
        raise SystemExit("CLI response is not ok")
    value = response["value"]
    assert value["removed"]["ok"] is True
    assert value["afterSource"]["ok"] is False
    snapshot = normalize_netlist_response(response)
    snapshot = add_wire_evidence(snapshot, {"ok": True, "value": value["wires"]})
    out = HERE / "removed-r1-after.snapshot.json"
    out.write_text(json.dumps(snapshot, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print("wrote", out)
    print("components:", sorted(snapshot["components"]))
    print("gaps:", json.dumps(snapshot.get("gaps", []), ensure_ascii=False))
    print("wires:", len(snapshot.get("wires", [])))


if __name__ == "__main__":
    main()
