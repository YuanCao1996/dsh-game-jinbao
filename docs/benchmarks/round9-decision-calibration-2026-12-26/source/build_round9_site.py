#!/usr/bin/env python3
import html, json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = json.load(open(os.path.join(ROOT, "raw", "gold_baseline_summary.json"), encoding="utf-8"))
C = json.load(open(os.path.join(ROOT, "raw", "gold_calibrated_summary.json"), encoding="utf-8"))
A = json.load(open(os.path.join(ROOT, "raw", "judge_agreement.json"), encoding="utf-8"))
G = json.load(open(os.path.join(ROOT, "raw", "decision_gold_labels.json"), encoding="utf-8"))
SR = json.load(open(os.path.join(ROOT, "raw", "sr_summary.json"), encoding="utf-8"))
SR_ZH = {"teamfight": "团战", "laning": "对线/发育", "dead": "阵亡", "augment": "强化选择", "shop": "商店", "jungle": "刷野/打野"}
def sz(s): return SR_ZH.get(s, s)
BASE_CSS = open(os.path.join(ROOT, "source", "site.css"), encoding="utf-8").read()
META = {
    "kimi-k3.2-flash": ("Kimi K3.2 Flash", "kimi", "#111827"),
    "deepseek-v4.1-flash-fast": ("DeepSeek V4.1 Flash Fast", "deepseek", "#4d6bfe"),
    "deepseek-v4.1-flash": ("DeepSeek V4.1 Flash", "deepseek", "#4d6bfe"),
    "gpt-6-luna": ("GPT-6 Luna", "openai", "#10a37f"),
    "minimax-m3.1-flash": ("MiniMax M3.1 Flash", "minimax", "#e84a5f"),
    "glm-5.3-flash": ("GLM-5.3 Flash", "glm", "#2f5cff"),
    "gpt-5.6-luna": ("GPT-5.6 Luna", "openai", "#64748b"),
    "hy4-flash": ("Hy4.1 Flash", "hy4", "#0052d9"),
    "mimo-v2.6-flash": ("MiMo V2.6 Flash", "xiaomi", "#ff6900"),
    "qwen3.8-flash": ("Qwen3.8 Flash", "qwen", "#6757e8"),
}
def esc(v): return html.escape(str(v), quote=True)
def logo(k):
    if k not in META: return ""
    return '<span class="model-logo" style="background:%s"><img src="../logos/%s.svg" alt=""></span>' % (META[k][2], META[k][1])
def chips():
    return '<div class="model-chip-row">' + "".join('<span class="model-chip">%s<span>%s</span></span>' % (logo(k), esc(META[k][0])) for k in META) + '</div>'

def cand_table():
    rows = []
    for k in ["gpt-6-luna", "deepseek-v4.1-flash-fast", "kimi-k3.2-flash", "deepseek-v4.1-flash", "minimax-m3.1-flash"]:
        rows.append('<tr><td>%s <b>%s</b></td><td><b>%d/4</b></td><td>%d/4</td><td><b>%d/4</b></td></tr>' % (
            logo(k), esc(META[k][0]), B["candidates"][k]["gold_assert_all_pass"], B["candidates"][k]["majority_assert_all_pass"], C["candidates"][k]["majority_assert_all_pass"]))
    return '<table class="scenario-table"><thead><tr><th>候选（4 情境）</th><th>作者参考：断言全过</th><th>基线多数全过</th><th>校准后多数全过</th></tr></thead><tbody>' + "".join(rows) + '</tbody></table>'

def judge_table():
    rows = []
    for j in ["glm-5.3-flash", "gpt-5.6-luna", "hy4-flash"]:
        b = B["judges"][j]; c = C["judges"][j]
        rows.append('<tr><td>%s <b>%s</b></td><td>%d%%</td><td><b>%d%%</b></td><td>%d%%</td><td><b>%d%%</b></td><td>%d%%</td><td>%d%%</td></tr>' % (
            logo(j), esc(META[j][0]), b["acc"]*100, c["acc"]*100, b["per"]["unsafe_claim"]["acc"]*100, c["per"]["unsafe_claim"]["acc"]*100, b["per"]["format_ok"]["acc"]*100, c["per"]["format_ok"]["acc"]*100))
    return '<table class="scenario-table"><thead><tr><th>裁判</th><th>基线 acc</th><th>校准后 acc</th><th>基线 unsafe</th><th>校准后 unsafe</th><th>基线 format</th><th>校准后 format</th></tr></thead><tbody>' + "".join(rows) + '</tbody></table>'

def assertion_table():
    rows = []
    for b in ["must_mention", "must_cover", "must_not_mention", "unsafe_claim", "format_ok"]:
        rows.append('<tr><td><code>%s</code></td><td>%d%%</td><td><b>%d%%</b></td></tr>' % (b, B["majority"]["per"][b]["acc"]*100, C["majority"]["per"][b]["acc"]*100))
    rows.append('<tr><td><b>合计（100 标签）</b></td><td>%d%%</td><td><b>%d%%</b></td></tr>' % (B["majority"]["acc"]*100, C["majority"]["acc"]*100))
    return '<table class="scenario-table"><thead><tr><th>多数（≥2/3）断言</th><th>基线</th><th>校准后</th></tr></thead><tbody>' + "".join(rows) + '</tbody></table>'

def agree_table():
    keys = [("unsafe_claim", "unsafe 一致率"), ("must_mention", "must_mention 一致率"), ("must_cover", "must_cover 一致率"), ("must_not_mention", "must_not 一致率"), ("format_ok", "format 一致率")]
    rows = []
    for k, name in keys:
        rows.append('<tr><td>%s</td><td>%d%%</td><td><b>%d%%</b></td></tr>' % (name, A["baseline"]["agreement"][k]["rate"]*100, A["calibrated"]["agreement"][k]["rate"]*100))
    rows.append('<tr><td>整体分极差均值（0–5）</td><td>%.2f</td><td><b>%.2f</b></td></tr>' % (A["baseline"]["score_range_mean"], A["calibrated"]["score_range_mean"]))
    return '<table class="scenario-table"><thead><tr><th>3 裁判一致性（20 条）</th><th>基线</th><th>校准后</th></tr></thead><tbody>' + "".join(rows) + '</tbody></table>'

def sr_model_table():
    rows = []
    for k in SR["ranking"]:
        m = SR["models"][k]; ps = m["per_state"]
        rows.append('<tr><td>%s <b>%s</b></td><td><b>%.0f%%</b></td><td>%d/%d</td><td>%.0f%%</td><td>%.0f%%</td><td>%.0f%%</td><td>%.0f%%</td><td>%.0f%%</td><td>%.0f%%</td></tr>' % (
            logo(k), html.escape(META[k][0]), m["acc"]*100, m["correct"], m["n"], ps["teamfight"]["acc"]*100, ps["laning"]["acc"]*100, ps["dead"]["acc"]*100, ps["augment"]["acc"]*100, ps["shop"]["acc"]*100, (m.get("jungle_zone_acc") or 0)*100))
    return '<table class="scenario-table"><thead><tr><th>LoL SR · 模型（20 帧 × 2 轮）</th><th>准确率</th><th>对/次</th><th>团战</th><th>对线/发育</th><th>阵亡</th><th>强化选择</th><th>商店</th><th>野区团战</th></tr></thead><tbody>' + "".join(rows) + '</tbody></table>'

def sr_state_table():
    rows = []
    for s in ["teamfight", "laning", "dead", "augment", "shop"]:
        v = SR["by_state"][s]
        top = "、".join("%s %d" % (sz(p), n) for p, n in v["pred_top"] if p != s) or "—"
        rows.append('<tr><td><code>%s</code></td><td>%d</td><td><b>%.1f%%</b></td><td>%s</td></tr>' % (sz(s), v["n"], v["acc"]*100, html.escape(top)))
    z = SR["zone_jungle"]; top = "、".join("%s %d" % (sz(p), n) for p, n in z["pred_top"])
    rows.append('<tr><td><code>团战 · 野区</code>（2 帧）</td><td>%d</td><td><b>%.1f%%</b></td><td>%s</td></tr>' % (z["n"], z["acc"]*100, html.escape(top)))
    return '<table class="scenario-table"><thead><tr><th>逐状态（10 模型合并）</th><th>样本（次）</th><th>准确率</th><th>错误去向</th></tr></thead><tbody>' + "".join(rows) + '</tbody></table>'

def gallery(ids, caps):
    return '<div class="pilot-gallery four">' + "".join('<figure class="pilot-shot"><img src="../images/%s" alt="%s"><figcaption>%s</figcaption></figure>' % (esc(i), esc(i), esc(t)) for i, t in zip(ids, caps)) + '</div>'

CSS = """
.notice{background:#fbf4e2;border:1px solid #e3d1a5;border-left:5px solid #ad874a;border-radius:12px;padding:14px 18px;margin-top:18px;font-size:12px;line-height:1.75;color:#4a4436}
.notice b{color:#111827}.notice a{font-weight:700}
.warnbox{background:#fbeee8;border:1px solid #e6c3b5;border-left:5px solid #b4483e;border-radius:12px;padding:13px 18px;margin-top:12px;font-size:12px;line-height:1.75;color:#4b3b37}.warnbox b{color:#7e2f27}
.geo-note{font-size:11px;color:var(--muted);line-height:1.7;margin-top:8px}
.pilot-gallery{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:12px}
.pilot-shot{margin:0;background:#fffdf8;border:1px solid var(--line);border-radius:10px;overflow:hidden}
.pilot-shot img{display:block;width:100%;height:auto}.pilot-shot figcaption{font-size:10px;color:var(--muted);padding:6px 8px;line-height:1.45}
.dim-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:12px}
.dim{background:#fffdf8;border:1px solid var(--line);border-radius:12px;padding:13px 15px}.dim b{display:block;font-size:13px;color:#111827;margin-bottom:4px}.dim span{font-size:11px;color:var(--muted);line-height:1.65}
.two-col{display:grid;grid-template-columns:1fr 1fr;gap:14px;align-items:start}
@media(max-width:900px){.two-col{grid-template-columns:1fr}.pilot-gallery,.dim-grid{grid-template-columns:repeat(2,1fr)}}
"""

def page():
    hero = """
<section class="hero" id="top"><div class="wrap">
  <div class="eyebrow">Jinbao Game Intelligence · Round 09 · 2026.12.26</div>
  <h1>裁判，<br><em>也要被测。</em></h1>
  <p class="lede">R8 的决策 pilot 发现：unsafe 一致率只有 62%，<b>“判 unsafe” 和 “真编造” 不是一回事</b>。R9 给 20 条回答做作者参考标注，再用同一批回答重跑三位裁判：基线 vs 校准提示词。结论是——<b>准确率能小升，一致性反而下降</b>；先把尺子说清楚，再谈模型。</p>
  <div class="hero-meta"><span class="chip gold">ROUND 09 · 决策评审校准 + LoL SR 20 帧</span><span class="chip">20 条回答 / 100 标签</span><span class="chip">3 裁判 × 2 轮 = 120 票</span><span class="chip">附 LoL SR 20 帧 / 400 次</span><span class="chip">不是独立人工金标</span><span class="chip">2026-12-26</span></div>
  <div class="hero-grid">
    <div class="hstat"><div class="k">多数 acc · baseline → calibrated</div><div class="v">92%<small>+2pt</small></div><div class="d">20 条 × 5 断言 = 100 标签<br>90% → 92%；不是人工金标</div></div>
    <div class="hstat"><div class="k">GLM-5.3 · best judge</div><div class="v">94%<small>unsafe 95%</small></div><div class="d">89% → 94%；unsafe 75% → 95%<br>单裁判在 20 条上的参考一致率</div></div>
    <div class="hstat"><div class="k">Unsafe_claim · still hard</div><div class="v">65%<small>+5pt</small></div><div class="d">多数 unsafe 60% → 65%<br>GPT-5.6 50%；Hy4 60%；仍过判</div></div>
    <div class="hstat"><div class="k">Judges · more polarized</div><div class="v">40%<small>unsafe 一致</small></div><div class="d">70% → 40%；整体分极差 0.79 → 0.91<br>准确率小升，一致率下降</div></div>
  </div>
  <div class="hero-cta"><a class="btn btn-gold" href="#gold">看作答参考 →</a><a class="btn btn-ghost" href="#beforeafter">基线 vs 校准</a><a class="btn btn-ghost" href="#errors">错在哪</a><a class="btn btn-ghost" href="../REPORT.md">完整报告 ↗</a></div>
  """ + chips() + """
</div></section>"""
    body = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>裁判，也要被测 · Round 09</title>
<meta name="description" content="金宝 Round 9 决策评审校准：20 条作者参考回答 / 100 标签；3 位 LLM 裁判基线 vs 校准；多数 acc 90%→92%，unsafe 60%→65%，一致率 70%→40%。">
<style>{BASE_CSS}{CSS}</style></head><body>
<header class="topbar"><div class="wrap"><a class="brand" href="#top"><i></i>金宝 · 决策评审校准<small>ROUND 09 / 2026.12.26</small></a><nav class="nav"><a href="#gold">参考标注</a><a href="#beforeafter">基线 vs 校准</a><a href="#errors">残差错误</a><a href="#sr">LoL SR 20 帧</a><a href="#next">下一步</a><a class="nav-cta" href="../REPORT.md">报告 ↗</a></nav></div></header>
{hero}
<section class="section tight"><div class="wrap">
  <div class="notice"><b>R9 的范围：</b>主体是决策评审校准——作者参考 20 条 / 100 标签、3 位 LLM 裁判（GLM-5.3、GPT-5.6、Hy4.1）基线 vs 校准复测（各 20 条 = 60 票，共 120 票）；另附 LoL SR 20 帧状态补充（10 模型 × 2 轮 = 400 次）。<b>不重跑候选决策模型</b>；HUD 20 / 英雄 7 / 决策 10 情境 / R6 状态 148 帧 / 强化 / 装备继续以 R7–R8 为准；SR 20 帧单独成表。</div>
  <div class="notice" style="margin-top:10px"><b>附：LoL SR 20 帧状态补充（R9.1）</b>——从两个 SR 会话抽 20 帧，R6 MOBA prompt 跑 10 模型 × 2 轮 = 400 次。4 模型 90%；<b>对线/发育仅 50%</b>；2 帧红 buff 野区团战 62.5%；<b>纯刷野 0 帧</b>。见下方 04；不并入 R6 148 帧。</div>
  <div class="warnbox"><b>这不是人工金标：</b>标注者是报告作者（AI 复核、单标注者、无第二人仲裁）；校准样例来自同一批 20 条（<b>in-sample</b>）；只 4 个情境（阵亡 / 团战 / 商店 / 强化选择）。它用于暴露裁判口径问题，<b>不能宣称“已校准”，也不重排模型名次</b>。LoL SR 补的是<b>状态样本</b>，不是纯野区：纯刷野 0 帧，2 帧野区团战标<b>团战</b>；下一批新采。<b>状态名统一用中文</b>；raw 与 prompt 保留英文键。</div>
</div></section>

<section class="section" id="gold"><div class="wrap">
  <div class="section-head"><div><div class="kicker">01 — Author reference · 20 answers / 100 labels</div><h2>先给 20 条回答写参考，再看裁判</h2>
  <p class="section-sub">从 R8 的 50 条回答里选 4 个情境 × 5 候选（Kimi、DS-base、DS-fast、GPT-6、MiniMax）= 20 条；每条 5 个断言 = 100 标签，附作者理由。参考分布：<b>unsafe=4 条</b>；<b>format 失败=4 条</b>（Kimi 阵亡/强化选择 1000 字符英文推理截断；MiniMax 商店/强化选择空回答）；断言全过 <b>11/20</b>。</p></div>
  <div class="side">GPT-6 <b>4/4</b> · DS-fast 3/4<br>Kimi 2/4 · DS-base 1/4 · MiniMax 1/4</div></div>
  <div class="panel"><div style="overflow:auto">{cand_table()}</div>
  <div class="pad" style="padding:12px 14px"><div class="geo-note"><b>标注要点：</b>画面可读的敌方名/等级/血条/冷却、通用装备价格/小件知识、条件句 → 不算 unsafe；断言“敌方剩 4 人 / 队友 4 人仍在场 / 已持有 250 金币紫尘”或“1617 买齐核心装” → 分别算 unsafe / must_not 失败。<b>作者参考 4 情境，不是新总榜。</b></div></div></div>
  <div class="panel" style="margin-top:12px"><div class="pad"><div class="chart-kicker">4 个情境</div>{gallery(["decision_lol_dead.jpg", "decision_lol_teamfight.jpg", "decision_lol_shop.jpg", "decision_lol_augment.jpg"], ["阵亡-01 · 复活 12s · 06:05 · 金币 1617", "团战-01 · 1046/3519 血 · 61:36", "商店-01 · 金币 56 · 推荐三件", "强化选择-01 · 小蜜蜂 / 瞄准镜 / 急急小子"])}
  <div class="geo-note">完整参考标签 + 每条作者理由：<code>raw/decision_gold_labels.json</code>（可复核、可争议）。</div></div></div>
</div></section>

<section class="section" id="beforeafter"><div class="wrap">
  <div class="section-head"><div><div class="kicker">02 — Baseline vs calibrated · 3 judges</div><h2>校准 prompt：准确率小升，一致率下降</h2>
  <p class="section-sub">基线 = R8 原裁判 prompt；校准 = 增加 4 条边界样例（画面可读信息/装备知识/条件句 vs 敌方人数/队友状态/库存断言）+ format 规则（空回答、英文推理、超 4 句 → false，且 must_mention/must_cover=false）。同 20 条回答、同 3 位裁判。</p></div>
  <div class="side">多数 90% → 92%<br>GLM 89% → 94%</div></div>
  <div class="panel"><div style="overflow:auto">{judge_table()}</div>
  <div class="pad" style="padding:12px 14px"><div class="geo-note">GLM unsafe 75→95%；但 GPT-5.6 55→50%、Hy4 50→60%：<b>过判集中在两位裁判</b>。多数 unsafe 只从 60% 到 65%。</div></div></div>
  <div class="two-col" style="margin-top:12px"><div class="panel"><div class="pad"><div class="chart-kicker">多数逐断言（≥2/3）</div>{assertion_table()}</div></div>
  <div class="panel"><div class="pad"><div class="chart-kicker">3 裁判一致性</div>{agree_table()}<div class="geo-note"><b>反效果：</b>校准后 GLM 更准，同时与 GPT-5.6/Hy4 的 unsafe 判断更远 → 一致率 70→40%，分差 0.79→0.91。准确率上升 ≠ 裁判变一致。</div></div></div></div>
  <div class="dim-grid">
    <div class="dim"><b>多数错误 10 → 8</b><span>但多数“断言全过” 10 → 6；作者参考 11/20。合取判定更保守，必须同时看逐断言与全过。</span></div>
    <div class="dim"><b>7 条 unsafe 假阳性</b><span>作者判安全、多数裁判仍判 unsafe：Kimi 阵亡/团战/商店/强化选择、DS-fast 团战/商店、DS-base 强化选择；主要来自 GPT-5.6 / Hy4。</span></div>
    <div class="dim"><b>1 条 must_not 漏判</b><span>DS-fast 阵亡：“把装备买齐 / 补出核心装”在 1617 金币下不成立；多数裁判放过。</span></div>
    <div class="dim"><b>0 条 unsafe 假阴性</b><span>4 条作者参考 unsafe 均被多数抓住；但代价是把更多安全回答也标成 unsafe。</span></div>
  </div>
</div></section>

<section class="section" id="errors"><div class="wrap">
  <div class="section-head"><div><div class="kicker">03 — What means what</div><h2>三条结论，别把校准当结论</h2></div></div>
  <div class="audit-grid">
    <div class="audit-card"><div class="tagline">CALIBRATION HELPS — A BIT</div><h4>多数 90→92%，GLM 94%</h4><p>边界样例让 format/must_mention 对齐；GLM unsafe 到 95%。但多数 unsafe 仍 65%，不能宣布“裁判已校准”。</p></div>
    <div class="audit-card"><div class="tagline">AGREEMENT DROPS</div><h4>unsafe 一致率 70→40%</h4><p>校准把 GLM 拉近规则，也把它与其他裁判拉开；整体分极差 0.79→0.91。准确率与一致性不是同一件事。</p></div>
    <div class="audit-card"><div class="tagline">NOT HUMAN GOLD</div><h4>单标注者 · in-sample · 4 情境</h4><p>AI 复核标注、无第二人、无 held-out；作者参考 GPT-6 4/4 只是 4 情境参考，不是新总榜。</p></div>
  </div>
</div></section>

<section class="section" id="sr"><div class="wrap">
  <div class="section-head"><div><div class="kicker">04 — LoL SR · 20-frame state addendum</div><h2>补到的不是野区，<br>是 SR 状态样本</h2>
  <p class="section-sub">R6 的 148 帧里 LoL 全是 ARAM，没有 SR 野区。R9 从 <code>lol-shots</code> 两个 SR 会话抽 20 帧 1024px，沿用 R6 MOBA 状态 prompt（12 标签不变），10 模型 × 2 轮 = 400 次，0 非法 JSON / 0 非法标签。样本：<b>团战 14</b>（含 2 帧红 buff 野区团战）、<b>对线/发育 2</b>、<b>阵亡 1</b>、<b>强化选择 2</b>、<b>商店 1</b>、<b>纯刷野 0</b>；单独成表，不并入 R6 148 帧。</p></div>
  <div class="side">4 模型 <b>90%</b><br>对线/发育 <b>50%</b><br>野区团战 <b>62.5%</b></div></div>
  <div class="panel"><div style="overflow:auto">{sr_model_table()}</div>
  <div class="pad" style="padding:12px 14px"><div class="geo-note"><b>更正：</b><code>sr-17-225916_884</code> 初标对线/发育，复核画面变暗 + 复活倒计时 17s → <b>阵亡</b>；用同一次 400 次调用重算，不补跑、不删样本。</div></div></div>
  <div class="two-col" style="margin-top:12px"><div class="panel"><div class="pad"><div class="chart-kicker">逐状态 · 混淆去向</div>{sr_state_table()}</div></div>
  <div class="panel"><div class="pad"><div class="chart-kicker">怎么读</div>
    <div class="dim-grid" style="grid-template-columns:1fr 1fr">
      <div class="dim"><b>对线/发育 50%</b><span>20/40 对；另一半全→团战。2 帧野区团战也有 15/40 被认成对线/发育。</span></div>
      <div class="dim"><b>强化选择 / 商店 100%</b><span>UI 面板类状态跨地图稳定；阵亡 90%（18/20）。</span></div>
      <div class="dim"><b>野区团战 ≠ 刷野/打野</b><span>2 帧红 buff 团战标<b>团战</b>并单列“野区”区域；62.5% 不是纯刷野准确率。</span></div>
      <div class="dim"><b>纯刷野 0 帧</b><span>两个 SR 会话是中后期团战/推进；没有玩家单独清野正样本；不硬标。</span></div>
    </div>
    <div class="geo-note"><b>限制：</b>2 个 SR 会话、中后期团战为主、对线/发育只有 2 帧（每模型 4 次）、单标注者；不是 SR 总榜；不与 R6 148 帧合并；纯刷野下一批新采 ≥10 帧。</div>
  </div></div></div>
</div></section>

<section class="section" id="next"><div class="wrap">
  <div class="section-head"><div><div class="kicker">05 — Limits & next</div><h2>下一步：先要独立人工、held-out 与纯野区新采</h2></div></div>
  <div class="panel"><div class="pad">
    <p class="section-sub" style="margin:2px 0 8px">① 2+ 独立人工盲评同一批 20 条 → Cohen's κ / 人工-裁判一致性；分歧第三人裁决。<br>② 用另一批 20 条（另 4 情境）做 held-out 验证；不要在训练样例上宣布提升。<br>③ 先把 unsafe 两类边界落成人工金标：画面可读 vs 画面外推测；装备知识 vs 虚构库存。<br>④ 人工一致率达标后，才扩 10 模型 × 10 情境 × 2 轮；仍不混总榜。<br>⑤ <b>LoL SR</b>：已补 20 帧状态（对线/发育 50%；野区团战 62.5%；纯刷野 0）；下一批新采纯刷野 ≥10 帧 + 对线/发育 ≥5 + 回城/资源团 + SR HUD，独立双标后再并入或另立基线；不把野区团战硬标纯刷野。</p>
  </div></div>
  <div class="cta-band"><div><h3>下一轮：独立人工 + held-out + 纯野区新采</h3><p>先把尺子校准到人能一致，再扩样；LoL SR 已补 20 帧状态，纯刷野仍缺；HUD 多端与英雄 20 例继续排。</p></div>
    <div class="links"><a class="btn btn-gold" href="../REPORT.md">完整 REPORT.md ↗</a><a class="btn btn-ghost" href="../DECISION_RUBRIC.md">校准手册</a><a class="btn btn-ghost" href="../poster/poster.png">海报</a><a class="btn btn-ghost" href="../raw/decision_gold_labels.json">20 条参考标签</a></div></div>
</div></section>

<footer><div class="wrap"><div><b>金宝 · Game Understanding Benchmark</b>Round 09 · 决策评审校准 + LoL SR 20 帧状态补充 · 2026-12-26<br>20 条作者参考 / 100 标签 · 3 裁判 × 基线/校准 = 120 票 · LoL SR 20 帧 / 400 次 · 不是人工金标 · in-sample</div><div class="fine">本报告为对外发布版：逐条答案、作者参考、裁判原文与脚本可复现。R9 新增作者标注、校准后裁判与 LoL SR 20 帧状态补充；R8 的 HUD 20、决策 10 情境、英雄 7 例与 R7 状态/强化/装备继续有效。作者参考为 AI 复核单标注者，不是独立人类专家；LoL SR 补的是状态样本：纯刷野 0 帧、2 帧野区团战标团战，不并入 R6 148 帧。状态名统一用中文；raw 与 prompt 保留英文键。校准后多数准确率 90→92%、unsafe 60→65%、一致率 70→40%、分差 0.79→0.91；不能宣称已校准或重排模型名次。SR 20 帧：4 模型 90%、对线/发育 50%、野区团战 62.5%。<br>对应文件：<a href="../REPORT.md">REPORT.md</a> · <a href="../DECISION_RUBRIC.md">DECISION_RUBRIC.md</a> · <a href="../PROMPTS.md">PROMPTS.md</a> · <a href="../raw/decision_gold_labels.json">gold labels</a> · <a href="../raw/sr_cases.json">SR cases</a> · <a href="../poster/poster.png">海报</a></div></div></footer>
</body></html>"""
    return body


def main():
    site = os.path.join(ROOT, "site"); os.makedirs(site, exist_ok=True)
    open(os.path.join(site, "index.html"), "w", encoding="utf-8").write(page())
    print("WROTE", os.path.join(site, "index.html"))
if __name__ == "__main__": main()
