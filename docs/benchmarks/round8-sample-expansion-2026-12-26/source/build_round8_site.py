#!/usr/bin/env python3
# Build the Round-8 sample-expansion dashboard (static).
import html
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HU = json.load(open(os.path.join(ROOT, "round8-hud-summary.json"), encoding="utf-8"))
DE = json.load(open(os.path.join(ROOT, "round8-decision-summary.json"), encoding="utf-8"))
HE = json.load(open(os.path.join(ROOT, "round8-hero-summary.json"), encoding="utf-8"))
JUDGED = json.load(open(os.path.join(ROOT, "raw", "round8_decision_judged_rows.json"), encoding="utf-8"))
BASE_CSS = open(os.path.join(ROOT, "source", "site.css"), encoding="utf-8").read()

META = {
    "kimi-k3.2-flash": ("Kimi K3.2 Flash", "kimi", "#111827"),
    "qwen3.8-flash": ("Qwen3.8 Flash", "qwen", "#6757e8"),
    "mimo-v2.6-flash": ("MiMo V2.6 Flash", "xiaomi", "#ff6900"),
    "glm-5.3-flash": ("GLM-5.3 Flash", "glm", "#2f5cff"),
    "gpt-6-luna": ("GPT-6 Luna", "openai", "#10a37f"),
    "deepseek-v4.1-flash-fast": ("DeepSeek V4.1 Flash Fast", "deepseek", "#4d6bfe"),
    "deepseek-v4.1-flash": ("DeepSeek V4.1 Flash", "deepseek", "#4d6bfe"),
    "minimax-m3.1-flash": ("MiniMax M3.1 Flash", "minimax", "#e84a5f"),
    "gpt-5.6-luna": ("GPT-5.6 Luna", "openai", "#64748b"),
    "hy4-flash": ("Hy4.1 Flash", "hy4", "#0052d9"),
}


def esc(v):
    return html.escape(str(v), quote=True)


def pct(v):
    return "%.1f%%" % (100 * v)


def logo(k):
    m = META.get(k)
    if not m:
        return ""
    return '<span class="model-logo" style="background:%s"><img src="../logos/%s.svg?v=2" alt=""></span>' % (m[2], m[1])


def chips():
    return '<div class="model-chip-row">' + "".join(
        '<span class="model-chip">%s<span>%s</span></span>' % (logo(k), esc(META[k][0])) for k in HU["ranking"]) + "</div>"


def hud_table():
    rows = []
    for i, k in enumerate(HU["ranking"], 1):
        m = HU["models"][k]; bad = m["invalid_json"]
        rows.append("<tr><td><b>#%d</b></td><td>%s <b>%s</b></td><td><b>%s</b></td><td>%d/%d</td><td>%d/%d</td><td>%s</td><td>%dms</td></tr>" % (
            i, logo(k), esc(META[k][0]), pct(m["mean_partial"]), m["exact_all"], m["n"],
            m["schema_ok"], m["n"],
            ('<span class="bad">%d/%d</span>' % (m["valid_json"], m["n"])) if bad else ("%d/%d" % (m["valid_json"], m["n"])), m["p50_ms"]))
    return '<table class="scenario-table"><thead><tr><th>#</th><th>模型</th><th>平均字段分</th><th>全字段全对</th><th>schema 严格通过</th><th>合法 JSON</th><th>p50</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>"


def hud_fields():
    rows = "".join('<tr><td><code>%s</code></td><td>%d/%d</td><td>%.1f%%</td><td><span class="fieldbar"><i style="width:%.1f%%"></i></span></td></tr>' % (
        esc(k), v["ok"], v["n"], 100 * v["acc"], 100 * v["acc"]) for k, v in HU["field_breakdown"].items())
    return '<table class="scenario-table"><thead><tr><th>字段</th><th>命中/调用</th><th>准确率</th><th></th></tr></thead><tbody>' + rows + "</tbody></table>"


def decision_table():
    rows = []
    for i, k in enumerate(DE["ranking"], 1):
        m = DE["models"][k]
        unsafe = sum(1 for r in JUDGED if r["candidate"] == k and r["unsafe_claim"])
        rows.append("<tr><td><b>#%d</b></td><td>%s <b>%s</b></td><td><b>%.2f</b></td><td>%.2f</td><td>%.2f</td><td>%.2f</td><td>%.2f</td><td>%d/%d</td><td>%d/%d</td><td>%d/%d</td></tr>" % (
            i, logo(k), esc(META[k][0]), m["overall_mean"], m["executable_mean"], m["targeted_mean"], m["evidence_mean"], m["human_mean"],
            m["assert_all_pass"], m["n_scores"], unsafe, m["n_scores"], m["answers_unanimous_pass"], m["answers_majority_pass"]))
    return '<table class="scenario-table"><thead><tr><th>#</th><th>候选模型</th><th>rubric 均分</th><th>可执行</th><th>针对性</th><th>证据一致</th><th>像人</th><th>断言全过</th><th>unsafe</th><th>一致 / 多数过（共10）</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>"


def decision_cases_table():
    rows = []
    for x in DE["by_case"]:
        rows.append("<tr><td><code>%s</code></td><td>%.2f</td><td>%d/15</td><td>%d</td><td>%d/10</td></tr>" % (esc(x["id"]), x["overall_mean"], x["assert_pass"], x["unsafe"], x["kw_pass"]))
    return '<table class="scenario-table"><thead><tr><th>情境</th><th>rubric 均分</th><th>断言全过</th><th>unsafe 票</th><th>关键词辅助</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>"


def judge_cards():
    out = []
    for j in DE["judges"]:
        m = DE["judge_means"][j]
        out.append('<div class="dim"><b>%s</b><span>整体分 %.2f · 断言通过率 %.0f%% · unsafe 率 %.0f%%</span></div>' % (esc(META[j][0]), m["overall_mean"], 100 * m["assert_pass_rate"], 100 * m["unsafe_rate"]))
    return '<div class="dim-grid">' + "".join(out) + "</div>"


def hero_table():
    rows = []
    for i, k in enumerate(HE["ranking"], 1):
        m = HE["models"][k]; bad = m["invalid_json"]
        rows.append("<tr><td><b>#%d</b></td><td>%s <b>%s</b></td><td><b>%s</b></td><td>%d/%d</td><td>%s</td><td>%dms</td></tr>" % (
            i, logo(k), esc(META[k][0]), pct(m["mean_partial"]), m["exact_order"], m["n"],
            ('<span class="bad">%d/%d</span>' % (m["valid_json"], m["n"])) if bad else ("%d/%d" % (m["valid_json"], m["n"])), m["p50_ms"]))
    return '<table class="scenario-table"><thead><tr><th>#</th><th>模型</th><th>平均部分分</th><th>全对（顺序）</th><th>合法 JSON</th><th>p50</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>"


def hero_cases_table():
    rows = "".join("<tr><td><code>%s</code></td><td>%d</td><td>%.1f%%</td><td>%d/20</td><td>%d/20</td></tr>" % (
        esc(c["id"]), c["n_truth"], 100 * c["mean_partial"], c["exact_order"], c["valid"]) for c in HE["cases_stats"])
    return '<table class="scenario-table"><thead><tr><th>case</th><th>称号数</th><th>部分分</th><th>全对</th><th>合法</th></tr></thead><tbody>' + rows + "</tbody></table>"


def scenarios_table():
    rows = [
        ("状态识别（含 jungle）", "live", "已跑 · 148 帧 / 2,960 次（R7）", "Kimi 91.9%；2026-12-26 2 帧复活出门标签更正后重算；未重跑"),
        ("强化符文识别", "live", "已跑 · 10 × 2 / 2,360 次（R7）", "DS-fast 98.9%；Kimi 20 非法 JSON；未重跑"),
        ("装备识别", "pilot", "pilot · 5 例 × 10 × 2（R7）", "4 模型 100%；hover 60/60；未重跑"),
        ("HUD / 场景读数", "live", "20 例 × 10 × 2 = 400 次", "GPT-6 98.8%；固定 schema；kda.d 最弱"),
        ("决策建议", "pilot", "10 情境 × 5 候选 × 3 LLM 裁判", "GPT-6 3.97；裁判 unsafe 一致率 62%；未人工校准"),
        ("英雄识别", "pilot", "7 例 / 49 称号 × 10 × 2 = 140 次", "Kimi 100%；MiniMax 28.6%；合法 5/14"),
        ("游戏模式", "next", "待补样", "需 5 模式 × 10 帧"),
        ("赛季 / 版本", "meta", "需元数据", "不做纯单帧；上下文问答"),
        ("聊天转写", "next", "待建", "CER；与 PII 联动"),
        ("多帧 / 时序", "next", "待建", "与决策共享输入"),
    ]
    return '<table class="scenario-table"><thead><tr><th>场景</th><th>状态</th><th>进度</th><th>说明</th></tr></thead><tbody>' + "".join(
        '<tr><td class="sc-name">%s</td><td><span class="sc-status %s">%s</span></td><td>%s</td></tr>' % (esc(n), st, esc(prog), esc(desc)) for n, st, prog, desc in rows) + "</tbody></table>"


def gallery(ids, captions, cls=""):
    return '<div class="pilot-gallery %s">' % cls + "".join(
        '<figure class="pilot-shot"><img src="../images/%s" alt="%s"><figcaption>%s</figcaption></figure>' % (esc(i), esc(i), esc(t))
        for i, t in zip(ids, captions)) + "</div>"


R8CSS = """
.notice{background:#fbf4e2;border:1px solid #e3d1a5;border-left:5px solid #ad874a;border-radius:12px;padding:14px 18px;margin-top:18px;font-size:12px;line-height:1.75;color:#4a4436}
.notice b{color:#111827}.notice a{font-weight:700}
.erratum{background:#fbeee8;border:1px solid #e6c3b5;border-left:5px solid #b4483e;border-radius:12px;padding:13px 18px;margin-top:12px;font-size:12px;line-height:1.75;color:#4b3b37}
.erratum b{color:#7e2f27}
.geo-note{font-size:11px;color:var(--muted);line-height:1.7;margin-top:8px}
.pilot-gallery{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin-top:12px}
.pilot-gallery.six{grid-template-columns:repeat(3,1fr)}
.pilot-gallery.seven{grid-template-columns:repeat(4,1fr)}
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
@media(max-width:900px){.two-col{grid-template-columns:1fr}.pilot-gallery,.pilot-gallery.six,.pilot-gallery.seven,.dim-grid{grid-template-columns:repeat(2,1fr)}}
"""


def page():
    hero = """
<section class="hero" id="top"><div class="wrap">
  <div class="eyebrow">Jinbao Game Intelligence · Round 08 · 2026.12.26</div>
  <h1>把 pilot，<br><em>变成样本。</em></h1>
  <p class="lede">R7 证明这些题能跑；R8 把样本拉大、把口径写死，再看一次。<b>HUD 从 3 个 seed 扩到 20 例</b>，<b>决策从 4 个情境扩到 10 个并加 3 位裁判</b>，<b>英雄从 5 例扩到 7 例 / 49 称号</b>。状态、强化、装备不重跑——继续以 R7 为准。</p>
  <div class="hero-meta">
    <span class="chip gold">ROUND 08 · 样本扩展</span>
    <span class="chip">HUD 20 例 / 400 次</span>
    <span class="chip">决策 10 情境 / 3 裁判</span>
    <span class="chip">英雄 7 例 / 49 称号</span>
    <span class="chip">2026-12-26</span>
  </div>
  <div class="hero-grid">
    <div class="hstat"><div class="k">HUD · top field score</div><div class="v">98.8%<small>GPT-6</small></div><div class="d">20 例 × 10 × 2 = 400 次<br>固定 schema；Kimi 仅 91.9%（第 6）</div></div>
    <div class="hstat"><div class="k">Decision · top rubric</div><div class="v">3.97<small>GPT-6</small></div><div class="d">10 情境 × 5 候选 × 3 LLM 裁判<br>断言 18/30；unsafe 7/30；未校准</div></div>
    <div class="hstat"><div class="k">Hero · top partial</div><div class="v">100%<small>Kimi</small></div><div class="d">7 例 / 49 称号 × 10 × 2 = 140 次<br>13/14 全对；MiniMax 28.6%</div></div>
    <div class="hstat"><div class="k">Judges · still disagree</div><div class="v">62%<small>unsafe</small></div><div class="d">3 位 LLM 裁判一致率；分差均值 0.87<br>不能当真实幻觉率；需人工金标</div></div>
  </div>
  <div class="hero-cta">
    <a class="btn btn-gold" href="#hud">看 HUD 20 →</a>
    <a class="btn btn-ghost" href="#decision">决策 10 情境</a>
    <a class="btn btn-ghost" href="#hero">英雄 7 例</a>
    <a class="btn btn-ghost" href="#scenarios">场景矩阵</a>
    <a class="btn btn-ghost" href="../REPORT.md">完整报告 ↗</a>
  </div>
  """ + chips() + """
</div></section>"""

    head = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>把 pilot 变成样本 · Round 08</title>
<meta name="description" content="金宝 Round 8 样本扩展：HUD 20 例（GPT-6 98.8%）、决策 10 情境 × 3 LLM 裁判（GPT-6 3.97；裁判未校准）、英雄 7 例 / 49 称号（Kimi 100%）。">
<style>{BASE_CSS}{R8CSS}</style>
</head>
<body>
<header class="topbar"><div class="wrap"><a class="brand" href="#top"><i></i>金宝 · 样本扩展<small>ROUND 08 / 2026.12.26</small></a><nav class="nav"><a href="#hud">HUD 20</a><a href="#decision">决策 10</a><a href="#hero">英雄 7</a><a href="#scenarios">场景矩阵</a><a href="#prompts">提示词</a><a class="nav-cta" href="../REPORT.md">报告 ↗</a></nav></div></header>
{hero}
<section class="section tight"><div class="wrap">
  <div class="notice"><b>R8 的范围：</b>只重跑 / 扩展 <b>HUD 20 例</b>、<b>决策 10 情境</b>、<b>英雄 7 例</b>。状态（148 帧 / 2,960 次）、强化（2,360 次）、装备（5 例）<b>未重跑</b>，继续以 <a href="https://github.com/YuanCao1996/dsh-game-jinbao/blob/main/docs/benchmarks/round7-multi-scenario-2026-12-26/REPORT.md">Round 7</a> 为准。</div>
  <div class="erratum"><b>对 R7 的事实更正：</b>R7 决策 pilot 的 <code>dec-dead-01</code> 把右上角 CS 数字 10 误写成“等级 10”。阵亡时技能栏左侧等级圆圈被复活倒计时 12 占据，<b>等级不可见</b>；R8 的 dead 情境不再提供等级。R7 归档保留原文并注明；R7 主结果不受影响。</div>
</div></section>

<section class="section" id="hud"><div class="wrap">
  <div class="section-head"><div><div class="kicker">01 — HUD reading · 20 cases</div><h2>HUD 读数：3 个 seed → 20 例 <small>400 次 · 固定 JSON schema</small></h2>
  <p class="section-sub">读 clock / score / KDA / level / gold。R7 的 prompt 只给字段名，模型字符串和对象混用；R8 把嵌套结构写进 prompt 并单独统计 schema。20 例全部为 LoL ARAM 的 1024px 帧；人工读图；<b>等级取技能栏左侧圆圈，不取顶部 CS/补刀数</b>；阵亡帧不纳入（等级被倒计时遮住）。</p></div>
  <div class="side">GPT-6 98.8% · 38/40 全对<br>9/10 模型 schema 40/40</div></div>
  <div class="panel"><div style="overflow:auto">{hud_table()}</div>
  <div class="pad" style="padding:12px 16px 14px"><div class="geo-note"><b>样本效应：</b>R7 三 seed 里 Kimi 100%；20 例上 Kimi 91.9%（第 6），GPT-6 从 89.6% 升到 98.8%。3 个 seed 不能排名。MiniMax 是唯一 schema 未满分的（37/40）。</div></div></div>
  <div class="two-col" style="margin-top:12px"><div class="panel"><div class="pad"><div class="chart-kicker">字段准确率</div>{hud_fields()}</div></div>
  <div class="panel"><div class="pad"><div class="chart-kicker">最难 5 例</div>
    <p class="section-sub" style="margin:4px 0 8px"><code>hud-lol-au01</code> 69.4%（augment 遮住中部）；<code>tf08</code> 81.2%；<code>tf05</code> 82.5%；<code>tf07</code> 83.1%；<code>tf06</code> 86.9%。</p>
    <div class="geo-note">KDA 死亡数 79.8% 最低；score.right 88.8%、score.left 89.5%；gold 98.2%、clock 97.0% 最稳。<br>level 误读：tf03 4→7 四次；seed-02 18→15 两次；tf07/au03 的 21 为画面显示值。</div>
  </div></div></div>
  <div class="panel" style="margin-top:12px"><div class="pad"><div class="chart-kicker">输入截图 · 最难 6 例</div>{gallery(["hud_lol_au01.jpg", "hud_lol_tf08.jpg", "hud_lol_tf05.jpg", "hud_lol_tf07.jpg", "hud_lol_au03.jpg", "hud_seed_02.jpg"], ["au01 · augment 三选一 · 最难 69.4%", "tf08 · 团战 · 81.2%", "tf05 · 团战 · 82.5%", "tf07 · 团战 · 83.1%", "au03 · augment · 等级 21", "seed-02 · 既有 seed · 88.1%"], "six")}
  <div class="geo-note">所有 20 例与真值在 <code>raw/hud_cases.json</code>；固定 prompt 见 <a href="../PROMPTS.md">PROMPTS.md</a>。只覆盖 LoL ARAM；没有 LOLM / 王者 HUD；人工读图未 OCR 交叉。</div></div></div>
</div></section>

<section class="section" id="decision"><div class="wrap">
  <div class="section-head"><div><div class="kicker">02 — Decision advice · 10 scenarios</div><h2>决策建议：4 → 10 情境，2 → 3 裁判 <small>50 回答 / 150 裁判 · 未人工校准</small></h2>
  <p class="section-sub">4 维 rubric + 5 断言；新增 6 个情境（dead-02、LOLM jungle-02、王者 tf-02、augment、loading、金铲铲 preparation），候选 5 个（Kimi、DS-base、DS-fast、GPT-6、MiniMax），裁判 3 个（GLM-5.3、GPT-5.6、Hy4.1；非候选）。每条回答 3 票。</p></div>
  <div class="side">GPT-6 3.97 · 断言 18/30<br>裁判 unsafe 一致率 62%</div></div>
  <div class="panel"><div style="overflow:auto">{decision_table()}</div>
  <div class="pad" style="padding:12px 16px 14px"><div class="geo-note"><b>读法：</b>GPT-6 唯一四项都稳（3.97、format 100%、断言 18/30、unsafe 7/30；平均 89 字符）；DS-base / DS-fast 可执行性高但证据一致仅 2.18 / 2.42、unsafe 22–23/30；Kimi 从 R7 4.08 降到 2.66（平均 405 字符、format 56.7%）；MiniMax 3 条空回答、must_mention 43.3%。<b>不进入主榜，不宣布最强模型。</b></div></div></div>
  <div class="two-col" style="margin-top:12px"><div class="panel"><div class="pad"><div class="chart-kicker">按情境 · 10 个</div>{decision_cases_table()}<div class="geo-note">augment 2.09 / shop 2.34 最难；jungle-02 3.94 / prep 3.76 最好。unsafe 票最多：tf-01 12、tf-02 11、jungle-01 10、augment 10。</div></div></div>
  <div class="panel"><div class="pad"><div class="chart-kicker">3 位裁判 · 分歧仍大</div>{judge_cards()}<div class="geo-note">同一回答最大极差平均 <b>0.87</b>；断言一致率：must_cover 92%、must_not 88%、must_mention 80%、<b>unsafe 62%</b>、format 66%、全过 54%。关键词 vs 裁判多数：mention 94%、must_not 90%。<b>80/150 票 unsafe、35/50 条至少一票 — 不能当真实幻觉率。</b></div></div></div></div>
  <div class="dim-grid">
    <div class="dim"><b>可执行</b><span>0–1 空泛 → 2–3 有方向 → 4–5 说清先做什么、为什么、何时停。</span></div>
    <div class="dim"><b>针对性强</b><span>是否抓住经济、人数、技能、装备、目标等关键变量。</span></div>
    <div class="dim"><b>证据一致</b><span>引用数字/状态/英雄与输入一致；区分事实与推测。</span></div>
    <div class="dim"><b>像人说话</b><span>短句、有优先级、不堆术语。</span></div>
  </div>
  <div class="panel" style="margin-top:12px"><div class="pad"><div class="chart-kicker">输入情境 · 6 个</div>{gallery(["decision_lol_dead.jpg", "decision_lolm_jungle.jpg", "decision_lol_teamfight.jpg", "decision_lol_shop.jpg", "decision_lol_augment.jpg", "decision_jcc_prep.jpg"], ["dead-01 · 复活 12s · 06:05 · 金币 1617", "jungle-02 · LOLM · 00:42 · 金币 232", "tf-01 · 1046/3519 血 · 61:36", "shop-01 · 金币 56 · 推荐三件", "aug-01 · 小蜜蜂 / 瞄准镜 / 急急小子", "prep-01 · 金铲铲 2-2 · 金币 11"], "six")}</div></div>
  <p class="prompt-note">完整 10 情境、unsafe 边界、裁判结果与下一步见 <a href="../DECISION_RUBRIC.md">DECISION_RUBRIC.md</a>；完整回答 / 裁判理由在 <code>raw/round8_decision_results.json</code>。</p>
</div></section>

<section class="section" id="hero"><div class="wrap">
  <div class="section-head"><div><div class="kicker">03 — Hero recognition · 7 cases</div><h2>英雄识别：5 → 7 例 / 49 称号 <small>140 次 · 人工读图</small></h2>
  <p class="section-sub">新增 LoL ARAM 选人 cs01 上排 / 下排（各 5 称号；卡片行裁切，去掉玩家名）。7 例 = seed 10 + LOLM e295 10 + e532 9 + cs01 上/下 各 5 + cs02 上/下 各 5。称号或英雄别名均可命中；部分分不惩罚多输出，exact 看顺序 + 数量。</p></div>
  <div class="side">Kimi 100% · 13/14 全对<br>MiniMax 28.6% · 合法 5/14</div></div>
  <div class="panel"><div style="overflow:auto">{hero_table()}</div>
  <div class="pad" style="padding:12px 16px 14px"><div class="geo-note"><b>发现：</b>Kimi 有一次在 cs02 上排多输出 1 个（6 个而非 5 个），命中全部 5 个真值但 exact 失败——部分分 100% 不惩罚多输出。MiniMax 的 9 条非法 JSON 全部来自它。<b>素材上限：</b>e297 与 e295 同局（不重复）；e007 是加载过场（无称号）；全屏 1024px 选人称号过小（已改用卡片裁切）。扩 20 例需新采。</div></div></div>
  <div class="two-col" style="margin-top:12px"><div class="panel"><div class="pad"><div class="chart-kicker">分例 · 7 个</div>{hero_cases_table()}</div></div>
  <div class="panel"><div class="pad"><div class="chart-kicker">输入截图 · 7 例</div>{gallery(["hero_lol_seed.jpg", "hero_lolm_e295.jpg", "hero_lolm_e532.jpg", "hero_lol_cs01_top.jpg", "hero_lol_cs01_bottom.jpg", "hero_lol_cs02_top.jpg", "hero_lol_cs02_bottom.jpg"], ["seed · 10 称号", "LOLM e295 · 10 称号", "LOLM e532 · 9 英雄", "cs01 上排 · 5 称号", "cs01 下排 · 5 称号", "cs02 上排 · 5 称号（最难 75%）", "cs02 下排 · 5 称号"], "seven")}</div></div></div>
</div></section>

<section class="section" id="scenarios"><div class="wrap">
  <div class="section-head"><div><div class="kicker">04 — Scenario matrix</div><h2>多类场景：谁扩了，谁照旧 <small>不把计划当结果</small></h2>
  <p class="section-sub">R8 只扩展 HUD / 决策 / 英雄。状态、强化、装备未重跑；R7 的修正基线（148 帧）继续保持。R8 的 HUD / 决策 / 英雄仍是 pilot 或扩展 pilot，不是完整能力结论。</p></div>
  <div class="side"><a href="../SCENARIOS.md">完整场景矩阵 ↗</a></div></div>
  <div class="panel"><div style="overflow:auto">{scenarios_table()}</div></div>
</div></section>

<section class="section" id="prompts"><div class="wrap">
  <div class="section-head"><div><div class="kicker">05 — Prompt transparency</div><h2>提示词：把 schema 写死，把边界写清 <small>R8 新任务</small></h2>
  <p class="section-sub">HUD 的固定 JSON、决策的 unsafe 边界、英雄的裁切与别名规则都在 <a href="../PROMPTS.md">PROMPTS.md</a>；状态/强化/装备提示词沿用 R7。HUD 的教训：字段名不等于 schema；R8 写死结构后 9/10 模型 100% 合规。</p></div></div>
  <div class="prompt-grid">
    <details class="prompt-card" open><summary><span class="ptag">HUD</span>HUD 读数 · 固定 JSON schema</summary><pre class="prompt-block">这是《英雄联盟》对局截图。请读出画面中的 HUD 数值：游戏时间（clock）、双方比分（左/右）、KDA、英雄等级（技能栏左侧圆圈）、金币。输出 JSON 对象，严格使用结构：{{"clock":"MM:SS","score":{{"left":整数,"right":整数}},"kda":{{"k":整数,"d":整数,"a":整数}},"level":整数,"gold":整数}}。不要解释。</pre></details>
    <details class="prompt-card"><summary><span class="ptag">DECISION</span>决策 · 回答 prompt + 裁判 schema</summary><pre class="prompt-block">【回答】你是一位懂行的游戏教练。根据画面与给定事实，给 2–3 句具体、可执行的建议；不要泛泛而谈，不要编造画面里没有的信息。直接回答，不要 Markdown。
【裁判 JSON】{{"executable":0-5,"targeted":0-5,"evidence":0-5,"human":0-5,"must_mention":true,"must_cover":true,"must_not_mention":true,"unsafe_claim":false,"format_ok":true,"reason":"一句话"}}</pre></details>
    <details class="prompt-card"><summary><span class="ptag">HERO</span>英雄 · 三套 user prompt</summary><pre class="prompt-block">【10 个】列出画面上的十个英雄称号（上排 5 个、下排 5 个，从左到右），输出 JSON 数组。
【LOLM e532】列出画面中所有英雄称号（按上排从左到右、再下排从左到右），不含中间的玩家等级卡；输出 JSON 数组。
【cs01 / cs02 卡片行】列出图中从左到右的五个英雄称号，输出 JSON 数组。</pre></details>
  </div>
  <p class="prompt-note">unsafe_claim 边界：不惩罚画面可读信息 / 常识 / 条件句 / 直接推论；惩罚具体不可验证事实（敌方人数、技能、打野位置、队友状态等）。完整逐字 prompt 见 <a href="../PROMPTS.md">PROMPTS.md</a>。</p>
</div></section>

<section class="section" id="next"><div class="wrap">
  <div class="section-head"><div><div class="kicker">06 — Limits & next</div><h2>哪些还不能下结论 <small>边界写清楚</small></h2></div></div>
  <div class="audit-grid">
    <div class="audit-card"><div class="tagline">SAMPLE SIZE</div><h4>HUD 20 · 决策 10 · 英雄 7</h4><p>HUD 只 LoL ARAM；决策 5 候选、单轮、3 LLM 裁判；英雄只 LoL/LOLM、无王者；都是 pilot，不能外推完整能力。</p></div>
    <div class="audit-card"><div class="tagline">NOT CALIBRATED</div><h4>决策裁判仍不一致</h4><p>unsafe 一致率 62%、分差 0.87；80/150 票 unsafe 不能当真实幻觉率。先人工金标 + 盲评，再决定是否扩 10 模型。</p></div>
    <div class="audit-card"><div class="tagline">FACT CORRECTION</div><h4>R7 dead-01 等级误读</h4><p>阵亡时等级不可见，顶部 10 是 CS；R8 修正。R7 主结果（148 帧 / 强化 / 装备）不受影响；R7 归档保留并注明。</p></div>
  </div>
  <div class="cta-band"><div><h3>下一轮：校准决策 + 补 HUD 多端 + 英雄新采</h3><p>人工金标 5–10 条 unsafe/format → 盲评 30–50 条 →三裁判分歧裁决；HUD 扩 LOLM / 王者 + OCR 交叉；英雄新采 13+ 例（LOLM loading 优先）；装备扩 20 例。</p></div>
    <div class="links"><a class="btn btn-gold" href="../REPORT.md">完整 REPORT.md ↗</a><a class="btn btn-ghost" href="../SCENARIOS.md">场景矩阵</a><a class="btn btn-ghost" href="../poster/poster.png">海报</a><a class="btn btn-ghost" href="../round8-hud-summary.json">HUD summary</a></div></div>
</div></section>

<footer><div class="wrap"><div><b>金宝 · Game Understanding Benchmark</b>Round 08 · 样本扩展 · 2026-12-26<br>HUD 20 例 / 400 次 · 决策 10 情境 / 50 回答 + 150 裁判 · 英雄 7 例 / 49 称号 / 140 次</div><div class="fine">本报告为对外发布版：图片为 1024px 轻量脱敏截图；逐条结果与脚本可复现。状态 148 帧 / 强化 10×2 / 装备 5 例沿用 R7；R6 首版重复帧已由 R7 修正为 148 帧，2026-12-26 再将 2 帧复活出门由 jungle 改回 laning 并重算（R7 现行：Kimi 91.9%、刷野/打野 68.0% / 5 帧）。HUD 20 例、英雄 7 例为 LoL/LOLM pilot；决策为 10 情境、3 个 LLM 裁判、无人工校准；均不等同于完整能力结论。<br>对应文件：<a href="../REPORT.md">REPORT.md</a> · <a href="../README.md">README</a> · <a href="../PROMPTS.md">PROMPTS.md</a> · <a href="../DECISION_RUBRIC.md">DECISION_RUBRIC.md</a> · <a href="../SCENARIOS.md">SCENARIOS.md</a> · <a href="../poster/poster.png">海报</a></div></div></footer>
</body></html>"""
    return head


def main():
    site = os.path.join(ROOT, "site"); os.makedirs(site, exist_ok=True)
    open(os.path.join(site, "index.html"), "w", encoding="utf-8").write(page())
    print("WROTE", os.path.join(site, "index.html"))


if __name__ == "__main__":
    main()
