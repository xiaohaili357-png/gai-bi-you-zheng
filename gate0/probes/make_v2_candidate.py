"""Create a *candidate* v2 from Gate 0 v1 to test two format-validator findings.

This script never edits trial-divider-v1. It copies the whole project, then:
  1. removes the dangling OBJ in the auto-generated A4 frame symbol (plus its
     ELE_PLACEHOLDER slot), because the blob it points to is not in the project;
  2. inserts the missing CANVAS line directly after the SCH_PAGE DOCHEAD.

The candidate is not accepted until the official validator and an editor reopen
both agree. Run from anywhere with Python 3.11.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

GATE0 = Path(__file__).resolve().parent.parent
SRC = GATE0 / "trial-divider-v1"
DST = GATE0 / "trial-divider-v2-candidate"
PAGE = Path("sch") / "Schematic1" / "P1.esch2"
BLOB = "56eab000776c877d1322f55b5cf782d47e0f458623dfd2bbcc2fb4c34ddd8233"
CANVAS = '{"type":"CANVAS","ticket":1,"id":"CANVAS"}||{"originX":0,"originY":0,"yAxisDirection":"up"}|'


def parse_line(line: str) -> tuple[dict, str]:
    left, _, right = line.partition("||")
    if right.endswith("|"):
        right = right[:-1]
    return json.loads(left), right


def main() -> None:
    if DST.exists():
        shutil.rmtree(DST)
    shutil.copytree(SRC, DST)
    p = DST / PAGE
    text = p.read_text(encoding="utf-8")
    lines = text.split("\n")

    dangling = []
    for i, line in enumerate(lines):
        if not line.startswith("{"):
            continue
        left, right = parse_line(line)
        if left.get("type") == "OBJ" and f"blob:{BLOB}" in right:
            dangling.append(i)
    if len(dangling) != 1:
        raise SystemExit(f"expected exactly one dangling OBJ, found {dangling}")
    i_obj = dangling[0]
    # Remove its preceding ELE_PLACEHOLDER (dataType OBJ) as well.
    prev = parse_line(lines[i_obj - 1])[0]
    prev_right = parse_line(lines[i_obj - 1])[1]
    if prev.get("type") != "ELE_PLACEHOLDER" or '"dataType":"OBJ"' not in prev_right:
        raise SystemExit(f"unexpected predecessor at {i_obj - 1}: {prev}")
    del lines[i_obj - 1 : i_obj + 1]

    # Insert CANVAS right after the SCH_PAGE DOCHEAD.
    page_heads = []
    for i, line in enumerate(lines):
        if not line.startswith("{"):
            continue
        left, right = parse_line(line)
        if left.get("type") == "DOCHEAD" and json.loads(right).get("docType") == "SCH_PAGE":
            page_heads.append(i)
    if len(page_heads) != 1:
        raise SystemExit(f"expected one SCH_PAGE dochead, found {page_heads}")
    i_page = page_heads[0]
    if parse_line(lines[i_page + 1])[0].get("type") == "CANVAS":
        raise SystemExit("CANVAS already present; refusing duplicate")
    lines.insert(i_page + 1, CANVAS)

    p.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"wrote candidate {DST}")
    print(f"removed OBJ + placeholder at zero-based lines {i_obj - 1, i_obj}; inserted CANVAS after line {i_page}")
    print(f"page line count changed from {len(text.split(chr(10)))} to {len(lines)}")


if __name__ == "__main__":
    main()
