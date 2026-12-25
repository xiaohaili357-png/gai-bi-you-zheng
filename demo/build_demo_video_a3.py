"""Build the W7 final demo for v0.1.0a3 from real command transcripts.

This is a deterministic *replay* (not a screen recording): every terminal line
comes from w7-demo-transcript.txt or w7-mcp-smoke.txt, both captured from real
subprocess runs of the current a3 checkout. Requires Pillow and ffmpeg.

    python demo/build_demo_video_a3.py --ffmpeg path/to/ffmpeg.exe
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "gate0" / "evidence"
OUT = ROOT / "demo" / "gbyz-v0.1.0a3-demo.mp4"
COVER = ROOT / "demo" / "gbyz-v0.1.0a3-demo-cover.png"

W, H, FPS = 1280, 720, 15
BG_TOP = (9, 24, 39)
BG_BOT = (5, 14, 25)
WHITE = (234, 242, 250)
MUTED = (142, 165, 187)
CYAN = (69, 207, 232)
GREEN = (99, 222, 147)
RED = (255, 121, 130)
AMBER = (245, 194, 90)
GRAY = (172, 184, 198)
TERM = (10, 18, 29)
TERM_BORDER = (44, 68, 90)


def _font(size: int, *, bold: bool = False, mono: bool = False):
    if mono:
        path = Path("C:/Windows/Fonts/consola.ttf")
    else:
        path = Path("C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc")
    return ImageFont.truetype(str(path), size=size)


F_TITLE = _font(58, bold=True)
F_H1 = _font(35, bold=True)
F_H2 = _font(23, bold=True)
F_BODY = _font(21)
F_SMALL = _font(16)
F_BADGE = _font(17, bold=True)
F_TERM = _font(17, mono=True)
F_TERM_SMALL = _font(15, mono=True)
F_TERM_CJK = _font(17)


def _background():
    im = Image.new("RGB", (W, H), BG_BOT)
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / (H - 1)
        d.line((0, y, W, y), fill=tuple(int(a + (b - a) * t) for a, b in zip(BG_TOP, BG_BOT)))
    return im


def _chrome(d, label: str, page: str = ""):
    d.rectangle((0, 0, W, 6), fill=CYAN)
    d.text((56, 24), "改必有证 · W7 最终可复现演示", font=F_BADGE, fill=CYAN)
    d.text((W - 56, 24), "v0.1.0a3 · 2026-12-25", font=F_SMALL, fill=MUTED, anchor="ra")
    d.line((56, H - 42, W - 56, H - 42), fill=TERM_BORDER, width=1)
    d.text((56, H - 32), label, font=F_SMALL, fill=MUTED)
    if page:
        d.text((W - 56, H - 32), page, font=F_SMALL, fill=MUTED, anchor="ra")


def _wrap_px(text: str, font, max_width: int) -> list[str]:
    if text == "":
        return [""]
    out, cur = [], ""
    for ch in text:
        if font.getlength(cur + ch) <= max_width:
            cur += ch
        else:
            out.append(cur)
            cur = ch
    if cur:
        out.append(cur)
    return out


def _color_for(line: str):
    if "[DEMO OK]" in line or line.startswith("DEMO OK"):
        return GREEN
    if "判定: PASS" in line:
        return GREEN
    if "判定: FAIL" in line:
        return RED
    if "判定: UNVERIFIED" in line:
        return AMBER
    if line.startswith("ERROR ·") or line.startswith("{"):
        return AMBER
    if line.startswith("$ ") or line.startswith("gbyz verify"):
        return CYAN
    if line.startswith("=") or line.startswith("[MCP]") or line.startswith("[MCP OK]"):
        return CYAN if not line.startswith("[MCP OK]") else GREEN
    if line.startswith("AC-") or line.startswith("ERROR ·"):
        return WHITE
    if "诊断:" in line or line.startswith("判定边界"):
        return CYAN
    if "汇总:" in line:
        return WHITE
    return (208, 221, 233)


def _sections_from_transcript() -> list[list[str]]:
    raw = (EVIDENCE / "w7-demo-transcript.txt").read_text(encoding="utf-8")
    chunks = re.split(r"\n=+\n", raw)
    out: list[list[str]] = []
    for c in chunks:
        lines = [x.rstrip() for x in c.splitlines() if x.strip()]
        if not lines:
            continue
        if any(x.startswith("AC-01 ·") or x.startswith("AC-02 ·") or
               x.startswith("AC-04 ·") or x.startswith("ERROR ·") for x in lines):
            out.append(lines)
    return out


def slide_title():
    im = _background()
    d = ImageDraw.Draw(im)
    _chrome(d, "演示由真实命令输出回放构成（非实时录屏）· 所有截图与账本均在公开仓库")
    d.text((70, 170), "改必有证", font=_font(110, bold=True), fill=WHITE)
    d.text((76, 320), "嘉立创 EDA 工程变更验收 CLI/SDK", font=F_H2, fill=CYAN)
    d.text((76, 396), "先立契约  ·  独立取证  ·  可复算判定", font=F_H1, fill=WHITE)
    tags = ["PASS  0", "FAIL  1", "UNVERIFIED  2", "ERROR  3"]
    cols = [GREEN, RED, AMBER, GRAY]
    x = 76
    for tag, col in zip(tags, cols):
        tw = int(d.textlength(tag, font=F_BADGE)) + 30
        d.rounded_rectangle((x, 480, x + tw, 520), radius=8, outline=col, width=2)
        d.text((x + 15, 489), tag, font=F_BADGE, fill=col)
        x += tw + 13
    d.text((76, 565), "W7 最终演示 ｜ a3 当前快照 ｜ 39 个 unittest ｜ 无新 EDA 写入结论", font=F_SMALL, fill=MUTED)
    d.text((76, 596), "github.com/xiaohaili357-png/gai-bi-you-zheng", font=F_BODY, fill=CYAN)
    return im


def slide_matrix():
    im = _background()
    d = ImageDraw.Draw(im)
    _chrome(d, "判定只看规范化网表与契约；不是 DRC/ERC，也不证明电路功能", "01 / 04")
    d.text((56, 78), "四种结果，都来自结构化字段", font=F_H1, fill=WHITE)
    cards = [
        ("PASS", "0", "证据完整、目标达成、\n保护项未动、约束满足", GREEN),
        ("FAIL", "1", "有已确认的契约违例\n其他 PASS 不能覆盖", RED),
        ("UNVERIFIED", "2", "没有确认违例，但证据不足\n缺证不得判 PASS", AMBER),
        ("ERROR", "3", "输入 / 契约 / 工具错误\n与设计判定分开报告", GRAY),
    ]
    cw, ch = 276, 255
    for i, (name, code, desc, col) in enumerate(cards):
        x = 56 + i * (cw + 19)
        d.rounded_rectangle((x, 165, x + cw, 165 + ch), radius=18, fill=(14, 31, 46), outline=col, width=3)
        name_font = _font(29, bold=True) if name == "UNVERIFIED" else F_H1
        d.text((x + 22, 190), name, font=name_font, fill=col)
        d.text((x + cw - 22, 187), code, font=_font(48, bold=True), fill=col, anchor="ra")
        y = 260
        for line in desc.splitlines():
            d.text((x + 22, y), line, font=_font(20), fill=WHITE)
            y += 31
    d.text((56, 465), "回执  ok:true  只说明命令执行了。", font=F_H2, fill=AMBER)
    d.text((56, 510), "是否只改了约定对象、无关网络是否原样、约束是否仍满足——必须从改后证据独立对账。", font=F_BODY, fill=WHITE)
    d.text((56, 570), "真实 AC-01  /  AC-02  /  AC-04  /  缺失契约（ERROR）", font=F_BADGE, fill=CYAN)
    return im


def _terminal_panel(im, lines: list[str], *, subtitle: str, progress: float, page: str):
    """Draw a terminal-like replay; lines is the *visible* tail."""
    d = ImageDraw.Draw(im)
    d.text((56, 70), subtitle, font=F_H1, fill=WHITE)
    x0, y0, x1, y1 = 56, 125, W - 56, H - 61
    d.rounded_rectangle((x0, y0, x1, y1), radius=14, fill=TERM, outline=TERM_BORDER, width=2)
    d.rectangle((x0 + 2, y0 + 2, x1 - 2, y0 + 36), fill=(17, 32, 48))
    for i, col in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        d.ellipse((x0 + 18 + i * 22, y0 + 12, x0 + 32 + i * 22, y0 + 26), fill=col)
    d.text((x0 + 96, y0 + 9), "真实命令输出回放 · gate0/evidence/w7-demo-transcript.txt", font=F_SMALL, fill=MUTED)
    d.text((x1 - 18, y0 + 9), "只读", font=F_SMALL, fill=GREEN, anchor="ra")
    # Leave a little extra right-side slack: font measurement (per character)
    # can differ slightly from actual drawing with kerning at 720p.
    max_w = x1 - x0 - 90
    wrapped: list[tuple[str, tuple[int, int, int], object]] = []
    for raw in lines:
        col = _color_for(raw)
        # Keep the measuring font with each wrapped fragment. A wrapped
        # continuation can be pure ASCII and must NOT switch to a wider mono
        # font after the width check.
        line_font = F_TERM_CJK if any(ord(c) > 127 for c in raw) else F_TERM
        for w in _wrap_px(raw, line_font, max_w):
            wrapped.append((w, col, line_font))
    y = y0 + 54
    # fit inside the body; caller keeps the tail small enough
    for text, col, fnt in wrapped:
        if y > y1 - 18:
            break
        d.text((x0 + 22, y), text, font=fnt, fill=col)
        y += 25
    # progress bar + page
    bar_y = H - 52
    d.rectangle((x0, bar_y, x1, bar_y + 4), fill=(25, 43, 58))
    d.rectangle((x0, bar_y, x0 + int((x1 - x0) * progress), bar_y + 4), fill=CYAN)
    d.text((x1, H - 32), page, font=F_SMALL, fill=MUTED, anchor="ra")
    return im


def slide_mcp():
    text = (EVIDENCE / "w7-mcp-smoke.txt").read_text(encoding="utf-8")
    lines = [x.rstrip() for x in text.splitlines() if x.strip()]
    im = _background()
    _chrome(ImageDraw.Draw(im), "真实子进程 · JSON-RPC 2024-11-05 · 只读 gbyz_verify（无写工具）", "04 / 04")
    return im, lines


def _make_director():
    frames: list[Image.Image] = []
    durations: list[tuple[str, int]] = []

    def add(name: str, im: Image.Image, seconds: float):
        n = max(1, int(round(seconds * FPS)))
        frames.extend([im.copy() for _ in range(n)])
        durations.append((name, n))

    add("title", slide_title(), 4.0)
    add("matrix", slide_matrix(), 6.2)
    sections = _sections_from_transcript()
    pages = ["01 / 04 · 真实改值 → PASS", "02 / 04 · 真实误接线 → FAIL", "03 / 04 · 真实超时 → UNVERIFIED", "04 / 04 · 契约错误 → ERROR"]
    labels = [
        "AC-01 · 真实改值 → PASS / exit 0",
        "AC-02 · 真实误接线 → FAIL / exit 1",
        "AC-04 · 真实 CLI 超时 → UNVERIFIED / exit 2",
        "ERROR · 契约文件缺失 → ERROR / exit 3",
    ]
    # AC-02 now has 12 violations and is too long for one readable screen.
    # Split the same byte-for-byte transcript at a safe line boundary.
    expanded: list[tuple[list[str], str, str]] = []
    for sec, label, page in zip(sections, labels, pages):
        if label.startswith("AC-02") and len(sec) > 20:
            cut = 14
            expanded.append((sec[:cut], label + " · ① 判定与关键违例", page.replace("02 / 04", "02a / 04")))
            expanded.append((sec[cut:], label + " · ② 全部违例与汇总", page.replace("02 / 04", "02b / 04")))
        else:
            expanded.append((sec, label, page))

    for sec_i, (sec, label, page) in enumerate(expanded):
        # each source line appears at a steady pace, then the completed view holds
        # keep the terminal display to the tail so it never overflows
        max_lines = 17
        reveal_step = 0.24 if sec_i != 1 else 0.19
        im0 = _background()
        d = ImageDraw.Draw(im0)
        _chrome(d, "真实输入、真实输出；没有手改结果行（脚本只负责回放渲染）", page)
        # We need per-frame images with progressively more lines.
        line_count = len(sec)
        for shown in range(1, line_count + 1):
            im = im0.copy()
            # rough pre-wrap clipping: hand the tail to the panel
            tail = sec[:shown]
            _terminal_panel(im, tail, subtitle=label, progress=(shown / line_count) * 0.9,
                            page=page)
            _ = im
            frames.append(im)
        # hold completed frame 2.0-2.6s
        hold = 2.0 if sec_i != 1 else 2.4
        final = _background()
        dd = ImageDraw.Draw(final)
        _chrome(dd, "真实输入、真实输出；没有手改结果行（脚本只负责回放渲染）", page)
        _terminal_panel(final, sec, subtitle=label, progress=0.95, page=page)
        frames.extend([final.copy() for _ in range(int(hold * FPS))])
        # The line-by-line part is already in frames; record its duration
        durations.append((label, line_count + int(hold * FPS)))

    # MCP panel: actual captured smoke transcript
    mcp_im, mcp_lines = slide_mcp()
    mcp_show = [mcp_lines[0]] if mcp_lines else []
    for i in range(1, len(mcp_lines) + 1):
        im = mcp_im.copy()
        d = ImageDraw.Draw(im)
        _terminal_panel(im, mcp_lines[:i], subtitle="Agent 只读入口 · gbyz_verify over MCP (stdio)",
                        progress=0.9 * i / len(mcp_lines), page="04 / 04 · Agent")
        frames.append(im)
    final_mcp = mcp_im.copy()
    _terminal_panel(final_mcp, mcp_lines, subtitle="Agent 只读入口 · gbyz_verify over MCP (stdio)",
                    progress=1.0, page="04 / 04 · Agent")
    frames.extend([final_mcp.copy() for _ in range(int(2.6 * FPS))])
    durations.append(("MCP smoke", len(mcp_lines) + int(2.6 * FPS)))

    # closing slide
    im = _background()
    d = ImageDraw.Draw(im)
    _chrome(d, "复现入口、证据边界与公开仓库")
    d.text((56, 92), "现在，你可以自己复现", font=F_H1, fill=WHITE)
    cmds = [
        ("python examples/run_demo.py", "4 个案例：PASS 0 / FAIL 1 / UNVERIFIED 2 / ERROR 3 → DEMO OK"),
        ("python examples/run_mcp_smoke.py", "真实 MCP 子进程：tools/list → tools/call gbyz_verify"),
        ("python -m unittest discover -s tests", "39 个 unittest 全部通过"),
    ]
    y = 170
    for cmd, desc in cmds:
        d.rounded_rectangle((56, y, W - 56, y + 70), radius=12, fill=(15, 31, 46), outline=TERM_BORDER, width=1)
        d.text((78, y + 13), "> " + cmd, font=F_TERM_CJK, fill=CYAN)
        d.text((78, y + 42), desc, font=F_SMALL, fill=MUTED)
        y += 82
    d.text((56, y + 6), "边界：单页原理图 JLCEDA 网表契约验收；不是 DRC/ERC，不证明电路功能。", font=F_BODY, fill=AMBER)
    d.text((56, y + 40), "PCB/DRC、SPICE、真实器件签核、多模型/多厂商实测、打样实测均未完成。", font=F_BODY, fill=MUTED)
    d.text((56, H - 98), "github.com/xiaohaili357-png/gai-bi-you-zheng", font=F_BADGE, fill=GREEN)
    d.text((W - 56, H - 98), "W7 最终演示 · v0.1.0a3 · 来自已保存真实证据", font=F_SMALL, fill=MUTED, anchor="ra")
    frames.extend([im.copy() for _ in range(int(5.0 * FPS))])
    durations.append(("closing", int(5.0 * FPS)))
    return frames, durations


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ffmpeg", default=None, help="ffmpeg executable (default: PATH)")
    ap.add_argument("--keep-frames", default=None, help="optional directory to keep rendered frames")
    args = ap.parse_args()
    ffmpeg = args.ffmpeg or shutil.which("ffmpeg")
    if not ffmpeg:
        raise SystemExit("ffmpeg not found; pass --ffmpeg path/to/ffmpeg.exe")
    frames, durations = _make_director()
    print("frames", len(frames), "seconds", len(frames) / FPS, "segments", durations)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    frames[-1].save(COVER)
    tmp_mode = args.keep_frames is None
    tmp = Path(args.keep_frames or tempfile.mkdtemp(prefix="gbyz-w3-frames-"))
    tmp.mkdir(parents=True, exist_ok=True)
    try:
        for i, im in enumerate(frames):
            im.save(tmp / f"frame_{i:05d}.png")
        cmd = [
            str(ffmpeg), "-y", "-hide_banner", "-loglevel", "error",
            "-framerate", str(FPS), "-i", str(tmp / "frame_%05d.png"),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "22",
            "-movflags", "+faststart", str(OUT),
        ]
        subprocess.run(cmd, check=True)
    finally:
        if tmp_mode:
            shutil.rmtree(tmp, ignore_errors=True)
    print("video", OUT, OUT.stat().st_size, "bytes")
    print("cover", COVER, COVER.stat().st_size, "bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
