#!/usr/bin/env python3
"""Render benchmark Markdown reports to styled GitHub Pages HTML and point site links at them.

GitHub Pages serves .md files as raw Markdown. This script builds HTML reading copies for all
benchmark docs (README / REPORT / SCENARIOS / PROMPTS / DECISION_RUBRIC / logos README /
raw report tables) and rewrites Pages-facing .md links to .html. The Markdown sources are left
untouched for GitHub's own rendering; raw JSON and code links are unchanged.

Usage: python docs/benchmarks/tools/build_report_html.py
"""
import html
import os
import posixpath
import re
import sys
from urllib.parse import urlsplit

try:
    import markdown
except ImportError:  # pragma: no cover
    sys.exit("pip install markdown==3.4.4 (see requirements-pages.txt)")

DOCS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
B = os.path.join(DOCS, "benchmarks")
SITE = "https://yuancao1996.github.io/dsh-game-jinbao"
REPO = "https://github.com/YuanCao1996/dsh-game-jinbao/blob/main/docs"
ROUNDS = {
    "round4-flash-luna-2026-12-25": {"short": "Round 4", "label": "Flash + Luna 首轮"},
    "round5-roi-prompt-2026-12-25": {"short": "Round 5", "label": "ROI 裁剪 × 提示词对照"},
    "round6-state-v2-2026-12-26": {"short": "Round 6", "label": "状态理解 v2 · 1024px + 刷野/打野"},
    "round7-multi-scenario-2026-12-26": {"short": "Round 7", "label": "多场景扩展 · 状态 148 修正版"},
    "round8-sample-expansion-2026-12-26": {"short": "Round 8", "label": "样本扩展 · HUD / 英雄 / 决策"},
    "round9-decision-calibration-2026-12-26": {"short": "Round 9", "label": "决策评审校准 + LoL SR 20 帧"},
}
DOC_LABEL = {"README": "本轮速览", "REPORT": "完整报告", "SCENARIOS": "场景矩阵", "PROMPTS": "提示词",
             "DECISION_RUBRIC": "评分手册"}
ROUND_DOC_ORDER = ["README", "REPORT", "SCENARIOS", "DECISION_RUBRIC", "PROMPTS"]

CSS = r"""
:root{--ink:#162033;--muted:#5f6b7c;--line:#e2dacb;--paper:#fdfbf7;--gold:#c9a45c;--gold-d:#8f6d31;--teal:#0b6e64;--navy:#0b1322;--soft:#f3eee3}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:#ede7dc;color:var(--ink);font-family:"Noto Sans SC","Microsoft YaHei","PingFang SC",Arial,sans-serif;font-size:15px;line-height:1.8;-webkit-font-smoothing:antialiased}
a{color:var(--teal);text-decoration:none}a:hover{text-decoration:underline}
.topbar{background:linear-gradient(120deg,#0b1322 0%,#12253a 62%,#0e2133 100%);border-bottom:2px solid var(--gold);color:#f5efe2}
.topbar-in{max-width:1180px;margin:0 auto;padding:15px 28px;display:flex;align-items:center;gap:22px;flex-wrap:wrap}
.brand{display:inline-flex;align-items:center;gap:10px;color:#fff7e8;font-family:"Noto Serif SC","Songti SC",SimSun,serif;font-size:18px;font-weight:700;letter-spacing:.02em;white-space:nowrap}
.brand:hover{text-decoration:none;color:#fff}
.diamond{width:12px;height:12px;background:linear-gradient(135deg,#f0cf8f,#b58c4c);transform:rotate(45deg);display:inline-block;box-shadow:0 0 0 3px rgba(201,164,92,.15)}
.topnav{margin-left:auto;display:flex;gap:6px;flex-wrap:wrap;font-size:13px}
.topnav a{color:#d5deea;padding:5px 10px;border-radius:6px;white-space:nowrap}
.topnav a:hover{background:rgba(255,255,255,.09);color:#fff;text-decoration:none}
.roundbar{background:#13243a;color:#d5deea;border-bottom:1px solid rgba(201,164,92,.35)}
.roundbar-in{max-width:1180px;margin:0 auto;padding:10px 28px;display:flex;align-items:center;gap:12px;flex-wrap:wrap;font-size:12.5px}
.round-id{font-family:"JetBrains Mono",Consolas,monospace;font-size:11px;letter-spacing:.1em;color:var(--gold);text-transform:uppercase;white-space:nowrap}
.round-label{color:#aeb9c8;margin-right:4px}
.docnav{display:flex;gap:4px;flex-wrap:wrap;margin-left:auto}
.docnav a{color:#c8d3e0;padding:4px 9px;border-radius:5px;white-space:nowrap;font-size:12px}
.docnav a:hover{background:rgba(255,255,255,.08);color:#fff;text-decoration:none}
.docnav a.active{background:rgba(201,164,92,.17);color:#f6dfb0;box-shadow:inset 0 0 0 1px rgba(201,164,92,.35)}
.docnav a.pdf{color:#f0d79f}
.shell{max-width:1180px;margin:0 auto;padding:28px 28px 54px}
.paper{background:var(--paper);border:1px solid #ded5c4;border-radius:14px;box-shadow:0 18px 50px rgba(29,35,45,.12);padding:44px 58px 52px;position:relative;overflow:hidden}
.paper:before{content:"";position:absolute;top:0;left:0;right:0;height:5px;background:linear-gradient(90deg,#b88d4f,#e1c58e 45%,#0b6e64)}
.eyebrow{font-family:"JetBrains Mono",Consolas,monospace;font-size:10.5px;letter-spacing:.16em;text-transform:uppercase;color:var(--gold-d);margin:0 0 3px}
.pagetitle{font-family:"Noto Serif SC","Songti SC",SimSun,serif;font-size:15px;color:var(--muted);font-weight:400;margin-bottom:12px}
.pagetitle b{color:var(--ink);font-weight:600}
.meta-row{display:flex;gap:8px;flex-wrap:wrap;align-items:center;border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:9px 0;margin:0 0 22px;font-size:12px;color:var(--muted)}
.meta-row a{font-weight:600}
.meta-row .dot{width:3px;height:3px;border-radius:50%;background:#b9ad96;display:inline-block}
.meta-row .grow{flex:1}
.toc{background:#f7f3ea;border:1px solid var(--line);border-radius:10px;padding:12px 16px;margin:16px 0 26px;font-size:13px}
.toc summary{cursor:pointer;font-weight:700;color:#26344a;outline:none}
.toc ol{list-style:none;margin:8px 0 2px;padding-left:0;columns:2;column-gap:34px}
.toc li{margin:2px 0;break-inside:avoid}
.toc a{color:#2a4c5e}
.report-body{font-size:15px;line-height:1.85;color:#1f2937}
.report-body h1{font-family:"Noto Serif SC","Songti SC",SimSun,serif;font-size:34px;line-height:1.3;color:#0b1322;margin:4px 0 18px;letter-spacing:-.01em;border-bottom:2px solid #e6d8bc;padding-bottom:14px}
.report-body h2{font-family:"Noto Serif SC","Songti SC",SimSun,serif;font-size:24px;line-height:1.35;color:#0b1322;margin:38px 0 12px;padding-bottom:7px;border-bottom:1px solid #d9cfbb;scroll-margin-top:20px}
.report-body h3{font-size:18px;line-height:1.45;color:#0c574f;margin:26px 0 8px;scroll-margin-top:20px}
.report-body h4{font-size:15.5px;color:#26344a;margin:18px 0 6px}
.report-body p{margin:8px 0 12px}
.report-body a{color:#0b6e64;text-decoration:underline;text-decoration-color:rgba(11,110,100,.3);text-underline-offset:3px}
.report-body a:hover{text-decoration-color:#0b6e64}
.report-body strong{color:#0e1727;font-weight:700}
.report-body ul,.report-body ol{padding-left:24px;margin:8px 0 14px}
.report-body li{margin:3px 0}
.report-body li>p{margin:4px 0}
.report-body blockquote{margin:14px 0;padding:10px 16px;border-left:3px solid var(--gold);background:#f8f4e9;border-radius:0 8px 8px 0;color:#38465a}
.report-body blockquote p{margin:4px 0}
.report-body hr{border:0;border-top:1px solid var(--line);margin:26px 0}
.report-body code{font-family:"JetBrains Mono",Consolas,"Courier New",monospace;font-size:.86em;background:#f1ece0;border:1px solid #e5dccb;border-radius:4px;padding:1px 5px;color:#4b3a1f;word-break:break-word}
.report-body pre{background:#101a2a;color:#e9e3d4;border-radius:10px;padding:14px 18px;overflow:auto;font-size:12.5px;line-height:1.65;margin:12px 0 18px;border:1px solid #26354a}
.report-body pre code{background:none;border:0;color:inherit;padding:0;font-size:inherit;word-break:normal;white-space:pre}
.table-wrap{overflow-x:auto;margin:12px 0 18px;border:1px solid var(--line);border-radius:8px;background:#fffdf9}
.report-body table{width:100%;border-collapse:collapse;margin:0;font-size:13px;line-height:1.65;min-width:520px}
.report-body th{background:#f1ebdf;text-align:left;font-weight:700;color:#1a2536;padding:8px 10px;border-bottom:1.5px solid #cdbfa7;white-space:nowrap}
.report-body td{padding:7px 10px;border-bottom:1px solid #eee7d9;vertical-align:top}
.report-body tr:last-child td{border-bottom:0}
.report-body tr:nth-child(even) td{background:#fcf9f3}
.report-body img{max-width:100%;height:auto;border-radius:8px}
.report-body p>img{display:block;margin:10px auto}
.report-body td img,.report-body th img,.report-body li img{display:inline-block;vertical-align:middle;border-radius:2px}
.report-body details{margin:10px 0;border:1px solid var(--line);border-radius:8px;padding:8px 12px;background:#fbf8f1}
.report-body summary{cursor:pointer;font-weight:600}
.page-foot{border-top:1px solid var(--line);margin-top:34px;padding-top:16px;font-size:12px;color:var(--muted);display:flex;gap:14px;flex-wrap:wrap;align-items:center}
.page-foot .grow{flex:1}
.page-foot a{color:#36596a}
.pdf-link{display:inline-flex;align-items:center;gap:5px;background:#0b6e64;color:#fff!important;padding:5px 11px;border-radius:6px;font-size:12px;text-decoration:none!important}
.pdf-link:hover{background:#085b53}
.report-end{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-top:28px;padding-top:18px;border-top:1px dashed #d9cfbb;font-size:13px}
.report-end a{font-weight:600}
@media(max-width:860px){
 .topbar-in,.roundbar-in,.shell{padding-left:16px;padding-right:16px}
 .paper{padding:26px 20px 30px;border-radius:10px;margin-top:0}
 .shell{padding-top:16px}
 .report-body h1{font-size:26px}
 .report-body h2{font-size:20px}
 .report-body{font-size:14.5px}
 .toc ol{columns:1}
 .docnav{margin-left:0;width:100%}
 .topnav{margin-left:0}
}
@media print{
 body{background:#fff}
 .topbar,.roundbar,.toc,.meta-row,.page-foot,.report-end{display:none!important}
 .shell{max-width:none;padding:0}
 .paper{box-shadow:none;border:0;border-radius:0;padding:0}
 .paper:before{display:none}
 .report-body pre,.table-wrap{page-break-inside:avoid}
}
"""

TEMPLATE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · 金宝游戏理解评测</title>
<meta name="description" content="{desc}">
<style>{css}</style>
</head>
<body>
<header class="topbar"><div class="topbar-in">
  <a class="brand" href="{overview}"><i class="diamond"></i>金宝 · 游戏理解评测</a>
  <nav class="topnav">
    <a href="{overview}">全部轮次总览</a>
    <a href="{board}">分能力域榜单</a>
    <a href="{cases}">Case Study 328 例</a>
    <a href="{index}">全部评测档案</a>
  </nav>
</div></header>
{roundbar}
<main class="shell"><article class="paper">
  <div class="eyebrow">{eyebrow}</div>
  <div class="pagetitle">金宝 · Game Understanding Benchmark <b>／</b> {shortlabel}</div>
  <div class="meta-row">
    <span>{roundlabel}</span><span class="dot"></span><span>公开评测档案</span><span class="dot"></span><span>中文阅读版 · 状态名统一中文</span>
    <span class="grow"></span>
    <a href="{source}">GitHub 源 Markdown ↗</a>
    {pdf}
  </div>
  {toc}
  <div class="report-body">{body}</div>
  <div class="report-end">
    <a href="{overview}">← 全部轮次总览</a>
    <a href="{index}">全部评测档案 →</a>
  </div>
  <footer class="page-foot">
    <span>金宝 · Game Understanding Benchmark</span><span class="grow"></span>
    <span>本页由 Markdown 源文件生成，供 GitHub Pages 阅读；原始 Markdown、raw JSON 与脚本保留在仓库。</span>
    <a href="{source}">GitHub 源文件</a>
  </footer>
</article></main>
</body>
</html>
"""


def strip_tags(s):
    return re.sub(r"<[^>]+>", "", s)


def gh_slugify(value, separator):
    """GitHub-like heading anchors (keeps CJK, drops punctuation, spaces -> '-')."""
    s = value.strip().lower()
    s = re.sub(r"[^\w\s-]", "", s, flags=re.UNICODE)
    s = re.sub(r"\s+", separator, s)
    return s


def rel_url(from_rel, to_rel):
    """relative URL from a docs-relative HTML file to a docs-relative target."""
    return posixpath.relpath(to_rel, posixpath.dirname(from_rel)) or to_rel


def fix_links(body, from_rel, generated):
    """Rewrite relative links in rendered HTML: Markdown -> generated HTML; directories/missing -> GitHub.

    from_rel / generated are docs-relative posix paths.
    """
    def repl(m):
        href = html.unescape(m.group(1))
        if re.match(r"^(?:https?:)?//|^mailto:|^#|^javascript:", href, re.I):
            return m.group(0)
        path, sep, frag = href.partition("#")
        if path.lower().endswith(".md"):
            # resolve relative to the Markdown source's directory (same dir as the HTML output)
            target = posixpath.normpath(posixpath.join(posixpath.dirname(from_rel), path))
            htarget = target[:-3] + ".html"
            if htarget in generated:
                newhref = posixpath.relpath(htarget, posixpath.dirname(from_rel))
                if sep:
                    newhref += "#" + frag
                return 'href="' + html.escape(newhref, quote=True) + '"'
            # Fallback: raw Markdown on GitHub
            if target.startswith("docs/"):
                target = target[5:]
            return 'href="' + REPO + "/" + target + '"'
        # non-Markdown relative link: leave files/pages; map directories or missing items to GitHub
        if not path or path.startswith("/"):
            return m.group(0)
        target = posixpath.normpath(posixpath.join(posixpath.dirname(from_rel), path))
        abs_target = os.path.join(DOCS, *target.split("/"))
        if os.path.isdir(abs_target) and not os.path.exists(os.path.join(abs_target, "index.html")):
            tree = "https://github.com/YuanCao1996/dsh-game-jinbao/tree/main/docs/" + target
            return 'href="' + tree + (("#" + frag) if sep else "") + '"'
        if not os.path.exists(abs_target) and target.startswith("benchmarks/"):
            # raw logs / optional files that are not published: link at GitHub instead of dead Pages URL
            return 'href="' + REPO + "/" + target + '"'
        return m.group(0)
    return re.sub(r'href="([^"]+)"', repl, body)


def render_page(md_rel, generated, is_index=False, top_index=False):
    """md_rel: docs-relative posix path of the Markdown source."""
    pdf = ""
    abs_md = os.path.join(DOCS, *md_rel.split("/"))
    text = open(abs_md, encoding="utf-8").read()
    md = markdown.Markdown(extensions=["tables", "fenced_code", "toc", "sane_lists"],
                           extension_configs={"toc": {"permalink": False, "slugify": gh_slugify}})
    body = md.convert(text)
    html_rel = md_rel[:-3] + ".html"
    # table wrappers for horizontal scroll
    body = re.sub(r"<table>", '<div class="table-wrap"><table>', body)
    body = re.sub(r"</table>", "</table></div>", body)
    # extract title from first h1
    m = re.search(r"<h1[^>]*>(.*?)</h1>", body, re.S)
    h1 = strip_tags(m.group(1)).strip() if m else os.path.basename(md_rel).replace(".md", "")
    title = h1
    if is_index:
        title = h1 or "金宝 · 游戏理解评测档案"
        roundbar = ""
        eyebrow = "BENCHMARK ARCHIVE"
        shortlabel = "全部评测档案"
        roundlabel = "R4–R9 · 各轮任务/样本不同，不拼统一总榜"
        toc = build_toc(body)
        source = REPO + "/" + md_rel
    else:
        parts = md_rel.split("/")
        if parts[0] == "benchmarks" and parts[1] in ROUNDS:
            rd = parts[1]
            info = ROUNDS[rd]
            doc = parts[-1].replace(".md", "")
            shortlabel = info["short"] + " · " + info["label"]
            roundlabel = info["short"] + " · " + info["label"]
            eyebrow = "BENCHMARK REPORT" if doc == "REPORT" else "BENCHMARK ARCHIVE"
            # active roundbar
            items = []
            for d in ROUND_DOC_ORDER:
                if ("benchmarks/" + rd + "/" + d + ".html") in generated:
                    lbl = DOC_LABEL[d]
                    cls = "active" if (doc == d and parts[-2] != "logos" and parts[-2] != "raw") else ""
                    href = rel_url(html_rel, "benchmarks/" + rd + "/" + d + ".html")
                    items.append(f'<a class="{cls}" href="{href}">{lbl}</a>')
            # site / pdf / logo
            site_md = "docs/benchmarks/" + rd + "/site/index.html"
            if os.path.exists(os.path.join(DOCS, "benchmarks", rd, "site", "index.html")):
                href = rel_url(html_rel, "benchmarks/" + rd + "/site/index.html")
                items.append(f'<a href="{href}">本轮看板 ↗</a>')
            pdf_rel = "benchmarks/" + rd + "/site/" + "Round" + info["short"].split()[-1] + "-Report.pdf"
            if not os.path.exists(os.path.join(DOCS, *pdf_rel.split("/"))):
                # locate any Round*-Report.pdf
                sd = os.path.join(DOCS, "benchmarks", rd, "site")
                pdfs = sorted([f for f in os.listdir(sd) if f.endswith(".pdf")]) if os.path.isdir(sd) else []
                pdf_rel = ("benchmarks/" + rd + "/site/" + pdfs[0]) if pdfs else None
            pdf = ""
            if pdf_rel and os.path.exists(os.path.join(DOCS, *pdf_rel.split("/"))):
                p_href = rel_url(html_rel, pdf_rel)
                items.append(f'<a class="pdf" href="{p_href}">PDF ↘</a>')
                pdf = f'<a class="pdf-link" href="{p_href}">PDF 下载</a>'
            roundbar = ('<div class="roundbar"><div class="roundbar-in">'
                        f'<span class="round-id">{info["short"]}</span><span class="round-label">{html.escape(info["label"])}</span>'
                        f'<nav class="docnav">{"".join(items)}</nav></div></div>')
            toc = build_toc(body)
            source = REPO + "/" + md_rel
        else:
            roundbar = ""; toc = build_toc(body); eyebrow = "BENCHMARK ARCHIVE"; shortlabel = "金宝 · 游戏理解评测"
            roundlabel = ""; source = REPO + "/" + md_rel
    overview = "../overview/index.html" if top_index else rel_url(html_rel, "overview/index.html")
    cases = rel_url(html_rel, "case-study/index.html")
    index = rel_url(html_rel, "benchmarks/index.html")
    board = rel_url(html_rel, "leaderboard/index.html")
    # avoid self-link oddity on index
    if is_index:
        overview = rel_url(html_rel, "overview/index.html")
        index = "index.html" if html_rel == "benchmarks/index.html" else rel_url(html_rel, "benchmarks/index.html")
    body = fix_links(body, html_rel, generated)
    # link label cleanup (remove .md from visible link text now that it opens HTML)
    def clean_a(ma):
        tag, inner, close = ma.group(1), ma.group(2), ma.group(3)
        new = inner
        for a, b in [("完整 REPORT.md", "完整报告"), ("REPORT.md", "报告"), ("PROMPTS.md", "PROMPTS"),
                     ("SCENARIOS.md", "SCENARIOS"), ("DECISION_RUBRIC.md", "评分手册"), ("README.md", "README")]:
            new = new.replace(a, b)
        return tag + new + close
    body = re.sub(r'(<a\b[^>]*href="[^"]*\.html[^"]*"[^>]*>)(.*?)(</a>)', clean_a, body, flags=re.S)
    desc = strip_tags(re.split(r"</p>", body)[0])[:160] if body else title
    page = TEMPLATE.format(title=html.escape(title), desc=html.escape(desc), css=CSS, body=body,
                           overview=overview, cases=cases, index=index, roundbar=roundbar,
                           eyebrow=eyebrow, shortlabel=html.escape(shortlabel), roundlabel=html.escape(roundlabel),
                           source=source, pdf=pdf, toc=toc, board=board)
    out = os.path.join(DOCS, *html_rel.split("/"))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8").write(page)
    return html_rel


def build_toc(body):
    items = []
    for m in re.finditer(r'<h2[^>]*id="([^"]+)"[^>]*>(.*?)</h2>', body, re.S):
        txt = strip_tags(m.group(2)).strip()
        if txt and "目录" != txt:
            items.append(f'<li><a href="#{html.escape(m.group(1))}">{html.escape(txt)}</a></li>')
    if not items:
        return ""
    # only show a compact TOC when there are at least 3 sections; 2 is still useful
    return ('<details class="toc" open><summary>本页目录</summary><ol>'
            + "".join(items[:24]) + "</ol></details>")


def discover_docs():
    docs = []
    # top-level benchmark README -> index.html + README.html
    docs.append("benchmarks/README.md")
    for rd in ROUNDS:
        rd_abs = os.path.join(B, rd)
        if not os.path.isdir(rd_abs):
            continue
        for f in sorted(os.listdir(rd_abs)):
            if f.endswith(".md"):
                docs.append("benchmarks/" + rd + "/" + f)
        for sub in ("logos",):
            sub_abs = os.path.join(rd_abs, sub)
            if os.path.isdir(sub_abs):
                for f in sorted(os.listdir(sub_abs)):
                    if f.endswith(".md"):
                        docs.append("benchmarks/" + rd + "/" + sub + "/" + f)
    return docs


def rewrite_pages_links(generated):
    """Point all Pages-facing .md links at generated .html pages; return list of changes."""
    targets = []
    for dp, dns, fns in os.walk(DOCS):
        dns[:] = [d for d in dns if d not in ("source", "images", "logos", "raw")]
        for f in fns:
            if f.endswith(".html"):
                targets.append(os.path.join(dp, f))
    targets += [os.path.join(DOCS, *g.split("/")) for g in generated if g.endswith(".html")]
    changed = []
    for p in sorted(set(targets)):
        old = open(p, encoding="utf-8").read()
        new = old
        # Special-case: overview's stale ../../docs/benchmarks/README.md link -> benchmarks/index.html
        new = new.replace('href="../../docs/benchmarks/README.md"', 'href="../benchmarks/index.html"')
        new = new.replace('href="../../docs/benchmarks/README.md#', 'href="../benchmarks/index.html#')
        def repl(m):
            href = m.group(1)
            if re.match(r"^(?:https?:)?//|^mailto:|^#|^javascript:", href, re.I):
                return m.group(0)
            path, sep, frag = href.partition("#")
            if not path.lower().endswith(".md"):
                return m.group(0)
            # resolve using URL semantics from the HTML file's directory
            rel_html = os.path.relpath(p, DOCS).replace("\\", "/")
            # BUG guard: os.path.relpath of docs root path
            target = posixpath.normpath(posixpath.join(posixpath.dirname(rel_html), path))
            htarget = target[:-3] + ".html"
            if htarget in generated:
                nh = posixpath.relpath(htarget, posixpath.dirname(rel_html))
                if sep:
                    nh += "#" + frag
                return 'href="' + nh + '"'
            # raw markdown on GitHub fallback
            if target.startswith("docs/"):
                target = target[5:]
            return 'href="' + REPO + "/" + target + '"'
        new = re.sub(r'href="([^"]+)"', repl, new)
        # Remove ".md" from visible anchor text for links that now open HTML
        def clean_a(ma):
            tag, inner, close = ma.group(1), ma.group(2), ma.group(3)
            n = inner
            for a, b in [("完整 REPORT.md", "完整报告"), ("REPORT.md", "报告"), ("PROMPTS.md", "PROMPTS"),
                         ("SCENARIOS.md", "SCENARIOS"), ("DECISION_RUBRIC.md", "评分手册"), ("README.md", "README")]:
                n = n.replace(a, b)
            return tag + n + close
        new = re.sub(r'(<a\b[^>]*href="[^"]*\.html[^"]*"[^>]*>)(.*?)(</a>)', clean_a, new, flags=re.S)
        if new != old:
            open(p, "w", encoding="utf-8").write(new)
            changed.append(os.path.relpath(p, DOCS).replace("\\", "/"))
    return changed


def main():
    docs = discover_docs()
    # HTML targets (docs-relative)
    generated = {d[:-3] + ".html" for d in docs}
    generated.add("benchmarks/index.html")
    generated.add("benchmarks/README.html")
    for d in docs:
        if d == "benchmarks/README.md":
            continue
        render_page(d, generated)
    render_page("benchmarks/README.md", generated, is_index=True, top_index=True)
    readme_path = os.path.join(DOCS, "benchmarks", "README.html")
    idx_path = os.path.join(DOCS, "benchmarks", "index.html")
    open(idx_path, "w", encoding="utf-8").write(open(readme_path, encoding="utf-8").read())
    changed = rewrite_pages_links(generated)
    print(f"built {len(generated)} HTML docs; rewrote links in {len(changed)} pages")
    for c in changed:
        print("  ", c)


if __name__ == "__main__":
    main()
