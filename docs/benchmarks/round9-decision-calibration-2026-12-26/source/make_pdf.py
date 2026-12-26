#!/usr/bin/env python3
# Minimal print-friendly Markdown -> HTML for REPORT.md, then Chrome print-to-PDF.
import html
import re
import subprocess
import os

ROOT = r"D:\work\DSH\deliverables\round9-decision-calibration-2026-12-26"
md = open(os.path.join(ROOT, "REPORT.md"), encoding="utf-8").read()


def inline(s):
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', s)
    return s


def table_html(lines):
    rows = []
    for l in lines:
        cells = [c.strip() for c in l.strip().strip("|").split("|")]
        rows.append(cells)
    out = ['<table>']
    head = rows[0]
    out.append("<thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>")
    for r in rows[2:]:
        out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>")
    out.append("</tbody></table>")
    return "\n".join(out)


body = []
lines = md.splitlines()
i = 0
in_list = None
while i < len(lines):
    l = lines[i]
    if l.startswith("```"):
        lang = l.strip("`").strip()
        i += 1
        buf = []
        while i < len(lines) and not lines[i].startswith("```"):
            buf.append(html.escape(lines[i])); i += 1
        body.append('<pre class="code"><code>' + "\n".join(buf) + "</code></pre>")
        i += 1
        continue
    if l.startswith("|"):
        tbl = []
        while i < len(lines) and lines[i].startswith("|"):
            tbl.append(lines[i]); i += 1
        body.append(table_html(tbl))
        continue
    if re.match(r"^#{1,4} ", l):
        level = len(l.split(" ")[0])
        body.append(f"<h{level}>{inline(l[level+1:])}</h{level}>")
        i += 1
        continue
    if l.strip() == "---":
        body.append("<hr>"); i += 1; continue
    if l.startswith(">"):
        buf = []
        while i < len(lines) and lines[i].startswith(">"):
            buf.append(inline(lines[i].lstrip("> ").strip())); i += 1
        body.append('<blockquote>' + "<br>".join(buf) + "</blockquote>")
        continue
    if re.match(r"^\s*[-*] ", l):
        items = []
        while i < len(lines) and re.match(r"^\s*[-*] ", lines[i]):
            items.append("<li>" + inline(re.sub(r"^\s*[-*] ", "", lines[i])) + "</li>"); i += 1
        body.append("<ul>" + "".join(items) + "</ul>")
        continue
    if re.match(r"^\s*\d+\. ", l):
        items = []
        while i < len(lines) and re.match(r"^\s*\d+\. ", lines[i]):
            items.append("<li>" + inline(re.sub(r"^\s*\d+\. ", "", lines[i])) + "</li>"); i += 1
        body.append("<ol>" + "".join(items) + "</ol>")
        continue
    if not l.strip():
        i += 1; continue
    buf = [l]
    i += 1
    while i < len(lines) and lines[i].strip() and not re.match(r"^(#{1,4} |\||```|>|---|\s*[-*] |\s*\d+\. )", lines[i]):
        buf.append(lines[i]); i += 1
    body.append("<p>" + inline(" ".join(buf)) + "</p>")

CSS = """
@page{size:A4;margin:16mm 14mm 16mm 14mm}
*{box-sizing:border-box}
body{font-family:"Noto Sans SC","Microsoft YaHei",Arial,sans-serif;font-size:9.6pt;line-height:1.62;color:#1c2535;margin:0}
h1{font-family:"Noto Serif SC","SimSun",serif;font-size:26pt;line-height:1.25;color:#0b1322;border-bottom:3px solid #ad874a;padding-bottom:10px;margin:0 0 10px}
h2{font-family:"Noto Serif SC","SimSun",serif;font-size:16pt;color:#0b1322;margin:22px 0 8px;border-bottom:1px solid #d8d1c2;padding-bottom:5px;page-break-after:avoid}
h3{font-size:11.6pt;margin:15px 0 6px;color:#0d6e64;page-break-after:avoid}
h4{font-size:10.2pt;margin:10px 0 4px}
p{margin:5px 0 7px}
a{color:#0d6e64;text-decoration:none}
code{font-family:Consolas,"JetBrains Mono",monospace;font-size:8.7pt;background:#f2eee4;padding:1px 3px;border-radius:3px}
pre.code{background:#1c2535;color:#e8e3d6;padding:9px 11px;border-radius:7px;font-size:8.2pt;line-height:1.55;white-space:pre-wrap;page-break-inside:avoid}
table{width:100%;border-collapse:collapse;font-size:8.1pt;margin:7px 0 10px;page-break-inside:auto}
thead{display:table-header-group}
tr{page-break-inside:avoid}
th{background:#f0ebdf;text-align:left;padding:4px 5px;border-bottom:1.5px solid #c9bfa9;font-weight:700;color:#111827}
td{padding:4px 5px;border-bottom:1px solid #e7e0d2;vertical-align:top}
td img{width:13px!important;height:13px!important;vertical-align:middle;margin-right:2px}
blockquote{border-left:3px solid #ad874a;background:#f8f4ea;margin:8px 0;padding:6px 10px;color:#4a5567;font-size:9pt}
ul,ol{margin:4px 0 8px;padding-left:20px}li{margin:2px 0}
hr{border:0;border-top:1px solid #d8d1c2;margin:14px 0}
strong{color:#111827}
"""

htmlout = f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>金宝决策评审校准 Round 9</title><style>{CSS}</style></head><body>{''.join(body)}</body></html>"""
out_html = os.path.join(ROOT, "report-print.html")
open(out_html, "w", encoding="utf-8").write(htmlout)
pdf = os.path.join(ROOT, "site", "Round9-Report.pdf")
chrome = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--disable-extensions",
                "--user-data-dir=" + os.path.join(ROOT, "..", "..", ".tmp", "jev-eval", "round6", "chrome-pdf"),
                "--no-pdf-header-footer", "--print-to-pdf=" + pdf, "file:///" + out_html.replace("\\", "/")],
               check=True, timeout=120)
print("wrote", pdf, os.path.getsize(pdf))
