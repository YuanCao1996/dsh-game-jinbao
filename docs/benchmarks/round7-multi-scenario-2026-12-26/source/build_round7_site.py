#!/usr/bin/env python3
# Build the Round-7 multi-scenario dashboard (static).
import html
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ST = json.load(open(os.path.join(ROOT, "round7-state-summary.json"), encoding="utf-8"))
AU = json.load(open(os.path.join(ROOT, "round7-augment-summary.json"), encoding="utf-8"))
EQ = json.load(open(os.path.join(ROOT, "round7-equipment-summary.json"), encoding="utf-8"))
HU = json.load(open(os.path.join(ROOT, "round7-hud-summary.json"), encoding="utf-8"))
HE = json.load(open(os.path.join(ROOT, "round7-hero-summary.json"), encoding="utf-8"))
DE = json.load(open(os.path.join(ROOT, "round7-decision-summary.json"), encoding="utf-8"))
BASE_CSS = open(os.path.join(ROOT, "source", "site.css"), encoding="utf-8").read()
AUG_CASES = json.load(open(os.path.join(ROOT, "raw", "round7-augment-cases.json"), encoding="utf-8"))
AUG_PROMPT = AUG_CASES[0]["prompt"]

META = {
    "kimi-k3.2-flash": ("Kimi K3.2 Flash", "Kimi K3.2", "kimi", "#111827"),
    "qwen3.8-flash": ("Qwen3.8 Flash", "Qwen3.8", "qwen", "#6757e8"),
    "mimo-v2.6-flash": ("MiMo V2.6 Flash", "MiMo 2.6", "xiaomi", "#ff6900"),
    "glm-5.3-flash": ("GLM-5.3 Flash", "GLM-5.3", "glm", "#2f5cff"),
    "gpt-6-luna": ("GPT-6 Luna", "GPT-6 Luna", "openai", "#10a37f"),
    "deepseek-v4.1-flash-fast": ("DeepSeek V4.1 Flash Fast", "DS Fast", "deepseek", "#4d6bfe"),
    "deepseek-v4.1-flash": ("DeepSeek V4.1 Flash", "DS Base", "deepseek", "#4d6bfe"),
    "minimax-m3.1-flash": ("MiniMax M3.1 Flash", "MiniMax 3.1", "minimax", "#e84a5f"),
    "gpt-5.6-luna": ("GPT-5.6 Luna", "GPT-5.6 Luna", "openai", "#64748b"),
    "hy4-flash": ("Hy4.1 Flash", "Hy4", "hy4", "#0052d9"),
}
GAMES = ["lol", "lolm", "wzry", "jcc", "jcca"]
GZH = {"lol": "LoL PC", "lolm": "LOLM", "wzry": "王者", "jcc": "金铲铲 PC", "jcca": "金铲铲 App"}


def esc(v):
    return html.escape(str(v), quote=True)


def pct(v):
    return "%.1f%%" % (100 * v)


def logo(k):
    meta = META.get(k)
    if not meta:
        return ""
    return '<span class="model-logo" style="background:%s"><img src="../logos/%s.svg?v=2" alt=""></span>' % (meta[3], meta[2])


def chips():
    return '<div class="model-chip-row">' + "".join(
        '<span class="model-chip">%s<span>%s</span></span>' % (logo(k), esc(META[k][0])) for k in ST["ranking_acc"]) + "</div>"


def state_table():
    rows = []
    for i, k in enumerate(ST["ranking_acc"], 1):
        m = ST["models"][k]; g = m["per_game"]
        rows.append("<tr><td><b>#%d</b></td><td>%s <b>%s</b></td><td><b>%s</b></td><td>%s</td>%s</tr>" % (
            i, logo(k), esc(META[k][0]), pct(m["acc"]), pct(m["macro_endpoint_acc"]),
            "".join("<td>%s</td>" % pct(g[x]["acc"]) for x in GAMES)))
    return '<table class="scenario-table"><thead><tr><th>#</th><th>模型</th><th>总准确率</th><th>宏平均</th>' + "".join("<th>%s</th>" % GZH[g] for g in GAMES) + "</tr></thead><tbody>" + "".join(rows) + "</tbody></table>"


def augment_table():
    rows = []
    for i, k in enumerate(AU["ranking"], 1):
        m = AU["models"][k]
        bad = m["invalid_json"]
        rows.append("<tr><td><b>#%d</b></td><td>%s <b>%s</b></td><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td><td>%dms</td><td>$%.4f</td></tr>" % (
            i, logo(k), esc(META[k][0]), pct(m["partial"]), "%d/%d" % (m["exact_order"], m["n"]),
            ('<span class="bad">%d/%d</span>' % (m["valid_json"], m["n"])) if bad else ("%d/%d" % (m["valid_json"], m["n"])),
            "%d/%d" % (m["invalid_json"], m["n"]) if bad else "0", m["p50_ms"], m["cost_per_1k"]))
    return '<table class="scenario-table"><thead><tr><th>#</th><th>模型</th><th>部分分</th><th>3/3 全对</th><th>合法 JSON</th><th>非法 JSON</th><th>p50</th><th>$/千张</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>"


def equip_table():
    rows = []
    for i, k in enumerate(EQ["ranking"], 1):
        m = EQ["models"][k]; meta = META[k]
        rows.append("<tr><td><b>#%d</b></td><td>%s <b>%s</b></td><td><b>%s</b></td><td>%d/%d</td><td>%d/%d</td><td>%d/%d</td><td>%d/%d</td><td>%dms</td></tr>" % (
            i, logo(k), esc(meta[0]), pct(m["mean_partial"]), m["exact_all"], m["n"], m["rec3_exact"], m["rec3_n"],
            m["hover_exact"], m["hover_n"], m["valid_json"], m["n"], m["p50_ms"]))
    return '<table class="scenario-table"><thead><tr><th>#</th><th>模型</th><th>平均部分分</th><th>全对</th><th>rec3 全对</th><th>hover 全对</th><th>合法 JSON</th><th>p50</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>"


def hud_table():
    rows = []
    for i, k in enumerate(HU["ranking"], 1):
        m = HU["models"][k]
        rows.append("<tr><td><b>#%d</b></td><td>%s <b>%s</b></td><td><b>%s</b></td><td>%d/%d</td><td>%d/%d</td><td>%d/%d</td></tr>" % (
            i, logo(k), esc(META[k][0]), pct(m["mean_partial"]), m["exact_all"], m["n"], m["fields_ok"], m["fields_n"], m["valid_json"], m["n"]))
    return '<table class="scenario-table"><thead><tr><th>#</th><th>模型</th><th>平均字段分</th><th>全字段全对</th><th>字段命中</th><th>合法 JSON</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>"


def hud_fields():
    rows = "".join("<tr><td><code>%s</code></td><td>%d/%d</td><td>%.1f%%</td><td><span class=\"fieldbar\"><i style=\"width:%.1f%%\"></i></span></td></tr>" % (
        esc(k), v["ok"], v["n"], 100 * v["acc"], 100 * v["acc"]) for k, v in HU["field_breakdown"].items())
    return '<table class="scenario-table"><thead><tr><th>字段</th><th>命中/调用</th><th>准确率</th><th></th></tr></thead><tbody>' + rows + "</tbody></table>"


def hero_table():
    rows = []
    for i, k in enumerate(HE["ranking"], 1):
        m = HE["models"][k]; bad = m["invalid_json"]
        rows.append("<tr><td><b>#%d</b></td><td>%s <b>%s</b></td><td><b>%s</b></td><td>%d/%d</td><td>%s</td><td>%dms</td></tr>" % (
            i, logo(k), esc(META[k][0]), pct(m["mean_partial"]), m["exact_order"], m["n"],
            ('<span class="bad">%d/%d</span>' % (m["valid_json"], m["n"])) if bad else ("%d/%d" % (m["valid_json"], m["n"])), m["p50_ms"]))
    return '<table class="scenario-table"><thead><tr><th>#</th><th>模型</th><th>平均部分分</th><th>全对（顺序）</th><th>合法 JSON</th><th>p50</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>"


def decision_table():
    import json as _json
    judged = _json.load(open(os.path.join(ROOT, "raw", "round7_decision_judged_rows.json"), encoding="utf-8"))
    rows = []
    for i, k in enumerate(DE["ranking"], 1):
        m = DE["models"][k]; unsafe = sum(1 for r in judged if r["candidate"] == k and r["unsafe_claim"])
        rows.append("<tr><td><b>#%d</b></td><td>%s <b>%s</b></td><td><b>%.2f</b></td><td>%.2f</td><td>%.2f</td><td>%.2f</td><td>%.2f</td><td>%d/%d</td><td>%d/%d</td></tr>" % (
            i, logo(k), esc(META[k][0]), m["overall_mean"], m["executable_mean"], m["targeted_mean"], m["evidence_mean"], m["human_mean"],
            m["assert_all_pass"], m["n_scores"], unsafe, m["n_scores"]))
    return '<table class="scenario-table"><thead><tr><th>#</th><th>候选模型</th><th>rubric 均分</th><th>可执行</th><th>针对性</th><th>证据一致</th><th>像人</th><th>断言全过</th><th>unsafe</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>"


def gallery(ids, captions):
    return '<div class="pilot-gallery">' + "".join(
        '<figure class="pilot-shot"><img src="../images/%s" alt="%s"><figcaption>%s</figcaption></figure>' % (esc(i), esc(i), esc(t))
        for i, t in zip(ids, captions)) + "</div>"


def scenarios_table():
    rows = [
        ("状态识别（含 jungle）", "live", "已跑 · 148 帧修正基线", "Kimi 91.9%；jungle 68.0%；LoL PC ARAM，N/A"),
        ("强化符文识别", "live", "已跑 · 10 模型 × 2 轮", "2,360 次；DS-fast 98.9%；Kimi 20 非法 JSON"),
        ("装备识别", "pilot", "pilot · 5 例 × 10 × 2", "hover 60/60；rec3 差异；4 模型 100%"),
        ("HUD / 场景读数", "pilot", "seed pilot · 3 例 × 10 × 2", "Kimi 100%；需固定 schema + 扩样"),
        ("英雄识别", "pilot", "pilot · 5 例 / 39 称号 × 10 × 2", "Kimi 100%；MiniMax 33.0%（合法 5/10）；cs02 上排 78% 最难"),
        ("决策建议", "pilot", "pilot · 4 情境 × 4 模型 × 2 LLM 裁判", "Kimi 4.08 但断言 4/8；GPT-6 4.00 断言 7/8；未人工校准"),
        ("游戏模式", "next", "待补样", "需 5 模式 × 10 帧；当前全 ARAM/标准"),
        ("赛季 / 版本", "meta", "需元数据", "不做纯单帧；上下文问答"),
        ("聊天转写", "next", "待建", "CER；与 PII 处理联动"),
        ("多帧 / 时序", "next", "待建", "与决策建议共享输入"),
    ]
    return '<table class="scenario-table"><thead><tr><th>场景</th><th>状态</th><th>说明</th></tr></thead><tbody>' + "".join(
        '<tr><td class="sc-name">%s</td><td><span class="sc-status %s">%s</span></td><td>%s</td></tr>' % (esc(n), st, esc(prog), esc(desc)) for n, st, prog, desc in rows) + "</tbody></table>"


R7CSS = """
.hero-grid{grid-template-columns:repeat(3,1fr)}
@media(max-width:900px){.hero-grid{grid-template-columns:1fr 1fr}}
.notice{background:#fbf4e2;border:1px solid #e3d1a5;border-left:5px solid #ad874a;border-radius:12px;padding:14px 18px;margin-top:18px;font-size:12px;line-height:1.75;color:#4a4436}
.notice b{color:#111827}.notice a{font-weight:700}
.geo-note{font-size:11px;color:var(--muted);line-height:1.7;margin-top:8px}
.pilot-gallery{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin-top:12px}
.pilot-gallery.three{grid-template-columns:repeat(3,1fr)}
.pilot-shot{margin:0;background:#fffdf8;border:1px solid var(--line);border-radius:10px;overflow:hidden}
.pilot-shot img{display:block;width:100%;height:auto}
.pilot-shot figcaption{font-size:10px;color:var(--muted);padding:6px 8px;line-height:1.45}
.bad{color:#b4483e;font-weight:800}
.fieldbar{display:inline-block;width:140px;height:6px;border-radius:99px;background:#eee7d8;overflow:hidden;vertical-align:middle}
.fieldbar i{display:block;height:100%;background:linear-gradient(90deg,#0f7b6e,#32c0ae)}
.dim-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:12px}
.dim{background:#fffdf8;border:1px solid var(--line);border-radius:12px;padding:13px 15px}
.dim b{display:block;font-size:13px;color:#111827;margin-bottom:4px}.dim span{font-size:11px;color:var(--muted);line-height:1.65}
.two-col{display:grid;grid-template-columns:1fr 1fr;gap:14px;align-items:start}
@media(max-width:900px){.two-col{grid-template-columns:1fr}.pilot-gallery,.dim-grid{grid-template-columns:repeat(2,1fr)}}
"""


def page():
    hero = f"""
<section class="hero" id="top"><div class="wrap">
  <div class="eyebrow">Jinbao Game Intelligence · Round 07 · 2026.12.26</div>
  <h1>多场景评测，<br><em>把理解拆开看。</em></h1>
  <p class="lede">状态识别之后，下一步是<b>强化符文、装备、HUD、英雄与决策建议</b>：强化符文扩到 <b>10 模型 × 2 轮</b>；装备、HUD、英雄各有一个可客观判定的 pilot；决策建议先写 rubric，再跑 4 个情境的 pilot。同时修正 R6 首版的 1 张重复帧，状态基线收敛为 <b>148 帧 / 2,960 次</b>。</p>
  <div class="hero-meta">
    <span class="chip gold">ROUND 07 · 多场景扩展</span>
    <span class="chip">强化符文 2,360 次</span>
    <span class="chip">装备 pilot 100 次</span>
    <span class="chip">HUD seed 60 次</span>
    <span class="chip">英雄 pilot 100 次</span>
    <span class="chip">决策 pilot 4 情境</span>
    <span class="chip">2026-12-26</span>
  </div>
  <div class="hero-grid">
    <div class="hstat"><div class="k">Augment · top partial</div><div class="v">98.9%<small>DS-fast</small></div><div class="d">2,360 次 · 10 模型 × 2 轮<br>DS-base 98.5% · Qwen 96.8%</div></div>
    <div class="hstat"><div class="k">State · corrected baseline</div><div class="v">91.9%<small>Kimi</small></div><div class="d">148 帧 / 2,960 次 · 宏平均 91.1%<br>GPT-6 90.2% · DS-base 89.5%</div></div>
    <div class="hstat"><div class="k">Equipment pilot</div><div class="v">100%<small>4 models</small></div><div class="d">5 例 × 10 × 2 = 100 次 · hover 60/60<br>rec3 才有效区分</div></div>
    <div class="hstat"><div class="k">HUD seed pilot</div><div class="v">100%<small>Kimi</small></div><div class="d">3 例 × 10 × 2 = 60 次 · 8 字段<br>需固定 schema + 扩样</div></div>
    <div class="hstat"><div class="k">Hero pilot</div><div class="v">100%<small>Kimi</small></div><div class="d">5 例 / 39 称号 × 10 × 2 = 100 次<br>MiniMax 33.0%（合法 5/10）</div></div>
    <div class="hstat"><div class="k">Decision pilot</div><div class="v">4.08<small>Kimi</small></div><div class="d">4 情境 × 4 模型 × 2 LLM 裁判<br>断言 4/8；GPT-6 4.00 / 断言 7/8</div></div>
  </div>
  <div class="hero-cta">
    <a class="btn btn-gold" href="#augment">看强化符文 →</a>
    <a class="btn btn-ghost" href="#equipment">装备 pilot</a>
    <a class="btn btn-ghost" href="#hud">HUD seed</a>
    <a class="btn btn-ghost" href="#hero">英雄 pilot</a>
    <a class="btn btn-ghost" href="#decision">决策 rubric</a>
    <a class="btn btn-ghost" href="../REPORT.md">完整报告 ↗</a>
  </div>
  {chips()}
</div></section>"""

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>多场景评测，把理解拆开看 · Round 07</title>
<meta name="description" content="金宝 Round 7 多场景评测：强化符文 10 模型 × 2 轮（DS-fast 98.9%）、装备/HUD/英雄 pilot、决策建议 rubric + 4 情境 pilot；状态基线修正为 148 帧 / 2,960 次。">
<style>{BASE_CSS}{R7CSS}</style>
</head>
<body>
<header class="topbar"><div class="wrap"><a class="brand" href="#top"><i></i>金宝 · 多场景评测<small>ROUND 07 / 2026.12.26</small></a><nav class="nav"><a href="#state">状态基线</a><a href="#augment">强化符文</a><a href="#equipment">装备</a><a href="#hud">HUD</a><a href="#hero">英雄</a><a href="#scenarios">场景矩阵</a><a href="#decision">决策 pilot</a><a href="#prompts">提示词</a><a class="nav-cta" href="../REPORT.md">报告 ↗</a></nav></div></header>
{hero}
<section class="section tight"><div class="wrap"><div class="notice"><b>更正 · 148 帧基线：</b>R6 首版包含 1 张重复帧 <code>lol_cs05</code>（与 <code>lol_cs02</code> 同源同哈希）；R7 已移除并重算，状态识别为 <b>148 帧 / 2,960 次</b>。<b>2026-12-26 21:35 追加标签更正：</b><code>lolm_e315</code> / <code>lolm_e434</code> 是复活出门，并非在野区攻击野怪；两帧由 <code>jungle</code> 改回 <code>laning</code>，预测不变、正确率与汇总重算。修正后 jungle 5 帧（王者 3、LOLM 2），laning 15 帧。R6 首版 149 帧图表保留为历史归档（<a href="https://github.com/YuanCao1996/dsh-game-jinbao/blob/main/docs/benchmarks/round6-state-v2-2026-12-26/REPORT.md">R6 归档</a>）；本页与 R7 报告为修正后主口径。</div></div></section>

<section class="section" id="state"><div class="wrap">
  <div class="section-head"><div><div class="kicker">01 — State baseline · corrected</div><h2>状态识别：148 帧 / 2,960 次 <small>10 模型 × 2 轮</small></h2>
  <p class="section-sub">修正后的状态总榜。去掉重复选人帧、并把 2 帧复活出门从 jungle 改回 laning 后，Kimi 91.9% 第一、GPT-6 90.2% 第 2、DS-base 89.5% 第 3；LoL PC 32 帧为 ARAM 样本，jungle 标 N/A。完整热图与 149 首版 Case Study 在 R6 归档。</p></div>
  <div class="side">148 帧 / 5 端 / 14 状态<br>2,960 次计分调用</div></div>
  <div class="panel"><div style="overflow:auto">{state_table()}</div>
  <div class="pad" style="padding:12px 16px 14px"><div class="geo-note">LoL 当前为 ARAM 样本（无经典野区）；jungle 5 帧：王者 3 / LOLM 2；pooled 68.0%（68/100；Qwen 100% 最高、MiniMax 90%）。2026-12-26 更正：<code>lolm_e315</code>、<code>lolm_e434</code> 为复活出门，已由 jungle 改回 laning。状态修正是对既有预测重评分（含去重与标签更正），未重新调用模型。</div></div></div>
  <div class="audit-grid" style="margin-top:14px">
    <div class="audit-card"><div class="tagline">WHAT CHANGED</div><h4>149 → 148 帧；2 帧 jungle → laning</h4><p>删除 <code>lol_cs05</code>（与 <code>lol_cs02</code> 同源）；<code>lolm_e315</code> / <code>lolm_e434</code> 是复活出门，不是刷野，已改回 <code>laning</code>。不重跑模型，按 148 帧重算正确率：Kimi 91.9%、GPT-6 90.2%、DS-base 89.5%。</p></div>
    <div class="audit-card"><div class="tagline">STILL HARD</div><h4>carousel 50% · jungle 小样本 68.0%</h4><p>修正后 jungle 5 帧 / 100 次，pooled 68.0%：Qwen 100%（10/10）、MiniMax 90%；样本太小，只作观察。carousel 最高 Kimi 50%；dead 从 R4 最高 57.1% 提升到 GPT-6 100%。</p></div>
    <div class="audit-card"><div class="tagline">NEXT STATE GAPS</div><h4>recall / objective / shop / loading</h4><p>MOBA 缺 recall、objective、WZ/LOLM shop；LoL 缺 lobby/ready/ended；JCC PC 缺 loading。LoL SR 野区需另采对局。</p></div>
  </div>
</div></section>

<section class="section" id="augment"><div class="wrap">
  <div class="section-head"><div><div class="kicker">02 — Augment recognition · full</div><h2>强化符文：扩到 10 模型 × 2 轮 <small>118 例 · 2,360 次</small></h2>
  <p class="section-sub">从 R6 的 5 模型 × 1 轮 pilot 扩到全模型 × 2 轮。部分分 = 三个位置命中/3；exact = 三位置完全一致（顺序敏感）；合法 JSON 单独统计。真值来自对局日志，不来自模型。</p></div>
  <div class="side">35 / 2,360 非法 JSON<br>Kimi 20 · MiniMax 6 · GLM 4 · GPT-6 4 · DS-fast 1</div></div>
  <div class="panel"><div style="overflow:auto">{augment_table()}</div>
  <div class="pad" style="padding:12px 16px 14px"><div class="geo-note"><b>读法：</b>DS-fast / DS-base 断层领先（98.9 / 98.5）；Qwen 96.8；Kimi 只排第 5 且 20/236 非法 JSON（英文解释、截断、空字符串）。Kimi exact 86.9% 高于 MiMo 81.8%，但部分分 90.0% 低于 MiMo 92.8%——全对率与部分分要一起看。</div></div></div>
</div></section>

<section class="section" id="equipment"><div class="wrap">
  <div class="section-head"><div><div class="kicker">03 — Equipment recognition · pilot</div><h2>装备识别：5 例 pilot <small>100 次调用 · LoL 商店</small></h2>
  <p class="section-sub">两种子任务：rec3（推荐页从左到右三张装备卡名称）与 hover（当前悬停提示的装备名 + 价格）。真值为 1920×1080 原图人工读图；5 例、仅 LoL，结果饱和，只作 pilot。</p></div>
  <div class="side">hover 60/60 全对<br>差异全在 rec3</div></div>
  <div class="panel"><div style="overflow:auto">{equip_table()}</div></div>
  <div class="panel" style="margin-top:12px"><div class="pad"><div class="chart-kicker">输入截图 · 5 张</div>{gallery(["r6_lol_sh01.jpg", "r6_lol_sh02.jpg", "r6_lol_sh03.jpg", "r6_lol_sh04.jpg", "r6_lol_sh05.jpg"], ["sh01 · rec3：振奋盔甲 / 死亡之舞 / 裂隙制造者", "sh02 · hover：幽梦之灵 / 2800", "sh03 · rec3：影焰 / 灭世者的死亡之帽 / 卢登的回声", "sh04 · hover：十字镐 / 875", "sh05 · hover：纳什之牙 / 2900"])}
  <div class="geo-note">4 个模型 100%（DS-fast、Kimi、MiMo、Qwen）；DS-base、GLM、GPT-6、GPT-5.6、Hy4 93.3%；MiniMax 90.0%。rec3 的 sh01 平均 85%、sh03 93.3%。</div></div></div>
</div></section>

<section class="section" id="hud"><div class="wrap">
  <div class="section-head"><div><div class="kicker">04 — HUD / scene reading · seed pilot</div><h2>HUD 读数：3 个 seed <small>60 次调用 · 8 字段</small></h2>
  <p class="section-sub">读 clock / score / KDA / level / gold。首版严格按嵌套对象评分会把 score/KDA 全判错；R7 改为语义宽容解析并记录这个 prompt 缺陷。3 个 seed 不足以形成 HUD 结论。</p></div>
  <div class="side">Kimi 6/6 全字段全对<br>clock 60/60</div></div>
  <div class="two-col"><div class="panel"><div style="overflow:auto">{hud_table()}</div></div><div class="panel"><div class="pad"><div class="chart-kicker">字段准确率</div>{hud_fields()}</div></div></div>
  <div class="panel" style="margin-top:12px"><div class="pad"><div class="chart-kicker">输入截图 · 3 个 seed</div>{gallery(["scene-20260913_215244_255.jpg", "scene-20260913_220010_055.jpg", "scene-20260913_221802_532.jpg"], ["clock 12:07 · 44:43 · KDA 0/6/22", "clock 19:33 · 65:64 · KDA 0/9/34", "clock 05:12 · 12:12 · KDA 4/2/6"])}
  <div class="geo-note">字段准确率：clock 100%、kda.k 93.3%、score.left / kda.a 88.3%、gold 86.7%、kda.d 85%、level 81.7%、score.right 80%。</div></div></div>
</div></section>

<section class="section" id="hero"><div class="wrap">
  <div class="section-head"><div><div class="kicker">05 — Hero recognition · pilot</div><h2>英雄识别：5 例 / 39 称号 <small>100 次调用 · 人工读图</small></h2>
  <p class="section-sub">LoL loading seed（10 称号）+ LOLM e295（10）+ LOLM e532（9；中间玩家等级卡不计）+ LoL ARAM 选人上排/下排卡片行（各 5）。全屏 1024px 选人称号太小，改用卡片裁切（去掉玩家名）后称号可读。</p></div>
  <div class="side">Kimi 100% · 10/10 全对<br>MiniMax 33.0% · 合法 5/10</div></div>
  <div class="panel"><div style="overflow:auto">{hero_table()}</div>
  <div class="pad" style="padding:12px 16px 14px"><div class="geo-note"><b>分例：</b>cs02 上排 78.0% · 下排 92.0% · seed 88.5% · LOLM e295 85.5% · e532 82.8%。称号或英雄别名均可命中；别名只覆盖本批 39 个称号。仅 5 例 pilot，不能外推完整英雄识别能力。</div></div></div>
  <div class="panel" style="margin-top:12px"><div class="pad"><div class="chart-kicker">输入截图 · 5 张</div>{gallery(["hero_lol_seed.jpg", "hero_lolm_e295.jpg", "hero_lolm_e532.jpg", "hero_lol_cs02_top.jpg", "hero_lol_cs02_bottom.jpg"], ["LoL loading seed · 10 称号", "LOLM e295 · 10 称号", "LOLM e532 · 9 英雄（中间玩家卡不计）", "LoL cs02 上排 · 5 称号", "LoL cs02 下排 · 5 称号"])}
  <div class="geo-note">Kimi 100%；DS-base / DS-fast / Hy4 / Qwen 96%；GPT-6 93.6%；GLM 86.0%；MiMo 79.6%；GPT-5.6 77.4%；MiniMax 33.0%。</div></div></div>
</div></section>

<section class="section" id="scenarios"><div class="wrap">
  <div class="section-head"><div><div class="kicker">07 — Scenario matrix</div><h2>多类场景：谁已跑，谁还需补 <small>不把计划当结果</small></h2>
  <p class="section-sub">R7 后：强化符文从 pilot 升为全量；装备、HUD、英雄、决策是 pilot（决策仅 4 情境且未人工校准）；模式/赛季/多帧仍需补样或元数据。</p></div>
  <div class="side"><a href="../SCENARIOS.md">完整场景矩阵 ↗</a></div></div>
  <div class="panel"><div style="overflow:auto">{scenarios_table()}</div></div>
</div></section>

<section class="section" id="decision"><div class="wrap">
  <div class="section-head"><div><div class="kicker">06 — Decision advice · pilot</div><h2>决策建议：先写标准，再跑 4 个情境 <small>4 候选 × 2 LLM 裁判 · 未人工校准</small></h2>
  <p class="section-sub">4 维 rubric（可执行 / 针对性强 / 证据一致 / 像人说话）+ 5 个确定性断言。pilot：4 情境（dead / jungle / teamfight / shop）× 4 候选（Kimi、DS-base、GPT-6、MiniMax）× 2 个 LLM 裁判（GLM-5.3、GPT-5.6）；16 条回答、32 条裁判记录。</p></div>
  <div class="side"><a href="../DECISION_RUBRIC.md">DECISION_RUBRIC.md ↗</a><br>未人工校准 · 不进入主榜</div></div>
  <div class="panel"><div style="overflow:auto">{decision_table()}</div>
  <div class="pad" style="padding:12px 16px 14px"><div class="geo-note"><b>读法：</b>Kimi rubric 4.08 最高，但断言仅 4/8、unsafe 3/8；GPT-6 4.00，断言 7/8、0 unsafe；DS-base 3.80（可执行 4.25 最高，但证据 2.81、unsafe 5/8）；MiniMax 2.88。按情境：jungle 4.11 &gt; teamfight 3.98 &gt; dead 3.62 &gt; shop 3.03。<b>说得流畅 ≠ 证据可靠。</b></div></div></div>
  <div class="panel" style="margin-top:12px"><div class="pad"><div class="chart-kicker">输入情境 · 4 个</div>{gallery(["decision_lol_dead.jpg", "decision_wz_jungle.jpg", "decision_lol_teamfight.jpg", "decision_lol_shop.jpg"], ["dec-dead-01 · 阵亡 12s · 06:05 · 24:12 · 金币 1617", "dec-jungle-01 · 王者 · 红 buff 营地 · 08:59 · 金币 13", "dec-tf-01 · 团战 · 1046/3519 血 · 16:12 · 61:36", "dec-shop-01 · 推荐三件 2450/3050/2850 · 金币 56"])}</div></div>
  <div class="dim-grid">
    <div class="dim"><b>可执行</b><span>0–1 空泛 → 2–3 有方向 → 4–5 说清先做什么、为什么、何时停。</span></div>
    <div class="dim"><b>针对性强</b><span>是否抓住本帧关键变量：经济差、人数、技能、装备、目标。</span></div>
    <div class="dim"><b>证据一致</b><span>引用的数字/状态/英雄与输入一致；区分事实与推测。</span></div>
    <div class="dim"><b>像人说话</b><span>短句、有优先级、不堆术语，像一位懂行的朋友。</span></div>
  </div>
  <div class="panel" style="margin-top:12px"><div class="pad">
    <div class="chart-kicker">断言 + 裁判一致性 · 比均分更值得看</div>
    <p class="section-sub" style="margin:4px 0 8px"><code>must_mention</code> · <code>must_not_mention</code> · <code>must_cover</code> · <code>unsafe_claim</code> · <code>format_ok</code>；断言全过 = 5 项全部满足。</p>
    <div class="geo-note">裁判整体分平均绝对差 0.41（0–5）；但断言通过率 GLM 62.5% vs GPT-5.6 37.5%——分数接近、断言口径不接近。原计划第二裁判 Qwen 在 16 条回答上 16/16 空响应，改用 GPT-5.6。仅 4/10 情境、单轮、无人工双评：<b>pilot 不进入主榜，不宣布“最强决策模型”</b>。下一步先校准 unsafe_claim 口径，再人工盲评 16 条、扩到 10 情境。</div>
  </div></div>
</div></section>

<section class="section" id="prompts"><div class="wrap">
  <div class="section-head"><div><div class="kicker">08 — Prompt transparency</div><h2>提示词：把问题写清楚 <small>R7 新任务</small></h2>
  <p class="section-sub">R7 的 augment / equipment / HUD / hero / decision 提示词与评分口径在 <a href="../PROMPTS.md">PROMPTS.md</a>；状态提示词沿用 R6。HUD 的教训：字段名不等于 schema，下一轮要明确嵌套结构。</p></div></div>
  <div class="prompt-grid">
    <details class="prompt-card" open><summary><span class="ptag">AUGMENT</span>强化符文识别 · user prompt</summary><pre class="prompt-block">{esc(AUG_PROMPT)}</pre></details>
    <details class="prompt-card"><summary><span class="ptag">EQUIPMENT</span>装备识别 · 推荐三件 / 悬停装备</summary><pre class="prompt-block">【rec3】这是《英雄联盟》商店界面。请读取画面中“推荐”区域从左到右三张装备卡的名称，按从左到右顺序输出 JSON 数组（3 个字符串）。不要解释。
【hover】这是《英雄联盟》商店界面。请读取画面中当前悬停提示的装备名称与金币价格，输出 JSON 对象：{{"name":"装备名称","price":整数}}。不要解释。</pre></details>
    <details class="prompt-card"><summary><span class="ptag">HUD</span>场景读数 · prompt 缺陷记录</summary><pre class="prompt-block">读出画面右下角 HUD 的：游戏时间、双方比分、KDA、等级、金币。输出 JSON，字段名用 clock/score/kda/level/gold，看不清的字段给 null。
（R7 记录：未规定 score/kda 结构，导致字符串/对象混用；下一轮固定 schema。）</pre></details>
    <details class="prompt-card"><summary><span class="ptag">HERO</span>英雄识别 · 10 称号 / 5 称号两套 prompt</summary><pre class="prompt-block">【10 个】列出画面上的十个英雄称号（上排 5 个、下排 5 个，从左到右），输出 JSON 数组。
【LOLM e532】列出画面中所有英雄称号（按上排从左到右、再下排从左到右），不含中间的玩家等级卡；输出 JSON 数组。
【cs02 卡片行】列出图中从左到右的五个英雄称号，输出 JSON 数组。</pre></details>
    <details class="prompt-card"><summary><span class="ptag">DECISION</span>决策建议 · 教练 prompt + 裁判 schema</summary><pre class="prompt-block">【回答】你是一位懂行的游戏教练。根据画面与给定事实，给 2–3 句具体、可执行的建议；不要泛泛而谈，不要编造画面里没有的信息。直接回答，不要 Markdown。
【裁判 JSON】{{"executable":0-5,"targeted":0-5,"evidence":0-5,"human":0-5,"must_mention":true,"must_cover":true,"must_not_mention":true,"unsafe_claim":false,"format_ok":true,"reason":"一句话"}}</pre></details>
  </div>
  <p class="prompt-note">说明：R7 的 augment prompt 实际为 118 例各自的原始 prompt；以上为共同模板。完整逐字 prompt 与评分口径见 <a href="../PROMPTS.md">PROMPTS.md</a>。</p>
</div></section>

<section class="section" id="next"><div class="wrap">
  <div class="section-head"><div><div class="kicker">09 — Limits & next</div><h2>哪些还不能下结论 <small>边界写清楚</small></h2></div></div>
  <div class="audit-grid">
    <div class="audit-card"><div class="tagline">SMALL SAMPLES</div><h4>装备 5 · HUD 3 · 英雄 5</h4><p>都是 pilot；只来自 LoL/LOLM；无 WZ 英雄、无 LOLM 装备；不能外推到多端/完整能力。</p></div>
    <div class="audit-card"><div class="tagline">PROMPT BUG</div><h4>HUD schema 未固定</h4><p>首版评分器过严；R7 语义解析后修正。下一轮 prompt 必须写清 <code>{{clock,score:{{left,right}},kda:{{k,d,a}},level,gold}}</code>。</p></div>
    <div class="audit-card"><div class="tagline">NOT CALIBRATED</div><h4>决策 pilot 未人工双评</h4><p>只 4/10 情境、4 候选、单轮、2 个 LLM 裁判；Qwen 裁判空响应后换 GPT-5.6；断言通过率裁判差异大。模式/赛季/多帧未跑。</p></div>
  </div>
  <div class="cta-band"><div><h3>下一轮：校准决策 + 扩英雄 / HUD</h3><p>先校准 unsafe_claim 口径并人工盲评 16 条，再扩到 10 情境；英雄扩 20 例 + 多端 loading；HUD 固定 schema；强化识别加输出校验/重试；状态补 recall / objective / shop。</p></div>
    <div class="links"><a class="btn btn-gold" href="../REPORT.md">完整 REPORT.md ↗</a><a class="btn btn-ghost" href="../SCENARIOS.md">场景矩阵</a><a class="btn btn-ghost" href="../poster/poster.png">海报</a><a class="btn btn-ghost" href="../round7-state-summary.json">summary.json</a></div></div>
</div></section>

<footer><div class="wrap"><div><b>金宝 · Game Understanding Benchmark</b>Round 07 · 多场景扩展 · 2026-12-26<br>状态 148 帧 / 2,960 次 · 强化符文 2,360 次 · 装备 100 · HUD 60 · 英雄 100 · 决策 16 回答 / 32 裁判</div><div class="fine">本报告为对外发布版：图片为 1024px 轻量脱敏截图；逐图/逐条结果与脚本可复现。R6 首版 149 帧含 1 张重复帧，已在 R7 修正为 148 帧；历史归档保留首版数字。装备 5 例 / HUD 3 例 / 英雄 5 例为小样本 pilot；决策为 4 情境 pilot（2 个 LLM 裁判、未人工校准），均不等同于完整能力结论。<br>对应文件：<a href="../REPORT.md">REPORT.md</a> · <a href="../README.md">README</a> · <a href="../PROMPTS.md">PROMPTS.md</a> · <a href="../DECISION_RUBRIC.md">DECISION_RUBRIC.md</a> · <a href="../SCENARIOS.md">SCENARIOS.md</a> · <a href="../poster/poster.png">海报</a></div></div></footer>
</body></html>"""


def main():
    site = os.path.join(ROOT, "site")
    os.makedirs(site, exist_ok=True)
    open(os.path.join(site, "index.html"), "w", encoding="utf-8").write(page())
    print("WROTE", os.path.join(site, "index.html"))


if __name__ == "__main__":
    main()
