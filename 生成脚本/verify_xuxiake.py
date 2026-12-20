# -*- coding: utf-8 -*-
r"""《徐霞客游记》成品验收：页数 / log / 汉字守恒 / 目录 / 书口居中 / 合并全本。"""
import io
import pathlib
import re
import subprocess
import sys

BASE = pathlib.Path(__file__).resolve().parent
PY = r"C:/Users/Administrator/.workbuddy/binaries/python/envs/default/Scripts/python.exe"
MEASURE = r"C:/Users/Administrator/.workbuddy/skills/zhvt-shukou-fontcolor/scripts/measure_shukou_center.py"
CN = "一二三四"


def pdfinfo(p):
    out = subprocess.check_output(["pdfinfo", str(p)], stderr=subprocess.DEVNULL).decode("utf-8", "ignore")
    m = re.search(r"^Pages:\s+(\d+)", out, re.M)
    return int(m.group(1)) if m else 0


def main():
    total = 0
    print("=== 1) 各册编译与页数 ===")
    for ce in CN:
        p = BASE / ("徐霞客遊記_冊%s.pdf" % ce)
        log = BASE / ("徐霞客遊記_冊%s.log" % ce)
        toc = BASE / ("徐霞客遊記_冊%s.toc" % ce)
        n = pdfinfo(p)
        total += n
        errs = len(re.findall(r"^! ", log.read_text(encoding="utf-8", errors="ignore"), re.M))
        toc_lines = len([l for l in toc.read_text(encoding="utf-8", errors="ignore").splitlines()
                         if l.strip()]) if toc.exists() else 0
        print("  冊%s: %4d 页 | ^!错误=%d | .toc 条目=%d | %.1f MB" %
              (ce, n, errs, toc_lines, p.stat().st_size / 1048576))
    mulu = pdfinfo(BASE / "徐霞客遊記_總目.pdf")
    print("  總目: %d 页（封面 + 目录）" % mulu)
    print("  四册合计 %d 页" % total)

    print("\n=== 2) 汉字守恒（tex 正文段 vs 生成器基准 524427）===")
    n = 0
    for ce in CN:
        t = (BASE / ("徐霞客遊記_冊%s.tex" % ce)).read_text(encoding="utf-8")
        ps = [l for l in t.splitlines() if l.startswith(r"\hspace*{2em}")]
        n += sum(1 for l in ps for c in l if "\u4e00" <= c <= "\u9fff")
    print("  成品汉字 = %d | 基准 = 524427 | %s" % (n, "✔" if n == 524427 else "✗"))

    print("\n=== 3) 目录条目数（mulu.toc 预生成 46 条）===")
    m = (BASE / "mulu.toc").read_text(encoding="utf-8").splitlines()
    print("  mulu.toc = %d 条 | 总目 4 页" % len([l for l in m if l.strip()]))

    print("\n=== 4) 书口居中像素测量（代表页）===")
    for ce in CN:
        p = BASE / ("徐霞客遊記_冊%s.pdf" % ce)
        out = BASE / ("_chk_%s.png" % ce)
        subprocess.run(["pdftoppm", "-f", "4", "-l", "4", "-r", "150", "-png",
                        "-singlefile", str(p), str(out.with_suffix(""))],
                       capture_output=True)
        if out.exists():
            r = subprocess.check_output([PY, MEASURE, str(out)], stderr=subprocess.STDOUT).decode("utf-8", "ignore")
            hit = [l.strip() for l in r.splitlines() if "偏移" in l or "合格" in l]
            print("  冊%s p4: %s" % (ce, " ".join(hit)))

    print("\n=== 5) 合并全本（mutool merge）===")
    parts = [str(BASE / ("徐霞客遊記_冊%s.pdf" % ce)) for ce in CN]
    out = BASE / "徐霞客遊記_全本.pdf"
    r = subprocess.run(["mutool", "merge", "-o", str(out)] + parts, capture_output=True)
    if out.exists():
        print("  %s: %d 页, %.1f MB" % (out.name, pdfinfo(out), out.stat().st_size / 1048576))
    else:
        print("  mutool 失败:", r.stderr.decode("utf-8", "ignore")[:300])


if __name__ == "__main__":
    main()
