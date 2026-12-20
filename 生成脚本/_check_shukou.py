# -*- coding: utf-8 -*-
"""书口溢出验收：章题是否压过页码分割线、左右余量是否对称。"""
import pathlib
import sys

import pymupdf

BASE = pathlib.Path(__file__).resolve().parent
files = sys.argv[1:] or ["徐霞客遊記_冊一.pdf"]


def spans(pg):
    pg.set_rotation(0)
    lines = sorted(round(dr["rect"].x0, 2) for dr in pg.get_drawings()
                   if dr["rect"].y0 < 560 and dr["rect"].y1 > 520
                   and (dr["rect"].x1 - dr["rect"].x0) < 3)
    ss = [s for b in pg.get_text("dict")["blocks"] for l in b.get("lines", [])
          for s in l["spans"] if 525 < s["bbox"][1] < 560]
    ch = sorted([s for s in ss if 17 < s["size"] < 19], key=lambda s: s["bbox"][0])
    pn = sorted([s for s in ss if 15 < s["size"] < 17], key=lambda s: s["bbox"][0])
    return lines, ch, pn


def check(fn, pno):
    d = pymupdf.open(fn)
    if pno >= len(d):
        return None
    lines, ch, pn = spans(d[pno])
    if not ch or len(lines) < 2:
        return None
    sep = lines[-1]                      # 页码分割线
    left = lines[0]                      # 鱼尾上分割线（chapter 框起点附近）
    cr = (ch[0]["bbox"][0], ch[-1]["bbox"][2])
    pr = (pn[0]["bbox"][0], pn[-1]["bbox"][2]) if pn else (0, 0)
    # chapter 框起点 = 页码分割线 - chapter框宽 - (line_sep/2+lw/2)
    frame_start = sep - 299.38 - 7.25
    frame_end = sep + 7.25
    page_start, page_end = frame_end, frame_end + 108.86
    return dict(page=pno + 1, sep=sep, c=cr, p=pr,
                overflow=cr[1] - frame_end,
                sym=abs((cr[0] - frame_start) - (frame_end - cr[1])),
                page_overflow=pr[1] - page_end if pn else 0,
                page_sym=abs((pr[0] - page_start) - (page_end - pr[1])) if pn else 0,
                txt="".join(s["text"] for s in ch), pnum="".join(s["text"] for s in pn))


for fn in files:
    p = BASE / fn
    print("=====", fn)
    d = pymupdf.open(p)
    # 代表页：最长篇名页、5 字页码页、短篇名页、首尾页
    targets = set([1, 5, 80, len(d) - 1, 373, 287, 356, 357])
    for pno in range(len(d)):
        if pno in targets:
            continue
        lines, ch, pn = spans(d[pno])
        if ch and any("後游天台山日記" in "".join(s["text"] for s in ch)
                      or "後游雁宕山日記" in "".join(s["text"] for s in ch) for _ in [0]):
            targets.add(pno)
    worst = None
    for pno in range(len(d)):
        lines, ch, pn = spans(d[pno])
        if not ch or len(lines) < 2:
            continue
        cr = (ch[0]["bbox"][0], ch[-1]["bbox"][2])
        sep = lines[-1]
        ov = cr[1] - (sep + 7.25)
        if worst is None or ov > worst[0]:
            worst = (ov, pno, "".join(s["text"] for s in ch))
    print("  最坏页: 溢出 %+.1fpt  p%d  %s" % (worst[0], worst[1] + 1, worst[2]))
    for pno in sorted(t for t in targets if t < len(d)):
        r = check(fn, pno)
        if r:
            print("  p%-4d 溢出%7.1f 不对称%6.1f | 页码溢出%6.1f 不对称%6.1f | %s / %s" %
                  (r["page"], r["overflow"], r["sym"], r["page_overflow"], r["page_sym"],
                   r["txt"], r["pnum"]))
