#!/usr/bin/env python3
# Build the all-rounds overview page for GitHub Pages (/overview/).
import html, os

OUT = r"D:\work\DSH\.tmp\jinbao-overview\docs\overview\index.html"
CSS_SRC = r"D:\work\DSH\.tmp\jinbao-overview\docs\benchmarks\round9-decision-calibration-2026-12-26\source\site.css"
BASE = "../benchmarks/round9-decision-calibration-2026-12-26"
R6 = "../benchmarks/round6-state-v2-2026-12-26"
R7 = "../benchmarks/round7-multi-scenario-2026-12-26"
R8 = "../benchmarks/round8-sample-expansion-2026-12-26"
R9 = "../benchmarks/round9-decision-calibration-2026-12-26"
CS = "../case-study/"
LB = "../leaderboard/"
REPO = "https://github.com/YuanCao1996/dsh-game-jinbao/blob/main"
MODELS = [
    ("kimi-k3.2-flash", "Kimi K3.2 Flash", "kimi", "#111827"),
    ("qwen3.8-flash", "Qwen3.8 Flash", "qwen", "#6757e8"),
    ("mimo-v2.6-flash", "MiMo V2.6 Flash", "xiaomi", "#ff6900"),
    ("glm-5.3-flash", "GLM-5.3 Flash", "glm", "#2f5cff"),
    ("gpt-6-luna", "GPT-6 Luna", "openai", "#10a37f"),
    ("deepseek-v4.1-flash-fast", "DeepSeek V4.1 Flash Fast", "deepseek", "#4d6bfe"),
    ("deepseek-v4.1-flash", "DeepSeek V4.1 Flash", "deepseek", "#4d6bfe"),
    ("minimax-m3.1-flash", "MiniMax M3.1 Flash", "minimax", "#e84a5f"),
    ("gpt-5.6-luna", "GPT-5.6 Luna", "openai", "#64748b"),
    ("hy4-flash", "Hy4.1 Flash", "hy4", "#0052d9"),
]
META = {m[0]: m for m in MODELS}
def esc(v): return html.escape(str(v), quote=True)
def logo(k, size=22):
    _, _, slug, color = META[k]
    return f'<span class="model-logo" style="width:{size}px;height:{size}px;background:{color}"><img src="{R9}/logos/{slug}.svg?v=2" alt=""></span>'
def model_chips():
    return '<div class="model-chip-row">' + "".join(f'<span class="model-chip">{logo(k)}<span>{esc(name)}</span></span>' for k, name, _, _ in MODELS) + '</div>'

BASE_CSS = open(CSS_SRC, encoding="utf-8").read()
EXTRA = """
.notice{background:#fbf4e2;border:1px solid #e3d1a5;border-left:5px solid #ad874a;border-radius:12px;padding:14px 18px;margin-top:18px;font-size:12px;line-height:1.75;color:#4a4436}
.notice b{color:#111827}.notice a{font-weight:700;color:#8b6630}
.warnbox{background:#fbeee8;border:1px solid #e6c3b5;border-left:5px solid #b4483e;border-radius:12px;padding:13px 18px;margin-top:12px;font-size:12px;line-height:1.75;color:#4b3b37}.warnbox b{color:#7e2f27}
.geo-note{font-size:11px;color:var(--muted);line-height:1.7;margin-top:8px}.geo-note a{color:#8b6630;font-weight:700;text-decoration:none}
.pilot-gallery{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:12px}
.pilot-shot{margin:0;background:#fffdf8;border:1px solid var(--line);border-radius:10px;overflow:hidden}
.pilot-shot img{display:block;width:100%;height:auto}.pilot-shot figcaption{font-size:10px;color:var(--muted);padding:6px 8px;line-height:1.45}
.audit-card p a{color:#8b6630;font-weight:700;text-decoration:none}
.tl{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:14px}
.tl-card{position:relative;background:#fffdf8;border:1px solid var(--line);border-radius:16px;padding:16px 16px 14px;display:flex;flex-direction:column;min-height:290px;overflow:hidden}
.tl-card.latest{background:linear-gradient(160deg,#fffdf5 0%,#fbf3df 100%);border-color:#d8bc84;box-shadow:0 10px 28px rgba(173,135,74,.13)}
.tl-card .year{font-family:"JetBrains Mono",Consolas,monospace;font-size:10px;letter-spacing:.12em;color:#9a7b45;text-transform:uppercase}
.tl-card .big{font-family:"Noto Serif SC","Songti SC",serif;font-size:28px;font-weight:900;color:#111827;line-height:1.1;margin:4px 0 2px}
.tl-card .ttl{font-size:14px;font-weight:800;color:#111827;margin-bottom:5px}
.tl-card .desc{font-size:11px;line-height:1.7;color:#525b69;margin:0 0 10px}
.tl-card .desc b{color:#1d2430}
.tl-card .tags{display:flex;flex-wrap:wrap;gap:5px;margin-top:auto}
.tl-card .tagx{font-size:9px;padding:2px 7px;border-radius:20px;background:#f2ecdf;border:1px solid #e4d9c5;color:#7d6d4f;font-weight:700}
.tl-card .tagx.ok{background:#eaf5ee;border-color:#c8e1d0;color:#2e6b47}.tl-card .tagx.bad{background:#f8ece8;border-color:#e9cabf;color:#9a4137}.tl-card .tagx.new{background:#e8edfb;border-color:#c8d2f2;color:#3453a0}}
.tl-card .links{display:flex;gap:9px;flex-wrap:wrap;margin-top:10px;padding-top:10px;border-top:1px dashed #e5dccb;font-size:10px;font-weight:700}
.tl-card .links a{color:#8b6630;text-decoration:none}.tl-card .links a:hover{text-decoration:underline}
.tl-card .num{position:absolute;right:12px;top:8px;font-family:"Noto Serif SC",serif;font-size:64px;font-weight:900;color:rgba(216,188,132,.18);line-height:1}
.valid-table td:first-child{white-space:nowrap;font-weight:800;color:#111827}
.valid-table .src{font-size:10px;white-space:nowrap}
.valid-table .src a{color:#8b6630;font-weight:700;text-decoration:none}.valid-table .src a:hover{text-decoration:underline}
.pill{display:inline-block;font-size:9px;font-weight:800;padding:2px 8px;border-radius:20px;white-space:nowrap}
.pill.green{background:#eaf5ee;color:#2e6b47;border:1px solid #c8e1d0}.pill.blue{background:#e8edfb;color:#3453a0;border:1px solid #c8d2f2}.pill.gray{background:#f1efe9;color:#706a60;border:1px solid #e3ded4}.pill.red{background:#f8ece8;color:#9a4137;border:1px solid #e9cabf}.pill.gold{background:#f6edd9;color:#7d5b1e;border:1px solid #e3d1a5}
.audit-grid.three{grid-template-columns:repeat(3,1fr)}
.audit-card{background:#fffdf8;border:1px solid var(--line);border-radius:14px;padding:15px 17px}
.audit-card h4{font-size:15px;color:#111827;margin:3px 0 5px}.audit-card p{font-size:11px;line-height:1.7;color:#525b69;margin:0}
.audit-card .tagline{font-family:"JetBrains Mono",Consolas,monospace;font-size:8.5px;letter-spacing:.1em;color:#9a7b45;text-transform:uppercase}
.audit-card a{color:#8b6630;font-weight:700;text-decoration:none}
.early{display:grid;grid-template-columns:repeat(5,1fr);gap:9px;margin-top:12px}
.early .e{background:#fffdf8;border:1px solid var(--line);border-radius:11px;padding:10px 11px}
.early .e .n{font-family:"JetBrains Mono",Consolas,monospace;font-size:9px;color:#9a7b45;letter-spacing:.08em}.early .e b{display:block;font-size:12px;color:#111827;margin:2px 0}.early .e span{font-size:10px;line-height:1.5;color:#6b7280;display:block}.early .e a{font-size:10px;color:#8b6630;font-weight:700;text-decoration:none}
.dash{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:12px}
.dash .d{background:linear-gradient(160deg,#101b2e,#0c1524);border:1px solid rgba(216,188,132,.28);border-radius:13px;padding:13px 14px;color:#f7f1e5}
.dash .d .r{font-family:"JetBrains Mono",Consolas,monospace;font-size:8.5px;letter-spacing:.1em;color:#d8bc84}.dash .d h4{margin:2px 0 3px;font-size:14px;color:#fff8ea}.dash .d p{font-size:10px;line-height:1.55;color:#aeb9c8;margin:0 0 7px}.dash .d a{font-size:10px;color:#e9d5a7;font-weight:700;margin-right:9px;text-decoration:none}.dash .d a:hover{text-decoration:underline}
.corr{width:100%;border-collapse:collapse;font-size:11px;margin-top:10px}
.corr th{text-align:left;font-size:10px;color:#8a7a5e;border-bottom:1px solid #e6ddce;padding:6px 8px;white-space:nowrap}
.corr td{padding:8px;border-bottom:1px solid #f0eade;vertical-align:top;line-height:1.6;color:#4a5260}
.corr td b{color:#111827}.corr a{color:#8b6630;font-weight:700;text-decoration:none}
.corr tr:last-child td{border-bottom:none}
.small-src{font-size:10px;color:#8a8377;line-height:1.6;margin-top:6px}
.caseband{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:12px}
.cg{display:block;text-decoration:none;background:#fffdf8;border:1px solid var(--line);border-radius:13px;padding:13px 14px;transition:box-shadow .18s,border-color .18s;min-width:0}
.cg:hover{border-color:#d8bc84;box-shadow:0 7px 22px rgba(40,35,25,.1)}
.cg .t{font-family:"JetBrains Mono",Consolas,monospace;font-size:8.5px;letter-spacing:.1em;color:#9a7b45;text-transform:uppercase}
.cg h4{font-size:14px;color:#111827;margin:2px 0 4px}.cg h4 em{font-style:normal;color:#8b6630;font-family:"Noto Serif SC",serif;font-weight:900;font-size:19px;margin-left:4px}
.cg p{font-size:10.5px;line-height:1.65;color:#5d6674;margin:0}
.cg p b{color:#2f3742}
.case-cta{display:flex;align-items:center;justify-content:space-between;gap:20px;background:linear-gradient(160deg,#101b2e,#0c1524);border:1px solid rgba(216,188,132,.3);border-radius:14px;padding:14px 18px;margin-top:12px}
.case-cta h4{font-family:"Noto Serif SC",serif;font-size:17px;color:#fff8ea;margin:0 0 2px}.case-cta p{font-size:11px;line-height:1.6;color:#aeb9c8;margin:0}.case-cta .btn{flex:0 0 auto}
@media(max-width:900px){.caseband{grid-template-columns:repeat(2,1fr)}.case-cta{flex-direction:column;align-items:flex-start}}
@media(max-width:1100px){.tl{grid-template-columns:repeat(2,1fr)}.dash{grid-template-columns:repeat(2,1fr)}.early{grid-template-columns:repeat(3,1fr)}}
@media(max-width:700px){.tl{grid-template-columns:1fr}.dash{grid-template-columns:1fr}.early{grid-template-columns:1fr 1fr}.audit-grid.three{grid-template-columns:1fr}.hero-grid{grid-template-columns:1fr 1fr}.pilot-gallery{grid-template-columns:repeat(2,1fr)}}
"""
def pills(text, cls): return f'<span class="pill {cls}">{text}</span>'

def timeline():
    cards = [
        ("06", "12-26", "状态 v2 首版", "首版 149 帧状态（1024px 轻量模糊）、强化 5 模型 pilot；发现重复选人帧 <code>lol_cs05 = lol_cs02</code>。", ["已归档", "被 R7 修正"], "bad", [("看板", f"{R6}/site/index.html"), ("报告", f"{R6}/REPORT.md"), ("海报", f"{R6}/poster/poster.png")]),
        ("07", "12-26", "多场景扩展", "修正状态基线 <b>148 帧 / 2,960 次</b>；强化 <b>10×2 / 2,360 次</b>；装备 / HUD / 英雄 / 决策 pilot；<b>2026-12-26 标签更正后</b>刷野/打野 5 帧、pooled 68.0%（小样本）。", ["状态 / 强化 / 装备现行", "基线"], "ok", [("看板", f"{R7}/site/index.html"), ("报告", f"{R7}/REPORT.md"), ("海报", f"{R7}/poster/poster.png")]),
        ("08", "12-26", "把 pilot 变样本", "HUD <b>20 例</b>固定 schema（400 次）；决策 <b>10 情境 × 5 候选 × 3 裁判</b>（150 票）；英雄 <b>7 例 / 49 称号</b>（140 次）；暴露裁判 unsafe 一致率仅 62%。", ["HUD / 决策 / 英雄现行", "扩样"], "ok", [("看板", f"{R8}/site/index.html"), ("报告", f"{R8}/REPORT.md"), ("海报", f"{R8}/poster/poster.png")]),
        ("09", "12-26", "校准尺子 + SR 状态", "决策 <b>20 条作者参考 / 100 标签</b>；3 裁判基线 vs 校准 120 票（多数 90→92%、unsafe 60→65%、一致率 70→40%）；附 <b>LoL SR 20 帧</b>状态（对线/发育 50%、纯刷野 0）。", ["最新", "只校准 / 补 SR", "不重排"], "new", [("看板", f"{R9}/site/index.html"), ("报告", f"{R9}/REPORT.md"), ("海报", f"{R9}/poster/poster.png")]),
    ]
    out = []
    for n, date, ttl, desc, tags, cls, links in cards:
        tagcls = {"bad": "bad", "ok": "ok", "new": "new"}[cls]
        taghtml = "".join(f'<span class="tagx {tagcls if i==0 else ""}">{esc(t)}</span>' for i, t in enumerate(tags))
        linkhtml = "".join(f'<a href="{href}">{esc(label)} ↗</a>' for label, href in links)
        out.append(f'''<div class="tl-card {('latest' if n=='09' else '')}"><div class="num">{n}</div><div class="year">ROUND {n} · {date}</div><div class="big">R{n}</div><div class="ttl">{ttl}</div><p class="desc">{desc}</p><div class="tags">{taghtml}</div><div class="links">{linkhtml}</div></div>''')
    return '<div class="tl">' + "".join(out) + '</div>'

def valid_rows():
    rows = [
        ("状态识别", "R7 · 148 帧 / 2,960 次", "Kimi <b>91.9%</b> 第一；GPT-6 90.2%；刷野/打野 pooled <b>68.0%</b>（5 帧小样本）；LoL PC 为 ARAM，无 SR 野区。", f"{R7}/site/index.html", "现行基线", "green"),
        ("HUD 读数", "R8 · 20 例 × 10 × 2 / 400 次", "GPT-6 <b>98.8%</b>（38/40）；Kimi 91.9%；固定 schema 后 9/10 模型 40/40 合规；kda.d 79.8% 最弱。", f"{R8}/site/index.html", "现行", "green"),
        ("强化符文", "R7 · 118 例 × 10 × 2 / 2,360 次", "DS-fast <b>98.9%</b>；DS-base 98.5%；Kimi 90.0%（20/236 非法 JSON，exact 86.9%）。", f"{R7}/site/index.html", "现行", "green"),
        ("装备识别", "R7 · 5 例 pilot", "4 模型 100%；hover 60/60；仅有 LoL 商店，无 WZ / LOLM。", f"{R7}/REPORT.md", "pilot", "blue"),
        ("决策建议", "R8 · 10 情境 × 5 × 3；R9 校准 20 条 / 100 标签", "R8：GPT-6 rubric <b>3.97</b> 最高；R9：多数 acc 90→92%、unsafe 60→65%、一致率 <b>70→40%</b>；<b>不重排模型</b>；AI 单标注不是人工金标。", f"{R9}/site/index.html", "pilot + 校准", "blue"),
        ("英雄识别", "R8 · 7 例 / 49 称号 × 10 × 2 / 140 次", "Kimi <b>100%</b>（13/14 全对）；MiniMax 28.6%；素材上限，缺王者英雄。", f"{R8}/site/index.html", "现行", "green"),
        ("LoL SR 状态", "R9 附 · 20 帧 × 10 × 2 / 400 次", "GLM / Hy4 / MiMo / Qwen <b>90.0%</b>；团战 88.2%；<b>对线/发育 50.0%</b>；2 帧野区团战 62.5%；<b>纯刷野 0</b>。", f"{R9}/site/index.html#sr", "补充集 · 不并 R6", "gold"),
        ("模式 / 赛季 / 聊天 / 多帧", "未跑", "只有设计；没有模型分数；不拿单帧状态冒充。", f"{R8}/SCENARIOS.md", "待做", "gray"),
    ]
    out = []
    for name, scope, result, href, status, cls in rows:
        out.append(f'<tr><td>{name}</td><td>{scope}</td><td>{result}</td><td class="src"><a href="{href}">看详情 ↗</a></td><td>{pills(status, cls)}</td></tr>')
    return '<table class="scenario-table valid-table"><thead><tr><th>能力域</th><th>当前有效口径</th><th>关键数字</th><th>入口</th><th>状态</th></tr></thead><tbody>' + "".join(out) + '</tbody></table>'

def caseband():
    items = [
        ("State · R7 修正", "状态", "148", "148 帧 × 10 模型 × 2 轮；已去重 R6 重复帧；可筛状态/端/错题；逐图原图 + 两轮预测。", f"{CS}#state"),
        ("强化选择 · R7", "强化", "118", "118 例 × 10 × 2；原始三选一图已补入公开仓库；按部分分/命中看读漏。", f"{CS}#augment"),
        ("Equipment · R7", "装备", "5", "5 例（rec3 2 + hover 3）；商店原图 + 10 模型两轮输出。", f"{CS}#equipp"),
        ("HUD · R8", "HUD", "20", "20 例 × 10 × 2；8 字段命中；点开看每个模型错在 kda.d / score / level 哪一项。", f"{CS}#hud"),
        ("Hero · R8", "英雄", "7", "7 例 / 49 称号；称号、别名、多输出、非法 JSON 都在逐例里。", f"{CS}#hero"),
        ("Decision · R8 + R9", "决策", "50", "10 情境 × 5 候选回答 + 150 裁判票；R9 4 情景 20 条叠加作者参考 + 校准前后。", f"{CS}#decision"),
        ("LoL SR · R9", "SR 状态", "20", "20 帧 × 10 × 2；纯刷野 0；2 帧野区团战单列；对线/发育仅 50%。", f"{CS}#sr"),
        ("R4 / R6 完整旧页", "旧页", "2", "R4 147 张 + R6 149 张首版完整逐图页；R6 含重复帧，仅作归档。", f"{CS}#legacy"),
    ]
    return '<div class="caseband">' + "".join(f'<a class="cg" href="{href}"><div class="t">{t}</div><h4>{n}<em>{cnt}</em></h4><p>{desc}</p></a>' for t, n, cnt, desc, href in items) + '</div>'

def corrections():
    rows = [
        ("R6 → R7", "<b>重复帧</b>", "<code>lol_cs05 = lol_cs02</code>（同源 shot-215504）；R7 移除后重算 <b>148 帧</b>（R6 首版 149 帧数字保留为历史）。", f"{R7}/REPORT.md", "R6 归档已加更正说明"),
        ("R7 → R8", "<b>等级误读</b>", "<code>dec-dead-01</code> 曾把顶部 CS 10 写成“等级 10”；阵亡时等级不可见。R8 改为不提供等级，R7 归档加更正。", f"{R8}/REPORT.md", "R7 主结果不受影响"),
        ("R8 内部", "<b>HUD 重标</b>", "曾把 <code>dd01/dd02</code> 误标，后删除并换用 <code>au02/au03</code>；最终 HUD 20 例为修正版。", f"{R8}/REPORT.md", "最终 20 例已重算"),
        ("R9 内部", "<b>SR 帧重标</b>", "<code>sr-17-225916_884</code> 初标对线/发育，复核画面变暗 + 复活 17s → <b>阵亡</b>；同次 400 次调用重算。", f"{R9}/REPORT.md", "不补跑、不删样本"),
    ]
    return '<table class="corr"><thead><tr><th>轮次</th><th>更正</th><th>发生了什么</th><th>影响 / 处理</th><th>留痕</th></tr></thead><tbody>' + "".join(f'<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td><td>{e}</td><td><a href="{d}">查看 ↗</a></td></tr>' for a, b, c, d, e in rows) + '</tbody></table>'

def early():
    cards = [
        ("R01 · 12-19", "LoL 首轮", "34 帧首轮 + 阵亡/加载提示词探针。", None),
        ("R02 · 12-20", "隐私补丁复测", "四游戏 31 帧，隐私补丁后重测。", None),
        ("R03 · 12-20", "四游戏五端", "147 帧细粒度状态；金铲铲 App；R3 摘要见 R4 raw。", f"../benchmarks/round4-flash-luna-2026-12-25/raw/r3-reference-summary.json"),
        ("R04 · 12-25", "Flash + Luna", "10 模型画面状态理解；游戏理解评测主档案起点。", f"../benchmarks/round4-flash-luna-2026-12-25/README.md"),
        ("R05 · 12-25", "Prompt × ROI A/B", "checklist × ROI 裁剪；5 模型补充实验。", f"../benchmarks/round5-roi-prompt-2026-12-25/README.md"),
    ]
    out = []
    for n, t, d, href in cards:
        link = f'<a href="{href}">查看 ↗</a>' if href else '<span>仅索引</span>'
        out.append(f'<div class="e"><div class="n">{n}</div><b>{t}</b><span>{d}</span>{link}</div>')
    return '<div class="early">' + "".join(out) + '</div>'

def dashboards():
    cards = [
        ("R06", "状态 v2 首版", "149 帧首版；含 1 张重复帧；已被 R7 修正。", f"{R6}/site/index.html", f"{R6}/REPORT.md"),
        ("R07", "多场景扩展", "状态 148 帧 / 强化 10×2 / 装备·HUD·英雄·决策 pilot。", f"{R7}/site/index.html", f"{R7}/REPORT.md"),
        ("R08", "样本扩展", "HUD 20 / 决策 10 情境 / 英雄 7；决策裁判暴露 unsafe 一致率 62%。", f"{R8}/site/index.html", f"{R8}/REPORT.md"),
        ("R09", "决策评审校准 + SR 20", "20 条作者参考 / 100 标签；基线 vs 校准；LoL SR 20 帧状态。", f"{R9}/site/index.html", f"{R9}/REPORT.md"),
    ]
    return '<div class="dash">' + "".join(f'<div class="d"><div class="r">{r} · DASHBOARD</div><h4>{t}</h4><p>{d}</p><a href="{s}">看板 ↗</a><a href="{rep}">报告 ↗</a></div>' for r, t, d, s, rep in cards) + '</div>'

def page():
    hero = f"""
<section class="hero" id="top"><div class="wrap">
  <div class="eyebrow">JINBAO GAME INTELLIGENCE · ALL ROUNDS · 2026.12.26</div>
  <h1>四轮，<br><em>一张地图。</em></h1>
  <p class="lede">Round 6 → Round 9，从 149 帧状态首版到 20 条决策评审校准：每轮做了什么、什么数字还有效、什么被修正。<b>不是总分榜</b>——按能力域读，才不会被不同题目混在一起。</p>
  <div class="hero-meta"><span class="chip gold">ALL ROUNDS · R6 → R9 主档案</span><span class="chip">R1–R5 早期归档</span><span class="chip">latest: Round 09</span><span class="chip">328 个 Case Study 逐例</span><span class="chip">0 跨任务总分</span><span class="chip">更新 2026-12-26</span></div>
  <div class="hero-grid">
    <div class="hstat"><div class="k">ROUNDS · 主档案</div><div class="v">04<small>R6–R9</small></div><div class="d">4 轮完整包：报告 / 看板 / 海报 / 原始数据<br>R1–R5 早期轮次在下方索引</div></div>
    <div class="hstat"><div class="k">STATE BASELINE · 现行</div><div class="v">148<small>帧</small></div><div class="d">2,960 次；R7 修正版<br>R6 首版 149 帧已归档</div></div>
    <div class="hstat"><div class="k">CAPABILITY · 已跑 / 待做</div><div class="v">06<small>/ 10</small></div><div class="d">状态 · HUD · 强化 · 装备 · 决策 · 英雄<br>模式 / 赛季 / 聊天 / 多帧待做</div></div>
    <div class="hstat"><div class="k">CORRECTIONS · 公开留痕</div><div class="v">04<small>条</small></div><div class="d">重复帧 · level 误读 · HUD 重标 · SR 重标<br>不藏旧数字；被替代的标灰</div></div>
  </div>
  <div class="hero-cta"><a class="btn btn-gold" href="{LB}">🏆 分能力域榜单 →</a><a class="btn btn-ghost" href="#timeline">看四轮时间线</a><a class="btn btn-ghost" href="{CS}">Case Study 328 例 ↗</a><a class="btn btn-ghost" href="#valid">现在什么还有效</a><a class="btn btn-ghost" href="#corrections">更正记录</a><a class="btn btn-ghost" href="{R9}/site/index.html">R9 最新看板 ↗</a></div>
  {model_chips()}
  <div class="hero-meta" style="margin-top:10px"><span class="chip">统一模型池：8 Flash + GPT-6 / GPT-5.6 Luna（10 个）</span><span class="chip">R9 另含 3 位 LLM 裁判</span><span class="chip">R5 为 5 模型补充实验</span></div>
</div></section>"""
    body = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>全部轮次总览 · Round 06–09 · 金宝游戏理解评测</title>
<meta name="description" content="金宝游戏理解评测全部轮次总览：Round 6–9 时间线、各能力域当前有效结论、公开更正记录、所有看板与报告入口。不是统一总分榜。">
<style>{BASE_CSS}{EXTRA}</style></head><body>
<header class="topbar"><div class="wrap"><a class="brand" href="#top"><i></i>金宝 · 评测总览<small>ALL ROUNDS / R6–R9</small></a><nav class="nav"><a href="#timeline">时间线</a><a href="#cases">案例库</a><a href="#valid">有效结果</a><a href="#corrections">更正记录</a><a href="#early">早期轮次</a><a href="#dashboards">全部看板</a><a href="{LB}">分榜总览</a><a class="nav-cta" href="{CS}">Case Study ↗</a></nav></div></header>
{hero}
<section class="section tight"><div class="wrap">
  <div class="notice"><b>这是总览页，不是新榜单。</b>每轮的任务、样本、模型组合不同：不合成跨任务总分；R9 只校准裁判，不重排模型名次；作者参考是 <b>AI 单标注、in-sample、4 情境</b>，不是独立人工金标；LoL SR 只补了 20 帧状态，<b>纯刷野 0</b>。<b>状态名统一用中文</b>（raw 与 prompt 保留英文键）。<b>R9 仍为最新一页</b>；每轮看板独立保留，点卡片直达。想看各能力域第一名 → <a href="{LB}"><b>分能力域榜单总览</b></a>（同样不合成总分）。</div>
  <div class="warnbox"><b>读法：</b>先看下方「现在什么还有效」按能力域取最新口径 → 需要核对数字/边界时点进对应轮次 → 想逐例看“错在哪”进 <a href="{CS}">Case Study 案例库（328 个逐例）</a> → 旧轮数字如果被替代（R6 149 帧、R7 4 情境决策、R7 HUD 3 seed 等）只作历史，不拿来拼总榜。</div>
</div></section>

<section class="section" id="timeline"><div class="wrap">
  <div class="section-head"><div><div class="kicker">01 — Timeline · R6 → R9</div><h2>四轮做了什么，谁替代了谁</h2>
  <p class="section-sub">R6 是状态 v2 首版（含重复帧）；R7 修正并扩多场景；R8 把 HUD / 决策 / 英雄 pilot 变成样本；R9 校准决策裁判，并补 LoL SR 20 帧状态。每张卡片都可直达该轮看板与报告。</p></div>
  <div class="side">R6 修正 → R7 基线<br>R8 扩样 → R9 校准</div></div>
  {timeline()}
  <div class="geo-note" style="margin-top:10px">注：R6 的 149 帧首版只作历史归档；R7 的 148 帧是状态主基线。R9 的 SR 20 帧是独立补充集，不并入 148 帧。</div>
</div></section>

<section class="section" id="cases"><div class="wrap">
  <div class="section-head"><div><div class="kicker">02 — Case Study hub · 328 cases</div><h2>逐例看：错在哪，怎么错</h2>
  <p class="section-sub">总览只给“现在什么还有效”；要核对一条回答、一张图、一个字段，进 <a href="{CS}" style="color:#8b6630;font-weight:700">Case Study 案例库</a>。328 个逐例：原图、真值、10 模型 × 2 轮输出、决策 50 回答 + 210 裁判票；按任务筛选、按难度排序、点开即看。R7 状态 148 修正版已重建；R7 强化 118 张原图也补进了公开仓库。</p></div>
  <div class="side">328 个逐例 · 7 个任务<br>R4/R6 完整旧页直达</div></div>
  {caseband()}
  <div class="case-cta"><div><h4>把错题，摊开看。</h4><p>R7 状态 148 修正版 · R7 强化 118 / 装备 5 · R8 HUD 20 / 英雄 7 / 决策 10 · R9 决策校准 20 + SR 20；点卡片展开两轮预测。</p></div><a class="btn btn-gold" href="{CS}">进入 Case Study 案例库 →</a></div>
</div></section>

<section class="section" id="valid"><div class="wrap">
  <div class="section-head"><div><div class="kicker">03 — Latest valid by capability</div><h2>现在什么还有效</h2>
  <p class="section-sub">一张表取“当前最新有效口径”：状态 / 强化 / 装备 → R7；HUD / 英雄 → R8；决策 → R8 pilot + R9 校准；LoL SR 状态 → R9 附。没有“跨任务总分”。</p></div>
  <div class="side">按能力域读<br>不拼总分榜</div></div>
  <div class="panel"><div style="overflow:auto">{valid_rows()}</div>
  <div class="pad" style="padding:12px 14px"><div class="geo-note"><b>灰色“待做”不进结果表：</b>模式 / 赛季 / 聊天 / 多帧仍只有设计；不拿单帧状态冒充。所有数字只适用于对应轮次、样本和 prompt。</div></div></div>
</div></section>

<section class="section" id="corrections"><div class="wrap">
  <div class="section-head"><div><div class="kicker">04 — Corrections & retractions</div><h2>被修正过的数字，不藏</h2>
  <p class="section-sub">评测会出错：重复帧、误读等级、误标 HUD 帧、误标 SR 帧。每一条都在对应归档留痕；主口径用修正后的数字，旧数字只作历史。</p></div></div>
  <div class="panel"><div class="pad" style="overflow:auto">{corrections()}</div></div>
</div></section>

<section class="section" id="not"><div class="wrap">
  <div class="section-head"><div><div class="kicker">05 — How not to read this</div><h2>三件不要混着读的事</h2></div></div>
  <div class="audit-grid three">
    <div class="audit-card"><div class="tagline">NOT A LEADERBOARD</div><h4>没有跨任务总分</h4><p>状态、强化、HUD、英雄、决策是不同任务；虽然大多用同一 10 模型池，样本量与题型不同。<b>不合成一个“最强模型”总榜</b>，R9 也不重排。</p></div>
    <div class="audit-card"><div class="tagline">USE THE LATEST, NOT THE LOUDEST</div><h4>旧轮只作历史</h4><p>R6 149 帧 / Kimi 91.3% 已被 R7 148 帧 / 91.9% 替代（均含 2026-12-26 标签更正后重算）；R7 决策 4 情境 → R8 10 情境；R7 HUD 3 seed → R8 20 例。看“最新有效”表，不拼跨轮总分。</p></div>
  <div class="audit-card"><div class="tagline">GAPS ARE GAPS</div><h4>缺口写进结果</h4><p>LoL SR <b>纯刷野 0</b>；装备只 5 例；英雄 7 例 / 49 称号；R9 参考是 AI 单标注、in-sample、4 情境；没有独立人工、没有 held-out。补上之前不当结论。</p></div>
  </div>
</div></section>

<section class="section" id="early"><div class="wrap">
  <div class="section-head"><div><div class="kicker">06 — Earlier rounds</div><h2>R1–R5：更早的轮次</h2>
  <p class="section-sub">R4 是游戏理解主档案的起点（Flash + Luna）；R5 是 Prompt checklist × ROI 裁剪补充实验。R1–R3 为历史内部报告，摘要保留在 R4 的 raw 评测索引里；它们不进入 R6–R9 主档案。</p></div>
  <div class="side"><a href="../../docs/benchmarks/README.md">完整 R1–R9 索引 ↗</a></div></div>
  {early()}
  <div class="geo-note" style="margin-top:10px">R4 / R5 只有报告与海报（R5 为报告 + ROI 裁剪图），没有独立交互看板；R6–R9 有独立看板。</div>
</div></section>

<section class="section" id="dashboards"><div class="wrap">
  <div class="section-head"><div><div class="kicker">07 — Direct links</div><h2>每轮看板，直达</h2>
  <p class="section-sub">根域名现在打开的是本总览；每轮看板保留原 URL。R6–R8 的索引“在线看板”也曾误指向根域名，已改为各自的直达链接。</p></div></div>
  {dashboards()}
  <div class="panel" style="margin-top:12px"><div class="pad"><div class="chart-kicker">图片里的四轮（4 张）</div>
  <div class="pilot-gallery four">
    <figure class="pilot-shot"><img src="{R9}/images/decision_lol_dead.jpg" alt="R9 决策阵亡情境"><figcaption>R9 · 决策校准：阵亡 12s / 金币 1617</figcaption></figure>
    <figure class="pilot-shot"><img src="{R9}/images/decision_lol_augment.jpg" alt="R9 决策强化选择情境"><figcaption>R9 · 决策校准：强化选择三选一</figcaption></figure>
    <figure class="pilot-shot"><img src="{R9}/images/sr/sr_13_230005_029.jpg" alt="R9 LoL SR 野区团战"><figcaption>R9 · LoL SR 野区团战（标团战；不是纯刷野）</figcaption></figure>
    <figure class="pilot-shot"><img src="{R9}/images/sr/sr_18_230041_145.jpg" alt="R9 LoL SR 强化选择"><figcaption>R9 · LoL SR 强化选择面板</figcaption></figure>
  </div>
  <div class="geo-note">完整海报：<a href="{R9}/poster/poster.png">R9</a> · <a href="{R8}/poster/poster.png">R8</a> · <a href="{R7}/poster/poster.png">R7</a> · <a href="{R6}/poster/poster.png">R6</a>　|　完整报告：<a href="{R9}/REPORT.md">R9</a> · <a href="{R8}/REPORT.md">R8</a> · <a href="{R7}/REPORT.md">R7</a> · <a href="{R6}/REPORT.md">R6</a></div>
  </div></div>
</div></section>

<section class="section" id="next"><div class="wrap">
  <div class="section-head"><div><div class="kicker">08 — What remains</div><h2>下一步，按缺口排</h2></div></div>
  <div class="audit-grid three">
    <div class="audit-card"><div class="tagline">FIRST · DECISION</div><h4>独立人工 + held-out</h4><p>2+ 独立人工盲评 R9 的 20 条 → κ / 人工-裁判一致性 → 第三人裁决 → 另 20 条 held-out。达标前不扩 10 模型，不宣布“已校准”。</p></div>
    <div class="audit-card"><div class="tagline">SECOND · LOL SR</div><h4>新采纯刷野</h4><p>现有 20 帧纯刷野 0；新采 ≥10 帧单独清野 + ≥5 对线/发育 + 回城/资源团 + SR HUD；双标 + 裁决后再并入 R6 148 帧或另立 SR 基线。</p></div>
    <div class="audit-card"><div class="tagline">THEN · COVERAGE</div><h4>HUD 多端 / 英雄 20 / 装备 20</h4><p>HUD 扩 LOLM / 王者字段 + OCR 交叉；英雄至少 +13 例；装备 5→20 例；模式 5×10、赛季元数据、聊天转写、多帧 10 段。</p></div>
  </div>
</div></section>

<footer><div class="wrap"><div><b>金宝 · Game Understanding Benchmark</b>全部轮次总览 · R6–R9 主档案 + R1–R5 早期索引 · 2026-12-26<br>总览页不新增实验数字；所有分数来自对应轮次报告与 raw。</div><div class="fine">本页是导航与“当前有效口径”总览：不是统一总分榜，不重排模型，不把 pilot / AI 单标注 / 单帧状态当结论。数据与口径以各轮 REPORT / raw 为准；更正记录见上。所有看板与报告均在仓库 <a href="{REPO}/docs/benchmarks/README.md">docs/benchmarks</a>。R9 最新：<a href="{R9}/site/index.html">决策评审校准 + LoL SR 20 帧</a>；R8：<a href="{R8}/site/index.html">样本扩展</a>；R7：<a href="{R7}/site/index.html">多场景扩展</a>；R6：<a href="{R6}/site/index.html">状态 v2 首版</a>。<br>对应文件：<a href="{REPO}/docs/overview/index.html">overview/index.html</a> · <a href="{REPO}/docs/benchmarks/README.md">rounds index</a> · <a href="{REPO}/README.md">root README</a></div></div></footer>
</body></html>"""
    return body

def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(page())
    print("WROTE", OUT)

if __name__ == "__main__": main()
