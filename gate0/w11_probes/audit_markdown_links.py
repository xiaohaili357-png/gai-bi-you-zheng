"""W11 read-only audit of relative Markdown links in the reviewer-facing docs."""

from __future__ import annotations

import re
from pathlib import Path


DOCS = [
    "README.md",
    "docs/acceptance.md",
    "SUBMISSION_CHECKLIST.md",
    "demo/README.md",
]


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    total = 0
    missing_total = 0
    lines = ["W11 Markdown link audit | 2026-12-25 | read-only"]
    for name in DOCS:
        doc = root / name
        text = doc.read_text(encoding="utf-8")
        links = re.findall(r"\[[^\]]*\]\(([^)]+)\)", text)
        checked = 0
        missing: list[str] = []
        for raw in links:
            link = raw.strip()
            if link.startswith("<") and link.endswith(">"):
                link = link[1:-1]
            if link.startswith(("http:", "https:", "#", "mailto:")):
                continue
            target = (doc.parent / link.split("#", 1)[0]).resolve()
            checked += 1
            if not target.exists():
                missing.append(link)
        total += checked
        missing_total += len(missing)
        lines.append(
            f"{name}: relative_links_checked={checked} missing={len(missing)} "
            f"all_markdown_links={len(links)}"
        )
        for item in sorted(set(missing)):
            lines.append(f"  MISSING: {item}")
    lines.append(
        f"W11 LINK AUDIT: {'OK' if missing_total == 0 else 'FAILED'} | "
        f"checked={total} missing={missing_total}"
    )
    out = root / "gate0" / "evidence" / "w11-link-audit.txt"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0 if missing_total == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
