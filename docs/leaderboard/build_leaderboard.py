#!/usr/bin/env python3
"""Build docs/leaderboard/index.html — per-capability leaderboards, no cross-task total.

Reads the current R7/R8/R9 summaries so the page never invents numbers. Run:
    python docs/leaderboard/build_leaderboard.py
"""
import html
import json
import os
from urllib.parse import quote

DOCS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(DOCS, "benchmarks")
OUT = os.path.dirname(os.path.abspath(__file__))
OV = "../overview/index.html"
CS = "../case-study/index.html"
INDEX = "../benchmarks/index.html"

NAME = {
    "kimi-k3.2-flash": "Kimi K3.2 Flash",
    "gpt-6-luna": "GPT-6 Luna",
    "gpt-5.6-luna": "GPT-5.6 Luna",
    "deepseek-v4.1-flash": "DeepSeek V4.1 Flash",
    "deepseek-v4.1-flash-fast": "DeepSeek V4.1 Flash Fast",
    "minimax-m3.1-flash": "MiniMax M3.1 Flash",
    "glm-5.3-flash": "GLM-5.3 Flash",
    "mimo-v2.6-flash": "MiMo V2.6 Flash",
    "qwen3.8-flash": "Qwen3.8 Flash",
    "hy4-flash": "Hy4.1 Flash",
}
SHORT = {"deepseek-v4.1-flash": "DS-base", "deepseek-v4.1-flash-fast": "DS-fast"}
LOGO = {
    "kimi-k3.2-flash": ("kimi", "#111827"),
    "qwen3.8-flash": ("qwen", "#6757e8"),
    "mimo-v2.6-flash": ("xiaomi", "#ff6900"),
    "glm-5.3-flash": ("glm", "#2f5cff"),
    "gpt-6-luna": ("openai", "#10a37f"),
    "deepseek-v4.1-flash": ("deepseek", "#4d6bfe"),
    "deepseek-v4.1-flash-fast": ("deepseek", "#4d6bfe"),
    "minimax-m3.1-flash": ("minimax", "#e84a5f"),
    "gpt-5.6-luna": ("openai", "#64748b"),
    "hy4-flash": ("hy4", "#0052d9"),
}
LOGOS = "../benchmarks/round6-state-v2-2026-12-26/logos/"
R7 = "../benchmarks/round7-multi-scenario-2026-12-26"
R8 = "../benchmarks/round8-sample-expansion-2026-12-26"
R9 = "../benchmarks/round9-decision-calibration-2026-12-26"
R6 = "../benchmarks/round6-state-v2-2026-12-26"


def load(rel):
    with open(os.path.join(B, rel), encoding="utf-8") as f:
        return json.load(f)


def pct(x, n=1):
    return f"{x * 100:.{n}f}%"


def name(k):
    return NAME.get(k, k)


def lg(k, size="sm"):
    slug, color = LOGO[k]
    return (f'<span class="mlogo mlogo-{size}" style="background:{color}" title="{html.escape(name(k))}">'
            f'<img src="{LOGOS}{slug}.svg?v=2" alt="{html.escape(name(k))} 标识"></span>')


def mlabel(k, bold=False, size="sm"):
    txt = f'<b>{html.escape(name(k))}</b>' if bold else html.escape(name(k))
    return f'{lg(k, size)}{txt}'


def tiecell(keys, title, sub):
    return (f'<div class="tie-models">{"".join(lg(k) for k in keys)}</div>'
            f'<b>{title}</b><span class="why">{sub}</span>')


CSS = r"""
:root{--ink:#162033;--muted:#5f6b7c;--line:#e2dacb;--paper:#fdfbf7;--gold:#c9a45c;--gold-d:#8f6d31;--teal:#0b6e64;--navy:#0b1322;--soft:#f3eee3}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:#ede7dc;color:var(--ink);font-family:"Noto Sans SC","Microsoft YaHei","PingFang SC",Arial,sans-serif;font-size:15px;line-height:1.75;-webkit-font-smoothing:antialiased}
a{color:var(--teal);text-decoration:none}a:hover{text-decoration:underline}
.topbar{background:linear-gradient(120deg,#0b1322 0%,#12253a 62%,#0e2133 100%);border-bottom:2px solid var(--gold);color:#f5efe2}
.topbar-in{max-width:1180px;margin:0 auto;padding:15px 28px;display:flex;align-items:center;gap:22px;flex-wrap:wrap}
.brand{display:inline-flex;align-items:center;gap:10px;color:#fff7e8;font-family:"Noto Serif SC","Songti SC",SimSun,serif;font-size:18px;font-weight:700;letter-spacing:.02em;white-space:nowrap}
.brand:hover{text-decoration:none;color:#fff}
.diamond{width:12px;height:12px;background:linear-gradient(135deg,#f0cf8f,#b58c4c);transform:rotate(45deg);display:inline-block;box-shadow:0 0 0 3px rgba(201,164,92,.15)}
.topnav{margin-left:auto;display:flex;gap:6px;flex-wrap:wrap;font-size:13px}
.topnav a{color:#d5deea;padding:5px 10px;border-radius:6px;white-space:nowrap}
.topnav a:hover{background:rgba(255,255,255,.09);color:#fff;text-decoration:none}
.topnav a.active{background:rgba(201,164,92,.17);color:#f6dfb0;box-shadow:inset 0 0 0 1px rgba(201,164,92,.35)}
.shell{max-width:1180px;margin:0 auto;padding:26px 28px 54px}
.hero{background:radial-gradient(1000px 380px at 88% 8%,rgba(201,164,92,.17),transparent 60%),linear-gradient(125deg,#0b1322 0%,#102338 55%,#0c1c2d 100%);border:1px solid rgba(201,164,92,.32);border-radius:16px;padding:38px 46px 34px;color:#f5efe2;position:relative;overflow:hidden;box-shadow:0 18px 46px rgba(15,22,34,.2)}
.hero:after{content:"01 / 02 / 03";position:absolute;right:34px;bottom:20px;font-family:"JetBrains Mono",Consolas,monospace;font-size:11px;letter-spacing:.24em;color:rgba(201,164,92,.5)}
.eyebrow{font-family:"JetBrains Mono",Consolas,monospace;font-size:10.5px;letter-spacing:.16em;text-transform:uppercase;color:#d8bc84;margin:0 0 10px}
.hero h1{font-family:"Noto Serif SC","Songti SC",SimSun,serif;font-size:46px;line-height:1.18;margin:0 0 12px;color:#fff8ea;letter-spacing:-.01em}
.hero h1 em{font-style:normal;color:#e4c58d}
.hero-lede{font-size:16px;max-width:790px;color:#cdd8e5;margin:0 0 16px;line-height:1.8}
.hero-lede b{color:#fff8ea}
.hero-chips{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 18px;font-size:12px}
.hero-chips span{padding:4px 10px;border:1px solid rgba(201,164,92,.35);border-radius:999px;color:#e8d3a7;background:rgba(201,164,92,.08)}
.hero-actions{display:flex;gap:8px;flex-wrap:wrap;font-size:13px}
.hero-actions a{padding:7px 13px;border-radius:7px;border:1px solid rgba(255,255,255,.18);color:#e5edf5}
.hero-actions a:hover{text-decoration:none;border-color:#d8bc84;color:#fff3da;background:rgba(201,164,92,.1)}
.hero-actions a.primary{background:#c9a45c;color:#172033;border-color:#c9a45c;font-weight:700}
.hero-actions a.primary:hover{background:#e0c184;color:#172033}
.paper{background:var(--paper);border:1px solid #ded5c4;border-radius:14px;box-shadow:0 18px 50px rgba(29,35,45,.12);padding:34px 46px 38px;margin-top:18px;position:relative;overflow:hidden}
.paper:before{content:"";position:absolute;top:0;left:0;right:0;height:5px;background:linear-gradient(90deg,#b88d4f,#e1c58e 45%,#0b6e64)}
.section-head{display:flex;align-items:flex-end;gap:16px;flex-wrap:wrap;margin:2px 0 7px}
.section-head h2{font-family:"Noto Serif SC","Songti SC",SimSun,serif;font-size:25px;line-height:1.3;margin:0;color:#0b1322}
.section-head .kicker{font-family:"JetBrains Mono",Consolas,monospace;font-size:10px;letter-spacing:.15em;text-transform:uppercase;color:var(--gold-d);margin-bottom:3px}
.section-head .side{margin-left:auto;color:var(--muted);font-size:12px;text-align:right}
.section-sub{color:#485569;font-size:13.5px;margin:4px 0 14px;line-height:1.7}
.section-sub b{color:#162033}
.law{display:flex;gap:10px;flex-wrap:wrap;margin:12px 0 0}
.law span{font-size:12px;padding:5px 10px;border-radius:6px;background:#f3eee3;border:1px solid #e5dccb;color:#465268}
.law span b{color:#0b5a51}
.table-wrap{overflow-x:auto;border:1px solid var(--line);border-radius:10px;background:#fffdf9}
table.board{width:100%;border-collapse:collapse;font-size:13px;line-height:1.55;min-width:960px}
table.board th{background:#f1ebdf;text-align:left;padding:10px 11px;border-bottom:1.5px solid #cdbfa7;color:#233147;white-space:nowrap;font-size:12px}
table.board td{padding:10px 11px;border-bottom:1px solid #eee7d9;vertical-align:middle}
table.board tr:last-child td{border-bottom:0}
table.board tr:nth-child(even) td{background:#fcf9f3}
table.board td.dom{font-weight:700;white-space:nowrap;color:#101b2c}
table.board td.dom small{display:block;font-weight:400;font-size:11px;color:var(--muted);margin-top:2px}
table.board td.meta{white-space:nowrap;color:#59667a;font-size:12px}
table.board td.rank1{font-weight:700;color:#172033}
table.board td.rank1 .who{color:#8f6d31}
table.board td.rank2,table.board td.rank3{color:#26344a}
table.board .score{font-family:"JetBrains Mono",Consolas,monospace;font-size:12.5px;font-weight:700;color:#172033;white-space:nowrap}
table.board td.links{white-space:nowrap}
table.board td.links a{margin-right:7px;font-size:12px}
table.board .why{display:block;font-weight:400;font-size:11px;color:var(--muted);margin-top:2px;line-height:1.45}
.leaders{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:14px 0 4px}
.lead{background:#f8f4ea;border:1px solid #e6dcc8;border-radius:9px;padding:10px 12px;font-size:12px;line-height:1.55}
.lead-top{display:flex;align-items:center;gap:4px;flex-wrap:wrap;margin-bottom:3px}
.lead b{display:inline;font-size:13px;color:#162033;margin-bottom:2px}
.lead span{color:#5c687a}
.mlogo{display:inline-flex;align-items:center;justify-content:center;flex:0 0 auto;vertical-align:middle;border-radius:6px;box-shadow:0 1px 3px rgba(16,24,40,.14);margin-right:5px;overflow:hidden}
.mlogo img{display:block;object-fit:contain}
.mlogo-sm{width:24px;height:24px;border-radius:7px}.mlogo-sm img{width:14px;height:14px}
.mlogo-card{width:26px;height:26px;border-radius:7px;margin-right:0}.mlogo-card img{width:15px;height:15px}
.mlogo-lead{width:24px;height:24px;border-radius:7px;margin-right:0}.mlogo-lead img{width:14px;height:14px}
.tie-models{display:flex;align-items:center;gap:3px;margin-bottom:3px;flex-wrap:wrap}
.tie-models .mlogo{margin-right:0}
.nowrap{white-space:nowrap}
.domain-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin:8px 0 4px}
.domain{background:#fffdf9;border:1px solid #e2d9c8;border-radius:11px;padding:17px 18px 14px;position:relative;overflow:hidden}
.domain:before{content:"";position:absolute;left:0;top:0;bottom:0;width:3px;background:linear-gradient(#d1af72,#0b6e64)}
.dhead{display:flex;gap:9px;align-items:flex-start}
.dnum{font-family:"JetBrains Mono",Consolas,monospace;font-size:11px;color:#a28450;letter-spacing:.08em;margin-top:3px}
.dtitle{font-family:"Noto Serif SC","Songti SC",SimSun,serif;font-size:20px;line-height:1.35;color:#0b1322;margin:0}
.dtitle small{font-family:"Noto Sans SC","Microsoft YaHei",sans-serif;font-size:11px;font-weight:400;color:var(--muted);margin-left:5px;letter-spacing:0}
.dtags{margin-left:auto;display:flex;gap:5px;flex-wrap:wrap;justify-content:flex-end}
.tag{font-size:10.5px;padding:2px 7px;border-radius:999px;background:#f1ebdf;color:#5d523d;border:1px solid #e5dccb;white-space:nowrap}
.tag.r7{background:#eef6f1;color:#185d4b;border-color:#cfe5d9}
.tag.r8{background:#f3f1ff;color:#4b3c8b;border-color:#dcd7f1}
.tag.r9{background:#fbf2df;color:#7c5a20;border-color:#eddab3}
.tag.pilot{background:#f7f1e7;color:#7b6241;border-color:#e7dac5}
.dmetric{font-size:11.5px;color:var(--muted);margin:5px 0 8px}
.podium{display:grid;gap:4px;margin:2px 0 8px}
.prow{display:grid;grid-template-columns:26px 28px minmax(0,1fr) auto;gap:8px;align-items:center;padding:6px 8px;border-radius:7px;background:#fbf8f2;border:1px solid transparent}
.prow .mlogo{margin-right:0}
.prow.first{background:#fbf6e9;border-color:#eedfbe}
.medal{width:22px;height:22px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font-family:"JetBrains Mono",Consolas,monospace;font-size:10px;font-weight:700;color:#172033;background:#e9dfc8}
.prow.first .medal{background:#c9a45c;color:#172033}.prow.second .medal{background:#cfd6de}.prow.third .medal{background:#d9b596}
.pname{font-size:13px;font-weight:600;color:#1a2536;min-width:0}
.pname small{display:block;font-weight:400;font-size:11px;color:var(--muted);line-height:1.4}
.pscore{font-family:"JetBrains Mono",Consolas,monospace;font-size:14px;font-weight:700;color:#143c37;white-space:nowrap}
.pnote{font-size:12px;color:#4d5a6e;line-height:1.68;margin:0 0 8px}
.pnote b{color:#172033}
.pnote.warn{background:#f8f4ea;border-left:2px solid #cdac72;padding:6px 9px;border-radius:0 5px 5px 0;color:#5a4a30}
.dlinks{display:flex;gap:10px;flex-wrap:wrap;font-size:12px;padding-top:2px}
.dlinks a{font-weight:600}
.dlinks a.ghost{color:#526174;font-weight:400}
.howto{margin-top:26px;background:#f7f3ea;border:1px solid var(--line);border-radius:11px;padding:18px 20px 14px}
.howto h2{font-family:"Noto Serif SC","Songti SC",SimSun,serif;font-size:21px;margin:0 0 8px;color:#0b1322}
.howto ol{margin:6px 0 0;padding-left:21px;color:#3d4a5d;font-size:13px;line-height:1.8}
.howto li{margin:5px 0}
.howto b{color:#142033}
.howto code{font-family:"JetBrains Mono",Consolas,monospace;font-size:.86em;background:#efe9db;border:1px solid #e2d8c4;border-radius:4px;padding:1px 4px;color:#4b3a1f}
.bottom-cta{display:flex;gap:8px;flex-wrap:wrap;margin-top:20px}
.bottom-cta a{padding:7px 12px;border:1px solid #d9cfbb;border-radius:7px;font-size:12px;background:#fbf8f1}
.bottom-cta a.primary{background:#0b6e64;border-color:#0b6e64;color:#fff}
.page-foot{border-top:1px solid var(--line);margin-top:24px;padding-top:14px;font-size:12px;color:var(--muted);display:flex;gap:12px;flex-wrap:wrap}
.page-foot .grow{flex:1}
@media(max-width:960px){.leaders{grid-template-columns:repeat(2,minmax(0,1fr))}.domain-grid{grid-template-columns:1fr}}
@media(max-width:860px){
 .topbar-in,.shell{padding-left:16px;padding-right:16px}
 .shell{padding-top:14px}
 .hero{padding:26px 20px 24px;border-radius:11px}
 .hero h1{font-size:34px}
 .hero-lede{font-size:14.5px}
 .paper{padding:24px 18px 26px;border-radius:10px}
 .section-head .side{display:none}
 .dhead{flex-wrap:wrap}
 .dtags{margin-left:0;width:100%;justify-content:flex-start}
 .dtitle{font-size:18px}
}
@media print{.topbar,.hero-actions,.bottom-cta{display:none!important}body{background:#fff}.hero{background:#fff;color:#111;border:1px solid #ccc}.hero h1,.hero-lede,.hero-lede b{color:#111}.paper{box-shadow:none}.shell{padding:0}.domain,.paper{break-inside:avoid}}
"""


def top3_rows(kind, entries):
    """entries: list of (rank_label, css_class, key, score, sub)."""
    out = []
    for lab, cls, key, score, sub in entries:
        out.append(
            f'<div class="prow {cls}"><span class="medal">{lab}</span>'
            f'{lg(key, "card")}'
            f'<span class="pname">{html.escape(name(key))}'
            + (f'<small>{html.escape(sub)}</small>' if sub else "")
            + f'</span><span class="pscore">{score}</span></div>'
        )
    return "".join(out)


def build():
    state = load("round7-multi-scenario-2026-12-26/round7-state-summary.json")
    aug = load("round7-multi-scenario-2026-12-26/round7-augment-summary.json")
    eq = load("round7-multi-scenario-2026-12-26/round7-equipment-summary.json")
    hud = load("round8-sample-expansion-2026-12-26/round8-hud-summary.json")
    hero = load("round8-sample-expansion-2026-12-26/round8-hero-summary.json")
    dec = load("round8-sample-expansion-2026-12-26/round8-decision-summary.json")
    sr = load("round9-decision-calibration-2026-12-26/raw/sr_summary.json")
    cal = load("round9-decision-calibration-2026-12-26/raw/gold_calibrated_summary.json")

    # ---- state R7
    st = []
    for i, k in enumerate(state["ranking_acc"][:3], 1):
        m = state["models"][k]
        st.append((i, ["first", "second", "third"][i - 1], k, pct(m["acc"]), f'{m["ok"]}/{m["n"]} 次对 · 10 模型 × 2 轮'))
    # ---- augment R7
    au = []
    for i, k in enumerate(aug["ranking"][:3], 1):
        m = aug["models"][k]
        au.append((i, ["first", "second", "third"][i - 1], k, pct(m["partial"]),
                   f'{m["all3"]}/{m["n"]} 三张全对 · 非法 JSON {m["invalid_json"]}'))
    # ---- equipment R7 (top four tied 100%)
    eq_top = [k for k in eq["ranking"] if abs(eq["models"][k]["mean_partial"] - 1.0) < 1e-9]
    eq_rows = []
    for k in eq_top:
        m = eq["models"][k]
        eq_rows.append(("1", "first", k, "100%", f'{m["exact_all"]}/{m["n"]} 次全对 · 5 例 pilot'))
    # ---- HUD R8
    hu = []
    for i, k in enumerate(hud["ranking"][:3], 1):
        m = hud["models"][k]
        tie = i == 3 and abs(m["mean_partial"] - hud["models"][hud["ranking"][1]]["mean_partial"]) < 1e-9
        lab = "2" if tie else str(i)
        cls = "second" if tie else ["first", "second", "third"][i - 1]
        hu.append((lab, cls, k, pct(m["mean_partial"]), f'{m["exact_all"]}/{m["n"]} 次全对 · {m["fields_ok"]}/{m["fields_n"]} 字段'))
    # ---- hero R8
    he = []
    for i, k in enumerate(hero["ranking"][:3], 1):
        m = hero["models"][k]
        tie = i == 3 and abs(m["mean_partial"] - hero["models"][hero["ranking"][1]]["mean_partial"]) < 1e-9
        lab = "2" if tie else str(i)
        cls = "second" if tie else ["first", "second", "third"][i - 1]
        he.append((lab, cls, k, pct(m["mean_partial"]), f'{m["exact_order"]}/{m["n"]} 次顺序全对 · {m["hits"]}/{m["truth_total"]} 命中'))
    # ---- decision R8
    de = []
    for i, k in enumerate(dec["ranking"][:3], 1):
        m = dec["models"][k]
        de.append((i, ["first", "second", "third"][i - 1], k, f'{m["overall_mean"]:.2f}', f'4 维均分 · 断言全过 {m["assert_all_pass"]}/{m["n_scores"]} · unsafe {m["unsafe_rate"]*100:.1f}%'))
    # ---- SR R9
    sr_top_acc = max(m["acc"] for m in sr["models"].values())
    sr_top = [k for k in sr["ranking"] if abs(sr["models"][k]["acc"] - sr_top_acc) < 1e-9]
    sr_rows = []
    for k in sr_top:
        m = sr["models"][k]
        sr_rows.append(("1", "first", k, pct(m["acc"]), f'{m["correct"]}/{m["n"]} 次对 · 20 帧 × 2 轮'))
    # calibrated judge facts
    cal_major = cal["majority"]
    cal_judges = cal["judges"]
    cal_line = "、".join(f'{name(k)} {pct(v["acc"], 0)}' for k, v in cal_judges.items())
    cal_unsafe = cal_major["per"]["unsafe_claim"]["acc"]

    # ---- table rows
    def cell_rank(entries):
        return entries if entries else "—"
    table_rows = [
        ("状态识别", "R7 · 148 帧 / 2,960 次", "10 模型 × 2 轮 · 14 状态",
         f'{mlabel(state["ranking_acc"][0], True)} <span class="score">{pct(state["models"][state["ranking_acc"][0]]["acc"])}</span>',
         f'{mlabel(state["ranking_acc"][1])} <span class="score">{pct(state["models"][state["ranking_acc"][1]]["acc"])}</span>',
         f'{mlabel(state["ranking_acc"][2])} <span class="score">{pct(state["models"][state["ranking_acc"][2]]["acc"])}</span>',
         f'{R7}/site/index.html', f'{R7}/REPORT.html'),
        ("强化选择", "R7 · 118 例 / 2,360 次", "10 模型 × 2 轮 · 部分分",
         f'{mlabel(aug["ranking"][0], True)} <span class="score">{pct(aug["models"][aug["ranking"][0]]["partial"])}</span>',
         f'{mlabel(aug["ranking"][1])} <span class="score">{pct(aug["models"][aug["ranking"][1]]["partial"])}</span>',
         f'{mlabel(aug["ranking"][2])} <span class="score">{pct(aug["models"][aug["ranking"][2]]["partial"])}</span>',
         f'{R7}/site/index.html', f'{R7}/REPORT.html'),
        ("装备识别", "R7 · 5 例 pilot / 100 次", "10 模型 × 2 轮 · 平均分（pilot）",
         tiecell(eq_top, "4 个模型 100% 并列", "DS-fast、Kimi、MiMo、Qwen"), "—", "—",
         f'{R7}/site/index.html', f'{R7}/REPORT.html'),
        ("HUD 读数", "R8 · 20 例 / 400 次", "10 模型 × 2 轮 · 8 字段平均分",
         f'{mlabel(hud["ranking"][0], True)} <span class="score">{pct(hud["models"][hud["ranking"][0]]["mean_partial"])}</span>',
         f'{lg("deepseek-v4.1-flash")}{lg("deepseek-v4.1-flash-fast")}<b class="nowrap">DS-base / DS-fast</b> <span class="score">{pct(hud["models"]["deepseek-v4.1-flash"]["mean_partial"])}</span><span class="why">并列第 2</span>',
         "—", f'{R8}/site/index.html', f'{R8}/REPORT.html'),
        ("英雄识别", "R8 · 7 例 / 49 称号 / 140 次", "10 模型 × 2 轮 · 称号+别名部分分",
         f'{mlabel(hero["ranking"][0], True)} <span class="score">{pct(hero["models"][hero["ranking"][0]]["mean_partial"])}</span>',
         f'{lg("deepseek-v4.1-flash")}{lg("deepseek-v4.1-flash-fast")}<b class="nowrap">DS-base / DS-fast</b> <span class="score">{pct(hero["models"]["deepseek-v4.1-flash"]["mean_partial"])}</span><span class="why">并列第 2</span>',
         "—", f'{R8}/site/index.html', f'{R8}/REPORT.html'),
        ("决策建议", "R8 · 10 情境 / 150 票", "5 候选 × 3 裁判 · 4 维 rubric 均分",
         f'{mlabel(dec["ranking"][0], True)} <span class="score">{dec["models"][dec["ranking"][0]]["overall_mean"]:.2f}</span>',
         f'{mlabel(dec["ranking"][1])} <span class="score">{dec["models"][dec["ranking"][1]]["overall_mean"]:.2f}</span>',
         f'{mlabel(dec["ranking"][2])} <span class="score">{dec["models"][dec["ranking"][2]]["overall_mean"]:.2f}</span>',
         f'{R8}/site/index.html', f'{R8}/REPORT.html'),
        ("LoL SR 状态", "R9 附 · 20 帧 / 400 次", "10 模型 × 2 轮 · 状态准确率",
         tiecell(sr_top, "4 个模型 90.0% 并列", "GLM-5.3、Hy4.1、MiMo V2.6、Qwen3.8"), "—", "—",
         f'{R9}/site/index.html#sr', f'{R9}/REPORT.html'),
    ]
    tr = []
    for dom, meta, sub, r1, r2, r3, link1, link2 in table_rows:
        tr.append(
            f'<tr><td class="dom">{dom}<small>{sub}</small></td><td class="meta">{meta}</td>'
            f'<td class="rank1">{r1}</td><td class="rank2">{r2}</td><td class="rank3">{r3}</td>'
            f'<td class="links"><a href="{link1}">看板 ↗</a><a href="{link2}">报告 ↗</a></td></tr>'
        )

    # ---- cards
    cards = []

    def card(num, rid, title, sub, tags, metric, podium, notes, links):
        tg = "".join(f'<span class="tag {c}">{t}</span>' for c, t in tags)
        nt = "".join(f'<p class="pnote {"warn" if w else ""}">{n}</p>' for n, w in notes)
        lk = "".join(f'<a class="{cls}" href="{href}">{label}</a>' for label, href, cls in links)
        cards.append(f'''<article class="domain" id="{rid}"><div class="dhead"><span class="dnum">{num}</span><h3 class="dtitle">{title}<small>{sub}</small></h3><div class="dtags">{tg}</div></div><div class="dmetric">{metric}</div><div class="podium">{podium}</div>{nt}<div class="dlinks">{lk}</div></article>''')

    # state card
    card("01", "state", "状态识别", "R7 修正版", [("r7", "现行基线 · R7"), ("", "148 帧 / 2,960 次")],
         "指标：2 轮合并总准确率（10 模型 × 2 轮）。R6 149 帧首版已归档，不作现行。",
         top3_rows("state", st),
          [("<b>刷野/打野：</b>2026-12-26 标签更正后 5 帧、pooled <b>68.0%</b>（68/100），Qwen 100% 最高；样本仅 5 帧，只作小样本观察。更正：<code>lolm_e315</code> / <code>lolm_e434</code> 是复活出门，由 jungle 改回 laning（非刷野）；LoL PC 为 ARAM，无 SR 野区。", False),
          ("R7 相对 R6 只删除 1 张重复帧并重算，没有重新调用模型；这是「现行状态基线」，不是新模型排名。", True)],
         [("状态 148 逐例 ↗", f"{CS}#state", ""), ("R7 看板 ↗", f"{R7}/site/index.html", ""), ("R7 报告 ↗", f"{R7}/REPORT.html", "ghost")])

    # augment card
    kimi_a = aug["models"]["kimi-k3.2-flash"]
    card("02", "augment", "强化选择", "R7 · 三选一", [("r7", "现行 · R7"), ("", "118 例 / 2,360 次")],
         "指标：部分分（三个位置逐项命中，全对 = 3/3）。同时看非法 JSON 与全对率。",
         top3_rows("augment", au),
         [("<b>读分也要读格式：</b>Kimi 部分分 90.0%（第 5），但有 <b>20/236 非法 JSON</b>；DS-fast 有 1 次非法 JSON，DS-base / Qwen 0 次。", False),
          (f"全对（3/3）：DS-fast {aug['models']['deepseek-v4.1-flash-fast']['all3']}/236、DS-base {aug['models']['deepseek-v4.1-flash']['all3']}/236、Qwen {aug['models']['qwen3.8-flash']['all3']}/236。三选一图已补入公开仓库。", False)],
         [("强化 118 逐例 ↗", f"{CS}#augment", ""), ("R7 看板 ↗", f"{R7}/site/index.html", ""), ("R7 报告 ↗", f"{R7}/REPORT.html", "ghost")])

    # equipment card
    card("03", "equipment", "装备识别", "R7 · pilot", [("r7", "pilot · 5 例"), ("pilot", "样本很小")],
         "指标：平均部分分（rec3 推荐三件 + hover 悬停装备/价格）。只有 LoL 商店，无 WZ / LOLM。",
         "".join([f'<div class="prow first"><span class="medal">1</span>{lg(k, "card")}<span class="pname">{html.escape(name(k))}<small>并列第 1 · {eq["models"][k]["exact_all"]}/{eq["models"][k]["n"]} 次全对</small></span><span class="pscore">100%</span></div>' for k in eq_top]),
         [("<b>只是 pilot：</b>5 例（rec3 2 + hover 3）× 10 模型 × 2 轮；4 个模型全对。hover 全模型合计 60/60，不能外推到完整装备能力。", True),
          ("完整 10 模型分见 R7 报告；DS-base 93.3% 排第 5，其余模型更低。", False)],
         [("装备 5 逐例 ↗", f"{CS}#equipp", ""), ("R7 报告 ↗", f"{R7}/REPORT.html", "ghost")])

    # HUD card
    card("04", "hud", "HUD 读数", "R8 · 8 字段", [("r8", "现行 · R8"), ("", "20 例 / 400 次")],
         "指标：8 个字段的平均部分分；另看「8 字段全对」与 schema 合规。",
         top3_rows("hud", hu),
         [("<b>最弱字段：</b><code>kda.d</code> <b>79.8%</b>；固定 schema 后 9/10 模型 40/40 合规。Kimi 91.9%（第 6），GPT-5.6 92.8%（第 5）。", False),
          ("GPT-6 8 字段全对 38/40（316/320）；DS-base、DS-fast 均 34/40（310/320）且并列第 2。小样本 20 例，不当作通用 HUD 结论。", True)],
         [("HUD 20 逐例 ↗", f"{CS}#hud", ""), ("R8 看板 ↗", f"{R8}/site/index.html", ""), ("R8 报告 ↗", f"{R8}/REPORT.html", "ghost")])

    # hero card
    card("05", "hero", "英雄识别", "R8 · 7 例 / 49 称号", [("r8", "现行 · R8"), ("pilot", "素材上限")],
         "指标：称号 + 英雄别名的平均部分分；同时看整组顺序全对率。",
         top3_rows("hero", he),
         [("<b>Kimi 全对：</b>13/14 次顺序全对、98/98 命中；DS-base / DS-fast 12/14、96/98 并列第 2。", False),
          ("MiniMax 仅 28.6%；素材以 LoL 选人 / 加载页为主，缺王者英雄——这是素材上限，不是完整英雄理解榜。", True)],
         [("英雄 7 逐例 ↗", f"{CS}#hero", ""), ("R8 看板 ↗", f"{R8}/site/index.html", ""), ("R8 报告 ↗", f"{R8}/REPORT.html", "ghost")])

    # decision card
    card("06", "decision", "决策建议", "R8 + R9 校准", [("r8", "R8 榜单"), ("r9", "R9 只校准裁判")],
         "指标：4 维 rubric 综合均分（5 候选 × 3 裁判 × 10 情境 = 50 回答 / 150 票）。不是唯一答案准确率。",
         top3_rows("decision", de),
         [("<b>只有 5 个候选：</b>Kimi、DS-base、DS-fast、GPT-6、MiniMax；不可外推到全部 10 模型。", False),
          (f"<b>R9 没有重排模型：</b>作者参考 20 条 / 100 标签是 AI 单标注、in-sample、4 情境，不是独立人工金标。校准后多数 acc 90→92%、unsafe 60→65%、一致率 70→40%；裁判准确率 {cal_line}，多数 unsafe 仅 {pct(cal_unsafe,0)}。", True)],
         [("决策 10 逐例 ↗", f"{CS}#decision", ""), ("R8 看板 ↗", f"{R8}/site/index.html", ""), ("R9 校准看板 ↗", f"{R9}/site/index.html", "ghost")])

    # SR card
    card("07", "sr", "LoL SR 状态", "R9 状态补充集", [("r9", "R9 附"), ("", "20 帧 / 400 次")],
         "指标：状态准确率（10 模型 × 2 轮）。样本是 SR 中后期团战/推进，不是完整 SR 覆盖。",
         "".join([f'<div class="prow first"><span class="medal">1</span>{lg(k, "card")}<span class="pname">{html.escape(name(k))}<small>并列第 1 · {sr["models"][k]["correct"]}/{sr["models"][k]["n"]} 次对</small></span><span class="pscore">90.0%</span></div>' for k in sr_top]),
         [("<b>并列第一，不是唯一冠军：</b>GLM-5.3、Hy4.1、MiMo V2.6、Qwen3.8 都是 90.0%（36/40）；第 5 是 MiniMax 87.5%。", False),
          ("分状态：团战 88.2%、对线/发育 50.0%、野区团战 62.5%、<b>纯刷野 0</b>；不并入 R6 148 帧，不是 SR 总榜；单标注者、仅 20 帧。", True)],
         [("SR 20 逐例 ↗", f"{CS}#sr", ""), ("R9 看板 ↗", f"{R9}/site/index.html#sr", ""), ("R9 报告 ↗", f"{R9}/REPORT.html", "ghost")])

    table = "".join(tr)
    leaders = [
        (["kimi-k3.2-flash"], "Kimi K3.2 Flash", "状态 #1 · 英雄 #1", "装备并列 100%；强化部分分 90.0% 但有 20 次非法 JSON。"),
        (["gpt-6-luna"], "GPT-6 Luna", "HUD #1 · 决策 #1", "状态 #2；英雄第 7；强化第 6。"),
        (["deepseek-v4.1-flash-fast"], "DeepSeek V4.1 Flash Fast", "强化 #1 · 装备并列 100%", "HUD、英雄并列 #2；决策 #2；状态 #4。"),
        (["glm-5.3-flash", "hy4-flash", "mimo-v2.6-flash", "qwen3.8-flash"], "GLM / Hy4 / MiMo / Qwen", "LoL SR 四模型并列 90.0%", "只是 20 帧 SR 状态补充集，不是 SR 总榜，也没有纯野区样本。"),
    ]
    leader_html = "".join(
        f'<div class="lead"><div class="lead-top">{"".join(lg(k, "lead") for k in keys)}<b>{a}</b></div><span>{b} · {c}</span></div>'
        for keys, a, b, c in leaders
    )

    body = f'''
<main class="shell">
<section class="hero">
  <div class="eyebrow">BENCHMARK LEADERBOARD · 当前有效口径</div>
  <h1>分能力域<em>榜单</em></h1>
  <p class="hero-lede">没有跨任务总榜。状态、强化选择、装备、HUD、英雄、决策、LoL SR 七个能力域<b>各自排名</b>——不合成一个“最强模型”总分，R9 也不重排模型。</p>
  <div class="hero-chips"><span>7 个能力域</span><span>R7–R9 现行口径</span><span>更新 2026-12-26</span><span>数据来自各轮 REPORT / raw</span></div>
  <div class="hero-actions"><a class="primary" href="#board">看分域榜单 ↓</a><a href="#howto">为什么没有总榜 ↓</a><a href="{OV}">全部轮次总览 ↗</a><a href="{CS}">Case Study 328 例 ↗</a></div>
</section>

<section class="paper">
  <div id="board" class="section-head"><div><div class="kicker">01 — At a glance</div><h2>一眼看榜</h2></div><div class="side">每个榜只回答自己的问题<br>不合成总分 · 旧轮不参与</div></div>
  <p class="section-sub">下表只列<b>当前有效口径</b>：状态 / 强化 / 装备看 R7，HUD / 英雄看 R8，决策看 R8 榜单 + R9 裁判校准，LoL SR 看 R9 附。R4–R6 只作历史归档。</p>
  <div class="table-wrap"><table class="board">
    <thead><tr><th>能力域</th><th>当前口径 · 样本</th><th>#1</th><th>#2</th><th>#3</th><th>入口</th></tr></thead>
    <tbody>{table}</tbody>
  </table></div>
  <div class="law"><span><b>不合成</b> 跨任务总分</span><span><b>不重排</b> R9 只校准裁判</span><span><b>不混用</b> R6 149 帧 / SR 20 帧单列</span><span><b>不外推</b> pilot 与 AI 单标注</span></div>

  <div class="section-head" style="margin-top:24px"><div><div class="kicker">02 — Who leads where</div><h2>分项领先，不是总分</h2></div><div class="side">只看各域的成绩<br>不能相加成一个名次</div></div>
  <div class="leaders">{leader_html}</div>

  <div class="section-head" style="margin-top:28px"><div><div class="kicker">03 — Domain boards</div><h2>七个能力域 · Top 3</h2></div><div class="side">并列会标出「并列」<br>每张卡片可点看板 / 报告 / 逐例</div></div>
  <div class="domain-grid">{''.join(cards)}</div>

  <div class="howto" id="howto">
    <div class="kicker">04 — How to read</div>
    <h2>为什么没有“总榜排名”？</h2>
    <ol>
      <li><b>任务不同，不能相加。</b>状态识别（准确率）、强化选择（部分分）、装备（部分分）、HUD（8 字段分）、英雄（称号别名集合）、决策（rubric 均分）、SR（状态准确率）不是同一种分数；把它们平均成一个“总分”会制造一个并不存在的“最强模型”。</li>
      <li><b>样本量与题型不同。</b>HUD 20 例、英雄 7 例 / 49 称号、装备 5 例、SR 20 帧都是小样本或 pilot；决策只有 5 个候选。大榜与小 pilot 混排会误导。</li>
      <li><b>R9 只校准裁判，不重排模型。</b>作者参考是 AI 单标注、in-sample、4 情境，不是独立人工金标；校准后裁判准确率提高，但 unsafe 仍只有 65%，共识没有变好（一致率 70→40%）。</li>
      <li><b>旧轮只作历史。</b>R6 149 帧（Kimi 91.3%）已被 R7 148 帧（91.9%）替换；两轮均含 2026-12-26 标签更正后重算。R7 决策 4 情境、HUD 3 seed 已被 R8 10 情境、HUD 20 例替换。不要引用旧轮拼“当前总榜”。</li>
      <li><b>看每个域自己的看板与 REPORT。</b>本页只是入口与 Top 3 汇总，不新增实验数字；完整 10 模型榜、逐例、原始输出、提示词和边界都在对应轮次。特别是：SR 20 帧不与 R6 148 帧合并；<code>纯刷野 = 0</code>。</li>
    </ol>
  </div>

  <div class="bottom-cta">
    <a class="primary" href="{OV}">全部轮次总览 →</a>
    <a href="{CS}">Case Study 328 例</a>
    <a href="{INDEX}">全部评测档案</a>
    <a href="{R6}/site/index.html">R6 历史归档榜 ↗</a>
    <a href="{R7}/site/index.html">R7 状态总榜 ↗</a>
    <a href="{R8}/site/index.html">R8 看板 ↗</a>
    <a href="{R9}/site/index.html">R9 看板 ↗</a>
  </div>

  <div class="page-foot"><span>金宝 · Game Understanding Benchmark · 分能力域榜单</span><span class="grow"></span><span>本页由 <code>docs/leaderboard/build_leaderboard.py</code> 从 R7 / R8 / R9 summary 生成 · 不新增实验数字 · 截至 2026-12-26</span></div>
</section>
</main>
'''


    page = f'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>分能力域榜单 · 金宝游戏理解评测</title>
<meta name="description" content="金宝游戏理解评测分能力域榜单：状态识别、强化选择、装备、HUD、英雄、决策、LoL SR 各自 Top 3；没有跨任务总榜，不合成总分。">
<style>{CSS}</style>
</head>
<body>
<header class="topbar"><div class="topbar-in">
  <a class="brand" href="{OV}"><i class="diamond"></i>金宝 · 游戏理解评测</a>
  <nav class="topnav">
    <a href="{OV}">全部轮次总览</a>
    <a class="active" href="index.html">分能力域榜单</a>
    <a href="{CS}">Case Study 328 例</a>
    <a href="{INDEX}">全部评测档案</a>
  </nav>
</div></header>
{body}
</body>
</html>
'''
    out = os.path.join(OUT, "index.html")
    open(out, "w", encoding="utf-8").write(page)
    print("wrote", out, len(page), "chars")


if __name__ == "__main__":
    build()
