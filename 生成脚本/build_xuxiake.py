# -*- coding: utf-8 -*-
r"""《徐霞客游记》竖排雕版 4 册 + 总目 生成器。

技能路线（2026-12-20 定）：
  · 主干 zhvt-5ju-2lie §〇·九：每段只写一行 `\hspace*{2em}…\\`，折列全交 class；
    `\juan{书口篇名}{正文卷名}` 起篇并自动写目录；末段 `\par` 收尾（铁律，防空页）。
  · 外观 zhvt-shukou-fontcolor：宫墙红 #9A2E2E + qiji-combo 书口，18pt/vskip12pt、
    页码 16pt/vskip9.2pt；`title chars=3 / page chars=4` 给 chapter 框 299.4pt。
  · 书口居中修正：qiji 竖排实际字距 1.194em ≠ TeX 盒 0.868em，\hfil 会低估宽度
    导致书名+卷次名右端压过页码分割线；改按字数算固定左偏移 + 右侧 \hfil。
  · 清洗口径：二十四史 `to_judu`（，→、；：！？→。、删引号书名号括号），
    扩展处理 〔〕补阙标记（保内容删括号）与全角数字。
  · 分册：按字数均衡切 4 册，各册独立编译，另出封面总目。

底本：C:/git/core-books/地理/徐霞客遊記.txt（UTF-8 / CRLF）
"""
import io
import pathlib
import re
import sys
from collections import Counter

BASE = pathlib.Path(__file__).resolve().parent
SRC = pathlib.Path("C:/git/core-books/地理/徐霞客遊記.txt")
FONT_PATH = "C:/Users/Administrator/Desktop/LaTex/fonts/"

# ────────────────────── 篇题识别 ──────────────────────
TITLE_PAT = re.compile(
    r"^(?:徐霞客遊記|明·徐霞客 著|"
    r".{1,10}?日記[一二三四五六七八九十]{0,3}|"
    r".{1,6}?記|.{1,6}?考|.{1,8}?志略|.{1,8}?說略|隨筆二則)$"
)
PUNCT_IN_TITLE = re.compile(r"[。，、；：！？「」〔〕《》]")


def is_title(line, idx):
    s = line.strip()
    return (s and not line.startswith("\u3000") and idx > 3
            and len(s) <= 12 and not PUNCT_IN_TITLE.search(s)
            and TITLE_PAT.match(s) is not None)


# ────────────────────── 文本清洗（二十四史口径） ──────────────────────
FW = str.maketrans("０１２３４５６７８９", "0123456789")
DEL = set("「」『』“”‘’《》（）()〔〕…")   # 标记符号：保内容、删符号本身
TO_DOU = set("，；")                        # 逗号/分号 → 读（顿号，零宽悬挂不占格）
TO_JU = set("：！？")                      # 冒号/叹号/问号 → 句（句读圈）


def tex_escape(s):
    s = s.replace("\\", r"\textbackslash{}")
    for ch, rep in (("#", r"\#{}"), ("%", r"\%{}"), ("&", r"\&{}"),
                    ("_", r"\_{}"), ("{", r"\{}"), ("}", r"\}"),
                    ("$", r"\$"), ("~", r"\textasciitilde{}"),
                    ("^", r"\textasciicircum{}")):
        s = s.replace(ch, rep)
    return s


def is_bad_placeholder(c):
    """底本造字失败残留：■ + 半角/全角拉丁字母（共 22 处，均为缺字/拼音夹注占位）。"""
    o = ord(c)
    return (c == "\u25a0" or 0x41 <= o <= 0x5a or 0x61 <= o <= 0x7a
            or 0xff21 <= o <= 0xff3a or 0xff41 <= o <= 0xff5a)


def clean(s):
    s = s.translate(FW)
    s = "".join(c for c in s if c not in DEL)
    # ★ 22 处造字失败残留 → 传统缺字符号「□」（U+25A1，cls 已声明为 CJK 字符类）
    s = "".join(("\u25a1" if is_bad_placeholder(c) else c) for c in s)
    s = "".join(("、" if c in TO_DOU else "。" if c in TO_JU else c) for c in s)
    s = s.replace("\u3000", "").replace(" ", "")
    while "。。" in s:
        s = s.replace("。。", "。")
    while "、、" in s:
        s = s.replace("、、", "、")
    return tex_escape(s)


# ────────────────────── 导言模板 ──────────────────────
PREAMBLE = r"""\documentclass{zhvt-classic}

% ★ 2026-12-20：版框宫墙红 #9A2E2E（沿用《孟子》v5 / 四书 / 大学 系列定稿外观）
% cls 的 grid color 走 expl3 draw 的 \color_stroke:n，需 xcolor + expl3 双注册
\usepackage{xcolor}
\definecolor{gongqianghong}{HTML}{9A2E2E}
\ExplSyntaxOn
\color_set:nnn { gongqianghong } { HTML } { 9A2E2E }
\ExplSyntaxOff

\zhvtset{
  grid color       = gongqianghong,
  main font        = GenRyuMin2TW-SB,
  main font path   = C:/Users/Administrator/texmf/fonts/opentype/public/GenRyuMin2TW/,
  jiazhu font      = GenRyuMin2TW-M,
  jiazhu font path = C:/Users/Administrator/texmf/fonts/opentype/public/GenRyuMin2TW/,
  % 页码框 4 字：各册独立页码，最长「三百七十三」5 字，qiji 16pt 实宽 92.3pt < 108.9pt
  shukou page number chars = 4,
  % 书名框 3 字（留空）、chapter 框 27.2×(21-3-4-3)=299.4pt：
  % 容「徐霞客遊記」5 字 + \quad + 最长篇名 7 字（qiji 18pt 实际渲染宽 272.6pt）
  shukou title chars = 3,
}

% ★ 书口文字专用 qiji-combo.ttf（纯横排字体，须显式注入竖排 feature，
%   \defaultCJKfontfeatures 只作用于 \setCJKmainfont，对 \newCJKfontfamily 无效）
\newCJKfontfamily\qijifont[Path=@FONTPATH@, Extension=.ttf, RawFeature={vertical:+vert:+vhal}]{qiji-combo}

\title{徐霞客遊記}[@DISPLAY@][2.2]
\author{明·徐霞客　著}
\maker{闲叟漫記·重製}

\ExplSyntaxOn
\AtBeginDocument{
  \dim_set:Nn \l__zhvt_shukou_chapter_title_start_dim
    { \l__zhvt_shukou_title_height_dim + \l__zhvt_font_size_dim * 2 }
  \dim_set:Nn \l__zhvt_shukou_page_number_start_dim
    { \l__zhvt_shukou_chapter_title_start_dim + \l__zhvt_shukou_chapter_title_height_dim }
}
\ExplSyntaxOff

% ★ 书口居中修正（2026-12-20，修「书名+卷次名超长溢出」）
%   qiji-combo 为纯横排字体，注入竖排 feature 后 PDF 实际字距 = 1.194em，
%   而 TeX 盒按 0.868em 计；原 \hfil 会低估内容宽，把整串文字推向右并压过页码分割线。
%   实测：18pt 每字实距 21.49pt、16pt 每字实距 19.10pt。
%   解法：按实际字数算「固定左偏移 + 右侧 \hfil」，不用 \hfil 自动居中；
%   常数 42.0 / 19.4 为 flowfram 外层盒偏移的实测补偿（本机 cls/字体定稿值）。
\ExplSyntaxOn
\int_new:N \l__xxk_ch_n_int
\dim_new:N \l__xxk_ch_off_dim
\tl_new:N \l__xxk_pg_tl
\int_new:N \l__xxk_pg_n_int
\dim_new:N \l__xxk_pg_off_dim
\cs_new_protected:Npn \__xxk_set_chapter_offset: {
  \int_set:Nn \l__xxk_ch_n_int
    { \str_count:N \l__zhvt_title_str + \tl_count:N \l__zhvt_chapter_title_tl }
  \dim_set:Nn \l__xxk_ch_off_dim
    { \fp_to_dim:n { ( \dim_to_fp:n { \l__zhvt_shukou_chapter_title_height_dim }
                     - \l__xxk_ch_n_int * 21.49 - 42.0 ) / 2 } }
}
\cs_new_protected:Npn \__xxk_set_page_offset: {
  \tl_set:Nx \l__xxk_pg_tl { \zhnum { page } }
  \int_set:Nn \l__xxk_pg_n_int { \tl_count:N \l__xxk_pg_tl }
  \dim_set:Nn \l__xxk_pg_off_dim
    { \fp_to_dim:n { ( \dim_to_fp:n { \l__zhvt_shukou_page_number_height_dim }
                     - \l__xxk_pg_n_int * 19.10 - 19.4 ) / 2 } }
}
\ExplSyntaxOff

\begin{document}
% 缺字符号「□」按 CJK 字符类处理，走源明体（否则会报 Missing character）
\xeCJKDeclareCharClass{CJK}{"25A1}

% 篇题命令：#1=书口篇名 #2=正文卷名（独占一列，目录补至 7 字符位对齐页码起点）
\ExplSyntaxOn
\NewDocumentCommand { \juan } { mm } {
	\clearpage
	\tl_set:Nn \l__zhvt_chapter_title_tl { #1 }
	\tl_set:Nn \l_tmpa_tl { #2 }
	\tl_set_eq:NN \l_tmpc_tl \l_tmpa_tl
	\int_step_inline:nn { 7 - \str_count:n { #2 } }
	  { \tl_put_right:Nn \l_tmpc_tl { 　 } }
	\tl_set:Nx \l_tmpb_tl { \zhnum { page } }
	\tl_put_left:Nn \l_tmpb_tl { \hspace { 4em } }
	\tl_put_left:Nn \l_tmpb_tl { \l_tmpc_tl }
	\tl_put_left:Nn \l_tmpb_tl { \par \hspace { 3.5em } }
	\addtocontents { toc } { \l_tmpb_tl }
	\skip_horizontal:n { \l__zhvt_font_size_dim * 4 }
	\l_tmpa_tl
	\par
	\thispagestyle { empty }
}

% ★ 书口内容覆写（zhvt-shukou-fontcolor 技能定稿结构 + 2026-12-20 居中修正）
%   书名 5 字 + \quad + 最长篇名 7 字，qiji 18pt 实宽 272.6pt < chapter 框 299.4pt
%   上下居中靠 \vbox{\vskip} 锁中轴；书口纵向居中靠按字数算的固定左偏移
\cs_set_protected:Npn \__zhvt_set_shukou_content: {
	\setstaticcontents * { title } { }
	\setdynamiccontents * { chapter }
	{ \vbox { \vskip 12pt
		\__xxk_set_chapter_offset:
		\hbox to \l__zhvt_shukou_chapter_title_height_dim
		{ \hskip \l__xxk_ch_off_dim \color{gongqianghong}\qijifont\fontsize{18pt}{18pt}\selectfont
		  \l__zhvt_title_str \quad \l__zhvt_chapter_title_tl \hfil } } }
	\setdynamiccontents * { page~number }
	{ \vbox { \vskip 9.2pt
		\__xxk_set_page_offset:
		\hbox to \l__zhvt_shukou_page_number_height_dim
		{ \hskip \l__xxk_pg_off_dim \color{gongqianghong}\qijifont\fontsize{16pt}{16pt}\selectfont
		  \zhnum { page } \hfil } } }
}
\__zhvt_set_shukou_content:
\ExplSyntaxOff

\maketitle

\tableofcontents
"""

TOC_PREAMBLE_EXTRA = r"""
% 总目：46 篇逐篇列目 + 册次。
% ★ 不用 \@starttoc（会先 \@input 再 \openout 截断同名 .toc，第二遍目录消失），
%   改为预生成 mulu.toc + \RenewDocumentCommand\tableofcontents 直接 \input（史记总目路线）。
\RenewDocumentCommand \tableofcontents { } {
  \clearpage
  目錄
  \input{mulu.toc}
  \clearpage
}
"""


def head(display):
    return (PREAMBLE.replace("@FONTPATH@", FONT_PATH)
                    .replace("@DISPLAY@", display))


# ────────────────────── 解析底本 ──────────────────────
def parse():
    lines = io.open(SRC, encoding="utf-8", newline="").read().splitlines()
    books, cur = [], None
    for i, line in enumerate(lines):
        if is_title(line, i):
            name = line.strip()
            if cur and cur["name"] == name:      # 底本「江右游日記」重复标题 → 合并
                continue
            cur = {"name": name, "line": i + 1, "paras": []}
            books.append(cur)
            continue
        s = line.strip()
        if not s or cur is None:
            continue
        cur["paras"].append(s)                   # 含无缩进的正文续行
    for b in books:
        b["han"] = sum(1 for p in b["paras"] for c in p if "\u4e00" <= c <= "\u9fff")
    return books, lines


def split4(books):
    total = sum(b["han"] for b in books)
    target = total / 4
    parts, cur, acc = [], [], 0
    for b in books:
        if cur and acc + b["han"] > target * 1.18 and len(parts) < 3:
            parts.append(cur)
            cur, acc = [], 0
        cur.append(b)
        acc += b["han"]
    parts.append(cur)
    return parts


def body_lines(books):
    """整段一行；每篇末段 \\par 收尾（铁律：末段 \\\\ 会顶出空白页）。"""
    out, npara, nchar = [], 0, 0
    for b in books:
        out.append(r"\juan{%s}{%s}" % (b["name"], b["name"]))
        ps = [clean(p) for p in b["paras"]]
        for j, p in enumerate(ps):
            if not p:
                continue
            out.append(r"\hspace*{2em}" + p + (r"\par" if j == len(ps) - 1 else r"\\"))
            npara += 1
            nchar += sum(1 for c in p if "\u4e00" <= c <= "\u9fff")
    out.append(r"\end{document}")
    return out, npara, nchar


CN = "一二三四"


def toc_entry(name, ce):
    r"""总目条目：篇名补至 7 字符位 + 册次（与 \juan 目录同构）。"""
    pad = "　" * max(0, 7 - len(name))
    return r"\par\hspace{3.5em}%s%s\hspace{4em}冊%s" % (name, pad, ce)


def main():
    books, lines = parse()
    print("篇题数 =", len(books))
    for b in books:
        print("  %-9s L%-5d 段=%-4d 汉字=%d" % (b["name"], b["line"], len(b["paras"]), b["han"]))
    parts = split4(books)
    assert len(parts) == 4

    # 以「解析后篇内汉字合计」为守恒基准：底本重复篇题行「江右游日記」(5 字)
    # 在合并时被跳过，故底本总汉字 − 篇题/书名/作者行后仍多 5 字，属预期差异。
    expect_han = sum(b["han"] for b in books)

    total_para = total_han = 0
    for i, part in enumerate(parts, 1):
        body, npara, nchar = body_lines(part)
        total_para += npara
        total_han += nchar
        tex = head("徐霞客遊記　冊" + CN[i - 1]) + "\n" + "\n".join(body) + "\n"
        out = BASE / ("徐霞客遊記_冊%s.tex" % CN[i - 1])
        out.write_text(tex, encoding="utf-8")
        print("冊%s: %d篇 %d段 %d汉字 → %s (%d B)" %
              (CN[i - 1], len(part), npara, nchar, out.name, out.stat().st_size))

    # 总目
    entries = []
    for i, part in enumerate(parts, 1):
        for b in part:
            entries.append(toc_entry(b["name"], CN[i - 1]))
    (BASE / "mulu.toc").write_text("\n".join(entries) + "\n", encoding="utf-8")
    # \tableofcontents 重定义必须插在调用之前
    mulu = (head("徐霞客遊記　總目")
            .replace("\n\\tableofcontents\n", "\n" + TOC_PREAMBLE_EXTRA + "\n\\tableofcontents\n")
            + "\n" + r"\end{document}" + "\n")
    (BASE / "徐霞客遊記_總目.tex").write_text(mulu, encoding="utf-8")
    print("總目: %d 条目录项 → mulu.toc + 徐霞客遊記_總目.tex" % len(entries))

    print("\n对账：底本汉字 %d（含重复篇题行 5 字、篇题/书名/作者行 253 字）" %
          sum(1 for l in lines for c in l if "\u4e00" <= c <= "\u9fff"))
    print("      篇内正文期望 %d；成品 %d；段数 %d；汉字守恒 %s" %
          (expect_han, total_han, total_para, "✔" if total_han == expect_han else "✗ 有差异"))
    if total_han != expect_han:
        sys.exit("汉字守恒失败，先查清洗逻辑")


if __name__ == "__main__":
    main()
