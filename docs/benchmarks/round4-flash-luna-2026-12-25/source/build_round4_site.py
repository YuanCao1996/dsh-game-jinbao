#!/usr/bin/env python3
# Build the Round-4 publication dashboard + per-image case study.
import collections
import html
import json
import math
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = json.load(open(os.path.join(ROOT, "round4-summary.json"), encoding="utf-8"))
R = json.load(open(os.path.join(ROOT, "raw", "round4_results.json"), encoding="utf-8"))
MAN = json.load(open(os.path.join(ROOT, "round4-dataset-manifest.json"), encoding="utf-8"))
CSS = open(os.path.join(ROOT, "source", "site.css"), encoding="utf-8").read()
JS = open(os.path.join(ROOT, "source", "site.js"), encoding="utf-8").read()

RANK = S["ranking_acc"]
MODELS = S["models"]
GAMES = ["lol", "lolm", "wzry", "jcc", "jcca"]
GAME_ZH = {"lol": "LoL PC", "lolm": "LOLM", "wzry": "王者荣耀", "jcc": "金铲铲 PC", "jcca": "金铲铲 App"}
GAME_LONG = {"lol": "英雄联盟 PC", "lolm": "英雄联盟手游", "wzry": "王者荣耀", "jcc": "金铲铲 PC", "jcca": "金铲铲 App"}
STATES = ["lobby", "ready", "champ_select", "loading", "laning", "teamfight", "shop", "dead", "augment", "carousel", "preparation", "combat", "ended"]
STATE_ZH = {
    "lobby": "大厅", "ready": "准备确认", "champ_select": "选人", "loading": "加载", "laning": "对线/发育",
    "teamfight": "团战", "shop": "商店", "dead": "阵亡", "augment": "强化选择", "carousel": "共享选秀",
    "preparation": "备战/布阵", "combat": "自动战斗", "ended": "结算", "unknown": "无法判断",
}
MODEL_META = {
    "kimi-k3.2-flash": {"display": "Kimi K3.2 Flash", "short": "Kimi K3.2", "family": "flash"},
    "qwen3.8-flash": {"display": "Qwen3.8 Flash", "short": "Qwen3.8", "family": "flash"},
    "mimo-v2.6-flash": {"display": "MiMo V2.6 Flash", "short": "MiMo 2.6", "family": "flash"},
    "glm-5.3-flash": {"display": "GLM-5.3 Flash", "short": "GLM-5.3", "family": "flash"},
    "gpt-6-luna": {"display": "GPT-6 Luna", "short": "GPT-6 Luna", "family": "luna"},
    "deepseek-v4.1-flash-fast": {"display": "DeepSeek V4.1 Flash Fast", "short": "DS Fast", "family": "flash"},
    "deepseek-v4.1-flash": {"display": "DeepSeek V4.1 Flash", "short": "DS Base", "family": "flash"},
    "minimax-m3.1-flash": {"display": "MiniMax M3.1 Flash", "short": "MiniMax 3.1", "family": "flash"},
    "gpt-5.6-luna": {"display": "GPT-5.6 Luna", "short": "GPT-5.6 Luna", "family": "luna"},
    "hy4-flash": {"display": "Hy4.1 Flash", "short": "Hy4", "family": "flash"},
}
for k in RANK:
    MODEL_META.setdefault(k, {"display": k, "short": k, "family": "flash"})


def esc(v):
    return html.escape(str(v), quote=True)


def pct(v, digits=1):
    return ("%." + str(digits) + "f%%") % (100 * v)


def build_cases():
    recs = [r for r in R["records"] if r.get("kind") == "call"]
    by = collections.defaultdict(dict)
    for r in recs:
        by[(r["key"], r["id"])][r["pass"]] = r
    out = []
    for m in MAN:
        cid = m["id"]
        results = []
        for k in RANK:
            p1 = by.get((k, cid), {}).get(1, {})
            p2 = by.get((k, cid), {}).get(2, {})
            ok1 = bool(p1.get("correct"))
            ok2 = bool(p2.get("correct"))
            results.append({
                "key": k,
                "preds": [p1.get("pred"), p2.get("pred")],
                "confs": [round(p1["confidence"], 2) if isinstance(p1.get("confidence"), (int, float)) else None,
                          round(p2["confidence"], 2) if isinstance(p2.get("confidence"), (int, float)) else None],
                "ms": [round(p1["ms"]) if isinstance(p1.get("ms"), (int, float)) else None,
                       round(p2["ms"]) if isinstance(p2.get("ms"), (int, float)) else None],
                "ok": [ok1, ok2],
                "ok_n": int(ok1) + int(ok2),
            })
        ok_models = sum(1 for x in results if x["ok_n"] == 2)
        ok_calls = sum(x["ok_n"] for x in results)
        pc = collections.Counter(p for x in results for p in x["preds"])
        out.append({
            "id": cid, "game": m["game"], "label": m["label"], "note": m.get("note", ""),
            "ok_models": ok_models, "ok_calls": ok_calls,
            "pred_counts": dict(pc), "results": results,
        })
    return out


CASES = build_cases()
CASE_BY_ID = {c["id"]: c for c in CASES}


def data_js():
    models = []
    for i, k in enumerate(RANK, 1):
        m = MODELS[k]
        meta = MODEL_META[k]
        models.append({
            "key": k, "display": meta["display"], "short": meta["short"], "family": meta["family"],
            "rank": i, "acc": m["acc"], "macro": m["macro_endpoint_acc"],
            "p50": m["p50_ms"], "p90": m["p90_ms"], "p95": m["p95_ms"], "cost": m["cost_per_1k"],
        })
    payload = {
        "models": models,
        "stateOrder": STATES,
        "stateZh": STATE_ZH,
        "gameZh": GAME_ZH,
        "cases": CASES,
    }
    return "window.R4 = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n"


# ---------- SVG helpers ----------
INK = "#1c2535"
MUTED = "#7c8798"
GRID = "#ebe5d9"
TEAL = "#0d6e64"
LUNA = "#6b4aa4"
GOLD = "#ad874a"
FONT = "Inter, 'Noto Sans SC', 'Microsoft YaHei', sans-serif"


def svg_text(x, y, s, size=11, fill=INK, weight=500, anchor="start", halo=False, extra=""):
    style = ' style="paint-order:stroke;stroke:#fffdf8;stroke-width:3.5px;stroke-linejoin:round"' if halo else ""
    return '<text x="%.1f" y="%.1f" font-size="%s" fill="%s" font-weight="%s" text-anchor="%s" font-family="%s"%s %s>%s</text>' % (
        x, y, size, fill, weight, anchor, FONT, style, extra, esc(s))


def svg_circle(x, y, r, fill, title="", stroke="#fffdf8", sw=2):
    return '<circle cx="%.1f" cy="%.1f" r="%s" fill="%s" stroke="%s" stroke-width="%s"><title>%s</title></circle>' % (
        x, y, r, fill, stroke, sw, esc(title))


def latency_accuracy_svg():
    W, H = 660, 400
    L, Rm, T, B = 58, 24, 34, 48
    pw, ph = W - L - Rm, H - T - B
    xmin, xmax = 72.0, 93.5
    ymin, ymax = 650.0, 2800.0

    def X(a):
        return L + (a - xmin) / (xmax - xmin) * pw

    def Y(ms):
        return T + (ms - ymin) / (ymax - ymin) * ph

    out = ['<svg viewBox="0 0 %d %d" role="img" aria-label="准确率与 p50 延迟散点图">' % (W, H)]
    # ideal zone
    out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#0d6e64" opacity=".045" rx="6"/>' % (X(84.5), T, W - Rm - X(84.5), Y(1600) - T))
    out.append(svg_text(W - Rm - 4, T + 17, "更快 · 更准", 10, GOLD, 700, "end"))
    # grid + axes
    for a in [75, 80, 85, 90]:
        out.append('<line x1="%.1f" y1="%s" x2="%.1f" y2="%s" stroke="%s"/>' % (X(a), T, X(a), T + ph, GRID))
        out.append(svg_text(X(a), H - 16, "%d%%" % a, 10, MUTED, 500, "middle"))
    for ms in [800, 1200, 1600, 2000, 2400]:
        out.append('<line x1="%s" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s"/>' % (L, Y(ms), L + pw, Y(ms), GRID))
        out.append(svg_text(L - 9, Y(ms) + 3.5, "%d" % ms, 10, MUTED, 500, "end"))
    out.append(svg_text(L + pw / 2, H - 2, "总准确率 →", 10, MUTED, 600, "middle"))
    out.append('<text transform="translate(13 %.1f) rotate(-90)" font-size="10" fill="%s" font-weight="600" text-anchor="middle" font-family="%s">p50 延迟 (ms，越低越好) →</text>' % (T + ph / 2, MUTED, FONT))
    # Pareto latency-accuracy
    pts = sorted([(MODELS[k]["p50_ms"], MODELS[k]["acc"] * 100, k) for k in RANK], key=lambda t: t[0])
    frontier = []
    best = -1
    for ms, acc, k in pts:
        if acc > best:
            frontier.append((ms, acc, k))
            best = acc
    out.append('<polyline fill="none" stroke="%s" stroke-width="1.4" stroke-dasharray="4 5" opacity=".8" points="%s"/>' % (
        GOLD, " ".join("%.1f,%.1f" % (X(a), Y(ms)) for ms, a, _ in frontier)))
    # points and labels
    offsets = {
        "kimi-k3.2-flash": (-11, -13, "end"),
        "qwen3.8-flash": (-10, 19, "end"),
        "mimo-v2.6-flash": (12, 22, "start"),
        "glm-5.3-flash": (12, -11, "start"),
        "gpt-6-luna": (12, -11, "start"),
        "deepseek-v4.1-flash-fast": (12, -10, "start"),
        "deepseek-v4.1-flash": (12, 18, "start"),
        "minimax-m3.1-flash": (12, -10, "start"),
        "gpt-5.6-luna": (-11, -10, "end"),
        "hy4-flash": (12, -10, "start"),
    }
    for k in RANK:
        m = MODELS[k]
        col = LUNA if k.startswith("gpt-") else TEAL
        x, y = X(m["acc"] * 100), Y(m["p50_ms"])
        out.append(svg_circle(x, y, 8.2 if k in [f[2] for f in frontier] else 7.0, col,
                              "%s · %.1f%% · p50 %dms" % (k, 100 * m["acc"], m["p50_ms"])))
        dx, dy, anchor = offsets.get(k, (10, -8, "start"))
        out.append(svg_text(x + dx, y + dy, MODEL_META[k]["short"], 10.5, INK, 700, anchor, halo=True))
    # legend
    out.append(svg_circle(L + 8, T + 2, 4.5, TEAL, "Flash"))
    out.append(svg_text(L + 17, T + 6, "Flash", 10, MUTED))
    out.append(svg_circle(L + 68, T + 2, 4.5, LUNA, "GPT-Luna"))
    out.append(svg_text(L + 77, T + 6, "GPT-Luna", 10, MUTED))
    out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.4" stroke-dasharray="4 5"/>' % (L + 153, T + 2, L + 178, T + 2, GOLD))
    out.append(svg_text(L + 184, T + 6, "延迟-准确率前沿", 10, MUTED))
    out.append("</svg>")
    return "".join(out)


def cost_accuracy_svg():
    W, H = 660, 400
    L, Rm, T, B = 58, 24, 34, 48
    pw, ph = W - L - Rm, H - T - B
    xmin, xmax = 0.055, 0.415
    ymin, ymax = 71.0, 93.2

    def X(c):
        return L + (c - xmin) / (xmax - xmin) * pw

    def Y(a):
        return T + (ymax - a) / (ymax - ymin) * ph

    out = ['<svg viewBox="0 0 %d %d" role="img" aria-label="准确率与每千张成本散点图">' % (W, H)]
    out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#0d6e64" opacity=".045" rx="6"/>' % (L, T, X(0.24) - L, Y(86.5) - T))
    out.append(svg_text(L + 10, T + 17, "更省 · 更准", 10, GOLD, 700))
    for c in [0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40]:
        out.append('<line x1="%.1f" y1="%s" x2="%.1f" y2="%s" stroke="%s"/>' % (X(c), T, X(c), T + ph, GRID))
        out.append(svg_text(X(c), H - 16, "$%.2f" % c, 10, MUTED, 500, "middle"))
    for a in [75, 80, 85, 90]:
        out.append('<line x1="%s" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s"/>' % (L, Y(a), L + pw, Y(a), GRID))
        out.append(svg_text(L - 9, Y(a) + 3.5, "%d%%" % a, 10, MUTED, 500, "end"))
    out.append(svg_text(L + pw / 2, H - 2, "每千张成本（USD，2 轮）→", 10, MUTED, 600, "middle"))
    out.append('<text transform="translate(13 %.1f) rotate(-90)" font-size="10" fill="%s" font-weight="600" text-anchor="middle" font-family="%s">总准确率 →</text>' % (T + ph / 2, MUTED, FONT))
    pts = sorted([(MODELS[k]["cost_per_1k"], MODELS[k]["acc"] * 100, k) for k in RANK], key=lambda t: t[0])
    frontier = []
    best = -1
    for cost, acc, k in pts:
        if acc > best:
            frontier.append((cost, acc, k))
            best = acc
    out.append('<polyline fill="none" stroke="%s" stroke-width="1.4" stroke-dasharray="4 5" opacity=".8" points="%s"/>' % (
        GOLD, " ".join("%.1f,%.1f" % (X(c), Y(a)) for c, a, _ in frontier)))
    offsets = {
        "hy4-flash": (12, 14, "start"),
        "gpt-6-luna": (12, -11, "start"),
        "mimo-v2.6-flash": (12, -12, "start"),
        "qwen3.8-flash": (-10, 18, "end"),
        "glm-5.3-flash": (12, 17, "start"),
        "deepseek-v4.1-flash": (-10, -10, "end"),
        "gpt-5.6-luna": (-10, 16, "end"),
        "minimax-m3.1-flash": (12, 16, "start"),
        "kimi-k3.2-flash": (12, -10, "start"),
        "deepseek-v4.1-flash-fast": (-10, -10, "end"),
    }
    for k in RANK:
        m = MODELS[k]
        col = LUNA if k.startswith("gpt-") else TEAL
        x, y = X(m["cost_per_1k"]), Y(m["acc"] * 100)
        out.append(svg_circle(x, y, 8.2 if k in [f[2] for f in frontier] else 7.0, col,
                              "%s · %.1f%% · $%.4f/千张" % (k, 100 * m["acc"], m["cost_per_1k"])))
        dx, dy, anchor = offsets.get(k, (10, -8, "start"))
        out.append(svg_text(x + dx, y + dy, MODEL_META[k]["short"], 10.5, INK, 700, anchor, halo=True))
    out.append(svg_circle(L + 8, T + 2, 4.5, TEAL, "Flash"))
    out.append(svg_text(L + 17, T + 6, "Flash", 10, MUTED))
    out.append(svg_circle(L + 68, T + 2, 4.5, LUNA, "GPT-Luna"))
    out.append(svg_text(L + 77, T + 6, "GPT-Luna", 10, MUTED))
    out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.4" stroke-dasharray="4 5"/>' % (L + 153, T + 2, L + 178, T + 2, GOLD))
    out.append(svg_text(L + 184, T + 6, "成本-准确率前沿", 10, MUTED))
    out.append("</svg>")
    return "".join(out)


def latency_tail_svg():
    W, H = 1180, 430
    L, Rm, T, B = 160, 138, 30, 38
    pw, ph = W - L - Rm, H - T - B
    rows = sorted(RANK, key=lambda k: MODELS[k]["p50_ms"])
    row_h = ph / len(rows)
    xmax = 6000.0

    def X(v):
        return L + min(v, xmax) / xmax * pw

    out = ['<svg viewBox="0 0 %d %d" role="img" aria-label="p50 p90 p95 延迟分布">' % (W, H)]
    for tick in range(0, 6001, 1000):
        out.append('<line x1="%.1f" y1="%s" x2="%.1f" y2="%s" stroke="%s"/>' % (X(tick), T, X(tick), T + ph, GRID))
        out.append(svg_text(X(tick), H - 12, "%dms" % tick if tick else "0", 10, MUTED, 500, "middle"))
    out.append('<line x1="%.1f" y1="%s" x2="%.1f" y2="%s" stroke="%s"/>' % (X(6000), T, X(6000), T + ph, GRID))
    for i, k in enumerate(rows):
        m = MODELS[k]
        cy = T + i * row_h + row_h / 2
        out.append(svg_text(L - 13, cy + 4, MODEL_META[k]["short"], 11.5, INK, 700, "end"))
        y = cy - 6
        # p50 segment
        out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="12" rx="2.5" fill="%s"/>' % (X(0), y, max(2, X(m["p50_ms"]) - X(0)), TEAL))
        out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="12" rx="1" fill="%s"/>' % (X(m["p50_ms"]), y, max(1, X(m["p90_ms"]) - X(m["p50_ms"])), "#d2ad6b"))
        out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="12" rx="1" fill="%s"/>' % (X(m["p90_ms"]), y, max(1, X(m["p95_ms"]) - X(m["p90_ms"])), "#e4b2a8"))
        out.append(svg_text(W - 9, cy + 4, "%d · %d · %d" % (m["p50_ms"], m["p90_ms"], m["p95_ms"]), 10, INK, 600, "end", halo=True))
    out.append(svg_text(W - 9, T - 10, "p50 · p90 · p95", 9, MUTED, 600, "end"))
    out.append("</svg>")
    return "".join(out)


# ---------- HTML blocks ----------
def hero_html():
    top = MODELS[RANK[0]]
    g6 = MODELS["gpt-6-luna"]
    return """
<section class="hero" id="top"><div class="wrap">
  <div class="eyebrow">Jinbao Game Intelligence · Round 04 · 2026.12.25</div>
  <h1>游戏理解，<br><em>谁更懂这一局？</em></h1>
  <p class="lede">OpenCode Go 全部 <b>8 个 Flash 模型</b> × <b>GPT-Luna 两档</b>，沿用 Round-3 的四游戏五端细粒度画面状态理解评测：<b>147 帧、13 种状态、2 轮、2,940 次计分调用</b>。从“看得见”到“判得准”，一次看清每个模型的能力边界与代价。</p>
  <div class="hero-meta">
    <span class="chip gold">ROUND 04 · 对外发布版</span>
    <span class="chip">147 帧 / 5 端 / 13 状态</span>
    <span class="chip">2 轮 × 10 模型</span>
    <span class="chip">0 无效 JSON</span>
    <span class="chip">OpenCode Go · 2026-12-25</span>
  </div>
  <div class="hero-grid">
    <div class="hstat"><div class="k">Top model · accuracy</div><div class="v">%s<small>%s</small></div><div class="d">总准确率 %s · 五端宏平均 %s<br>LOLM 100%% · 王者 96.7%%</div></div>
    <div class="hstat"><div class="k">8 Flash + 2 GPT-Luna</div><div class="v">10<small>models</small></div><div class="d">全部 OpenCode Go 当前 Flash<br>+ GPT-6 / GPT-5.6 Luna</div></div>
    <div class="hstat"><div class="k">Scored calls</div><div class="v">2,940</div><div class="d">147 帧 × 2 轮 × 10 模型<br>另有 10 次 warmup（不计分）</div></div>
    <div class="hstat"><div class="k">GPT-6 Luna · rank</div><div class="v">#%d<small>%s</small></div><div class="d">总准确率 %s · 宏平均 %s<br>低于 Kimi / Qwen / MiMo / GLM</div></div>
  </div>
  <div class="hero-cta">
    <a class="btn btn-gold" href="#leaderboard">查看总榜 →</a>
    <a class="btn btn-ghost" href="#cases">进入 Case Study · 147 张逐图对照</a>
    <a class="btn btn-ghost" href="../REPORT.md">阅读完整报告 ↗</a>
  </div>
</div></section>
""" % (pct(top["acc"]), MODEL_META[RANK[0]]["short"], pct(top["acc"]), pct(top["macro_endpoint_acc"]),
       g6["rank_acc"], MODEL_META["gpt-6-luna"]["short"], pct(g6["acc"]), pct(g6["macro_endpoint_acc"]))


def findings_html():
    return """
<section class="section tight"><div class="wrap">
  <div class="findings">
    <div class="finding"><div class="n">01 / QUALITY</div><div class="big">91.2%</div><div class="t">Kimi K3.2 Flash 第一</div><div class="d">宏平均 90.3%，比 Qwen3.8 高 3.8pt；LOLM 84/84 全对、王者 96.7%。但 LoL 79.4%。</div></div>
    <div class="finding warn"><div class="n">02 / GPT-LUNA</div><div class="big">84.0%</div><div class="t">GPT-6 Luna 仅第 5</div><div class="d">GPT-5.6 Luna 78.2% 第 9；两个 Luna 平均 81.1%，低于 8 个 Flash 平均 84.0%。</div></div>
    <div class="finding"><div class="n">03 / BALANCE</div><div class="big">868ms</div><div class="t">GLM-5.3 Flash 最快第一梯队</div><div class="d">86.4%、p50 868ms、p95 1616ms、$0.1914/千张；准确率 ≥86% 的模型里最快。</div></div>
    <div class="finding red"><div class="n">04 / HARD STATES</div><div class="big">57% / 75%</div><div class="t">dead / carousel 仍无可靠解</div><div class="d">dead 最高 Kimi 57.1%，carousel 最高 Kimi 75%；多数模型 dead 0–50%、carousel 0–37.5%。</div></div>
  </div>
</div></section>
"""


def leaderboard_html():
    rows = []
    for i, k in enumerate(RANK, 1):
        m = MODELS[k]
        meta = MODEL_META[k]
        cls = ["", "top1", "top2", "top3"][i] if i <= 3 else ""
        if k.startswith("gpt-"):
            cls += " luna-row"
        rank_cls = "r%d" % i if i <= 3 else ""
        dot_cls = " luna" if meta["family"] == "luna" else ""
        pill_cls = " luna" if meta["family"] == "luna" else ""
        fam = "GPT-Luna" if meta["family"] == "luna" else "Flash"
        per = []
        for g in GAMES:
            v = m["per_game"][g]["acc"]
            c = "high" if v >= 0.90 else ("low" if v < 0.75 else "")
            per.append('<td><span class="end-mini %s">%s</span></td>' % (c, pct(v)))
        rows.append(
            '<tr class="%s"><td><span class="rank %s">%d</span></td>'
            '<td><div class="model-cell"><span class="model-dot%s"></span><div><div class="model-name">%s</div><div class="model-id">%s</div></div></div></td>'
            '<td><span class="pill%s">%s</span></td>'
            '<td class="acc-cell"><div class="acc-top"><span class="acc-num">%s</span><span class="acc-count">%d/%d</span></div><div class="acc-bar"><i style="width:%.1f%%"></i></div></td>'
            '<td class="macro-num">%s</td>%s'
            '<td class="lat-cell"><b>%d</b> / %d / %d</td>'
            '<td class="cost-cell">$%.4f</td></tr>' % (
                cls.strip(), rank_cls, i, dot_cls, esc(meta["display"]), esc(k), pill_cls, fam,
                pct(m["acc"]), m["correct"], m["n"], m["acc"] * 100, pct(m["macro_endpoint_acc"]), "".join(per),
                m["p50_ms"], m["p90_ms"], m["p95_ms"], m["cost_per_1k"])
        )
    winners = []
    for g in GAMES:
        best = S["best_by_game"][g][0]
        bm = MODELS[best]
        winners.append('<div class="ew"><div class="g">%s</div><div class="w">%s</div><div class="v">%s</div><div class="d">%s · 宏平均 %s</div></div>' % (
            esc(GAME_ZH[g]), esc(MODEL_META[best]["display"]), pct(bm["per_game"][g]["acc"]), pct(bm["acc"]), pct(bm["macro_endpoint_acc"])))
    return """
<section class="section" id="leaderboard"><div class="wrap">
  <div class="section-head"><div><div class="kicker">01 — Leaderboard</div><h2>总榜 <small>147 帧 × 2 轮 / 294 次每模型</small></h2>
  <p class="section-sub">按总准确率排序；宏平均为五端等权平均。R4 全部走 OpenCode Go、<code>max_tokens=512</code>、Kimi temperature=0.6；与 R3 的同模型差值仅作参考（详见报告 §1）。</p></div>
  <div class="side">2,940 scored calls<br>0 invalid JSON · 14 retries</div></div>
  <div class="panel"><div class="leaderboard-wrap"><table class="lb"><thead><tr>
    <th>#</th><th>模型</th><th>类型</th><th>准确率</th><th>宏平均</th><th>LoL</th><th>LOLM</th><th>王者</th><th>JCC PC</th><th>JCC App</th><th>p50 / p90 / p95</th><th>$/千张</th>
  </tr></thead><tbody>%s</tbody></table></div>
  <div class="pad" style="padding-top:12px;padding-bottom:16px"><div class="lb-legend"><span><i></i> Flash 模型</span><span><i style="background:#6b4aa4"></i> GPT-Luna</span><span>准确率条长 = 总准确率</span><span>p50 / p90 / p95 = 延迟分位（并发负载下）</span><span>★ 金框 = 该状态最高</span></div></div></div>
  <div class="end-winners">%s</div>
</div></section>
""" % ("".join(rows), "".join(winners))


def color_for_acc(a):
    if a >= 0.90:
        return "#0d6e64", "#fffdf8"
    if a >= 0.80:
        return "#4a9a86", "#fffdf8"
    if a >= 0.65:
        return "#b8d8ca", "#1c2535"
    if a >= 0.45:
        return "#f0d7a8", "#1c2535"
    return "#efb3aa", "#1c2535"


def heatmap_html():
    head = "".join('<th title="%s">%s<span class="mid">%s</span></th>' % (esc(k), esc(MODEL_META[k]["short"]), esc(MODEL_META[k]["family"])) for k in RANK)
    rows = []
    for st in STATES:
        n = MODELS[RANK[0]]["per_state"].get(st, {}).get("n", 0)
        vals = {k: MODELS[k]["per_state"].get(st, {}).get("acc") for k in RANK}
        valid = [v for v in vals.values() if v is not None]
        best = max(valid) if valid else None
        cells = []
        for k in RANK:
            v = vals[k]
            if v is None:
                cells.append("<td>—</td>")
                continue
            bg, fg = color_for_acc(v)
            cls = "best" if (best is not None and abs(v - best) < 1e-9) else ""
            cells.append('<td class="%s" style="background:%s;color:%s" title="%s · %s: %s (%d/%d)">%s</td>' % (
                cls, bg, fg, esc(MODEL_META[k]["display"]), esc(st), pct(v), MODELS[k]["per_state"][st]["correct"], n, pct(v)))
        rows.append('<tr><td class="state">%s<small>%s</small></td>%s</tr>' % (esc(STATE_ZH[st]), esc(st), "".join(cells)))
    return """
<section class="section" id="states"><div class="wrap">
  <div class="section-head"><div><div class="kicker">02 — State heatmap</div><h2>状态 × 模型 <small>13 状态 · 10 模型</small></h2>
  <p class="section-sub">颜色越深越准；金框 = 该行最高。每格为该状态 2 轮合并准确率。括号内为“图/调用”样本量，小格（carousel 4 帧、dead 7 帧、shop 5 帧）请勿过度解读。</p></div>
  <div class="side">★ 该状态第一<br>dead / carousel 仅 Kimi &gt;50%%</div></div>
  <div class="panel"><div class="heat-wrap"><table class="hm"><thead><tr><th>状态 / 样本</th>%s</tr></thead><tbody>%s</tbody></table></div>
  <div class="hm-legend"><span>低</span><span class="hm-scale"><i style="background:#efb3aa"></i><i style="background:#f0d7a8"></i><i style="background:#b8d8ca"></i><i style="background:#4a9a86"></i><i style="background:#0d6e64"></i></span><span>高</span><span style="margin-left:10px">金框 = 行内最佳</span></div>
  <div class="hm-note"><b>读表：</b>lobby / ready / shop / augment 几乎全对；teamfight 多数 ≥92.5%%；<b>dead</b> 仅 Kimi 57.1%%（8/14），GLM / MiMo / Hy4 0%%；<b>carousel</b> 仅 Kimi 75%%（6/8），其余 0–37.5%%；<b>preparation</b> 从 GPT-5.6 的 27.8%% 到 DS-fast 的 94.4%%，边界分裂明显。</div>
  </div>
</div></section>
""" % (head, "".join(rows))


def charts_html():
    return """
<section class="section" id="efficiency"><div class="wrap">
  <div class="section-head"><div><div class="kicker">03 — Efficiency frontier</div><h2>准确率、延迟与成本 <small>没有单一赢家，只有取舍</small></h2>
  <p class="section-sub">左：准确率 × p50 延迟（越靠右上越好）；右：准确率 × 每千张成本（越靠左上越好）。虚线为对应维度的 Pareto 前沿；气泡颜色区分 Flash / GPT-Luna。</p></div>
  <div class="side">p50 中位数 / p90 90分位 / p95 95分位<br>10 模型并发负载，模型内串行</div></div>
  <div class="chart-grid">
    <div class="panel chart-card"><div class="chart-head"><div><div class="chart-kicker">Speed vs accuracy</div><div class="chart-title">准确率 × p50 延迟</div><div class="chart-sub">越靠右上：更准、更快。前沿：DS-fast → GLM → Kimi</div></div></div>%s
      <div class="chart-foot">p50 = 一半调用快于该值。延迟为 10 模型并发、模型内串行的墙钟值，不是单路基线；DS-fast 最快但准确率 83.7%%、成本最高。</div></div>
    <div class="panel chart-card"><div class="chart-head"><div><div class="chart-kicker">Cost vs accuracy</div><div class="chart-title">准确率 × 每千张成本</div><div class="chart-sub">越靠左上：更省、更准。前沿：Hy4 → GPT-6 → MiMo → Kimi</div></div></div>%s
      <div class="chart-foot">每千张 = 2 轮 × 2 次调用，按 2026-12-25 列表价与 token 估算。GLM 不在成本前沿，但以 868ms 占据延迟前沿，是“快而准”的第三条路。</div></div>
    <div class="panel chart-card chart-wide"><div class="chart-head"><div><div class="chart-kicker">Latency distribution</div><div class="chart-title">延迟分布：p50 / p90 / p95</div><div class="chart-sub">深绿 = p50；金色段 = p50→p90；浅红段 = p90→p95。数字为 p50 · p90 · p95（ms）。</div></div></div>%s
      <div class="chart-foot"><b>p50（中位数）</b>：一半调用快于它；<b>p90</b>：90%% 调用快于它，衡量常见尾部；<b>p95</b>：95%% 调用快于它，衡量更极端长尾。三者均基于 200 状态码调用。MiniMax p95 5.7s、MiMo 3.7s；GLM 1.6s、GPT-6 1.7s、Kimi 2.9s。</div></div>
  </div>
  <div class="pareto-note">
    <div class="pn"><div class="h">质量前沿 · Kimi</div><div class="b">91.2%% / 90.3%% 宏平均；p50 1.86s、$0.3449/千张。质量最高，但不是每个端第一（LoL 79.4%%）。</div></div>
    <div class="pn"><div class="h">效率前沿 · GLM / GPT-6</div><div class="b">GLM 86.4%% / p50 868ms / $0.1914；GPT-6 84.0%% / p50 1121ms / $0.1374。前者更快，后者更省。</div></div>
    <div class="pn"><div class="h">成本前沿 · MiMo</div><div class="b">87.4%% / 宏平均 86.8%%，$0.16/千张；比 Qwen 略省，但 p50 2.3s，dead 0%%、carousel 25%%。</div></div>
  </div>
</div></section>
""" % (latency_accuracy_svg(), cost_accuracy_svg(), latency_tail_svg())


def luna_html():
    g6 = MODELS["gpt-6-luna"]
    g56 = MODELS["gpt-5.6-luna"]
    kimi = MODELS["kimi-k3.2-flash"]
    qwen = MODELS["qwen3.8-flash"]
    glm = MODELS["glm-5.3-flash"]
    rows = []
    for st in ["loading", "teamfight", "dead", "carousel", "laning", "preparation"]:
        vals = []
        for k in ["gpt-6-luna", "gpt-5.6-luna", "kimi-k3.2-flash", "qwen3.8-flash", "glm-5.3-flash"]:
            v = MODELS[k]["per_state"].get(st, {}).get("acc", 0)
            c = "good" if v >= 0.9 else ("bad" if v < 0.6 else "")
            vals.append('<td class="%s">%s</td>' % (c, pct(v)))
        rows.append('<tr><td>%s</td>%s</tr>' % (esc(STATE_ZH[st]), "".join(vals)))
    return """
<section class="section" id="luna"><div class="wrap">
  <div class="luna-band">
    <div class="luna-head"><div><div class="kicker">04 — GPT-Luna spotlight</div><h2>GPT-Luna，不是这一轮的答案</h2>
    <p class="section-sub">GPT-6 Luna 总榜第 5、宏平均第 7；GPT-5.6 Luna 第 9。它们不是“更强的通用游戏理解模型”，而是有明确强项与短板的对照项。</p></div>
    <div class="hero-meta" style="margin:0"><span class="chip gold">GPT-6 Luna #5</span><span class="chip">GPT-5.6 Luna #9</span></div></div>
    <div class="luna-grid">
      <div class="lcard luna-strong"><div class="tag">GPT-6 Luna · #%d</div><div class="name">GPT-6 Luna</div><div class="id">gpt-6-luna · GPT-Luna family</div><div class="big">%s<small>总准确率</small></div><div class="sub">宏平均 %s · p50 %dms · $%.4f/千张</div>
        <div class="mini"><div>loading<b>%s</b></div><div>teamfight<b>%s</b></div><div>dead<b>%s</b></div><div>carousel<b>%s</b></div></div>
        <ul><li>事件明确的画面稳：loading 87.5%%、teamfight 100%%、augment/lobby/ready/shop 100%%。</li><li>阶段边界弱：laning 67.7%%（11 次判 teamfight）、preparation 55.6%%（8 次判 combat）。</li><li>JCC App 72.5%%，carousel 0%%；高置信错答 31 次，ECE 0.127。</li></ul></div>
      <div class="lcard luna-weak"><div class="tag">GPT-5.6 Luna · #%d</div><div class="name">GPT-5.6 Luna</div><div class="id">gpt-5.6-luna · GPT-Luna family</div><div class="big">%s<small>总准确率</small></div><div class="sub">宏平均 %s · p50 %dms · $%.4f/千张</div>
        <div class="mini"><div>loading<b>%s</b></div><div>teamfight<b>%s</b></div><div>dead<b>%s</b></div><div>carousel<b>%s</b></div></div>
        <ul><li>preparation 仅 27.8%%（13 次判 combat）；laning 64.7%%（12 次判 teamfight）。</li><li>高置信错答 61 次、ECE 0.193；calibration 比 GPT-6 更差。</li><li>价格反而更高（$0.2808/千张）；如果只选一个 Luna，选 GPT-6。</li></ul></div>
      <div class="luna-compare"><div class="chart-kicker">Key states · Luna vs top Flash</div><table><thead><tr><th>状态</th><th>GPT-6</th><th>GPT-5.6</th><th>Kimi</th><th>Qwen3.8</th><th>GLM</th></tr></thead><tbody>%s</tbody></table>
        <div class="luna-conclusion"><b>结论：</b>GPT-6 Luna 比 GPT-5.6 强 5.8pt、便宜约一半、校准更好；但比 Kimi 低 7.2pt、比 Qwen / MiMo 低 3.4pt、比 GLM 低 2.4pt。没有证据支持用它替代最好的 Flash 作为状态理解主模型；可作为独立评审/对照，或 loading/teamfight 的补充信号。</div></div>
    </div>
  </div>
</div></section>
""" % (g6["rank_acc"], pct(g6["acc"]), pct(g6["macro_endpoint_acc"]), g6["p50_ms"], g6["cost_per_1k"],
       pct(g6["per_state"]["loading"]["acc"]), pct(g6["per_state"]["teamfight"]["acc"]), pct(g6["per_state"]["dead"]["acc"]), pct(g6["per_state"]["carousel"]["acc"]),
       g56["rank_acc"], pct(g56["acc"]), pct(g56["macro_endpoint_acc"]), g56["p50_ms"], g56["cost_per_1k"],
       pct(g56["per_state"]["loading"]["acc"]), pct(g56["per_state"]["teamfight"]["acc"]), pct(g56["per_state"]["dead"]["acc"]), pct(g56["per_state"]["carousel"]["acc"]),
       "".join(rows))


def hard_cases_html():
    cards = []
    for h in S["hard_images"][:8]:
        c = CASE_BY_ID[h["id"]]
        top_preds = sorted(h["pred_counts"].items(), key=lambda kv: -kv[1])[:3]
        preds = " · ".join("%s ×%d" % (STATE_ZH.get(k, k), v) for k, v in top_preds)
        cards.append('<button type="button" class="hard-card" data-open-case="%s"><div class="img"><img loading="lazy" src="images/r3_%s.jpg" alt="%s"><span class="score">%d/10 模型全对</span></div><div class="meta"><div class="row"><span class="gold">%s <span class="mono" style="font-weight:400;font-size:9px;color:#98a1ae">%s</span></span><span class="game">%s</span></div><div class="id">%s · %d/20 次正确</div><div class="preds">%s</div><div class="cta">查看 10 模型逐轮结果 →</div></div></button>' % (
            esc(h["id"]), esc(h["id"]), esc(h["id"]), c["ok_models"], esc(STATE_ZH.get(h["label"], h["label"])), esc(h["label"]), esc(GAME_ZH[h["game"]]), esc(h["id"]), h["ok"], esc(preds)))
    return """
<section class="section" id="hard"><div class="wrap">
  <div class="section-head"><div><div class="kicker">05 — Hard cases</div><h2>最难的 8 张图 <small>10 模型 × 2 轮 = 20 次/图</small></h2>
  <p class="section-sub">按全模型正确调用数排序。点击任意卡片进入 Case Study，查看每个模型的两轮预测、置信度与耗时。</p></div>
  <div class="side">0/20：jcca_carousel_03、wz_f130<br>2/20：wz_f129；3/20：lol_dd02</div></div>
  <div class="hard-grid">%s</div>
</div></section>
""" % "".join(cards)


def case_section_html():
    return """
<section class="section" id="cases"><div class="wrap">
  <div class="section-head"><div><div class="kicker">06 — Case study</div><h2>逐图 Case Study <small>147 张 · 10 模型 · 每图 2 轮</small></h2>
  <p class="section-sub">左侧选图，右侧看大图与全部 10 个模型的逐轮结果。支持按端、状态、结果、模型筛选与搜索；<b>←/→</b> 翻页，点击图片放大，复制链接可分享单图案例。</p></div>
  <div class="side">绿色 ✓ = 与标注一致<br>红色 ✗ = 误判</div></div>
  <div class="cases-shell">
    <div>
      <div class="case-controls">
        <div class="controls-row"><div class="seg" id="game-seg"><button type="button" class="on" data-game="all">全部</button><button type="button" data-game="lol">LoL PC</button><button type="button" data-game="lolm">LOLM</button><button type="button" data-game="wzry">王者</button><button type="button" data-game="jcc">金铲铲 PC</button><button type="button" data-game="jcca">金铲铲 App</button></div></div>
        <div class="controls-row"><select id="state-filter" aria-label="按状态筛选"><option value="all">全部状态</option></select><select id="outcome-filter" aria-label="按结果筛选"><option value="all">全部结果</option><option value="perfect">10/10 模型全对</option><option value="split">有分歧（1–9 模型全对）</option><option value="majorityWrong">多数错（≤4 模型全对）</option><option value="allWrong">全错（0/20 次对）</option></select><select id="focus-model" aria-label="聚焦模型"><option value="all">聚焦：全部模型</option></select><label class="chk"><input type="checkbox" id="only-wrong" disabled> 只看该模型错题</label></div>
        <div class="controls-row"><input type="search" id="case-search" placeholder="搜索图片 ID / 备注…" aria-label="搜索案例"><select id="case-sort" aria-label="排序"><option value="hard">难 → 易</option><option value="easy">易 → 难</option><option value="id">按 ID</option></select><button type="button" class="mini-btn" id="case-reset">重置</button><span class="case-count" id="case-count">147 / 147 张</span></div>
      </div>
      <div class="panel" style="margin-top:10px"><div class="case-list" id="case-list" aria-label="案例列表"></div></div>
    </div>
    <div class="case-detail" id="case-detail"><div class="empty">正在加载案例…</div></div>
  </div>
  <div class="note" style="margin-top:10px">数据说明：每张图 10 个模型 × 2 轮，共 20 次预测；颜色按与 R3 复核标签是否一致。图片为 512px 宽脱敏版（55 张 512×288、92 张 512×230）。原始逐条记录见 <a href="../raw/round4_results.json">raw/round4_results.json</a>。</div>
</div></section>
<div class="zoom" id="zoom" role="dialog" aria-modal="true" aria-label="放大查看"><img id="zoom-img" alt=""><div class="cap" id="zoom-cap"></div></div>
<div class="toast" id="toast" role="status"></div>
"""


def method_html():
    return """
<section class="section" id="method"><div class="wrap">
  <div class="section-head"><div><div class="kicker">07 — Method & prior work</div><h2>怎么测的，之前做过什么</h2>
  <p class="section-sub">这一轮不是“拍脑袋打分”，而是把 R3 的 147 帧、提示词和评分口径原样搬来，只把模型扩到 10 个。下面把指标、前序工作和本次没做的事写清楚。</p></div></div>
  <div class="method-grid">
    <div class="panel method-card"><h3>指标口径（p50 / p90 / p95 是什么）</h3>
      <div class="metric-defs">
        <div class="mdef"><b>p50 · 中位数</b><span>一半调用快于这个值。它比平均值更不受极端长尾影响，用来描述“典型一次有多快”。</span></div>
        <div class="mdef"><b>p90 · 90 分位</b><span>90% 的调用快于这个值。用来观察常见尾部：产品里用户遇到“比这更慢”的概率约 10%。</span></div>
        <div class="mdef"><b>p95 · 95 分位</b><span>95% 的调用快于这个值，更接近极端长尾；本报告同时给出 p90 和 p95，是因为模型偶发 10s+ 的长尾对在线体验很关键。</span></div>
        <div class="mdef"><b>准确率 / 宏平均</b><span>准确率 = 2 轮合并正确次数 / 294；宏平均 = 5 个端各自准确率再等权平均，避免样本多的端“刷分”。</span></div>
        <div class="mdef"><b>ECE5 / ≥0.9 错答</b><span>ECE 越低，置信度越“说到做到”；≥0.9 且错 = 高置信错误，是线上最危险的放行信号。</span></div>
        <div class="mdef"><b>成本 · 每千张</b><span>按列表价 × token 用量；每千张 = 2 轮调用。不含缓存/折扣/重试；DeepSeek 高峰倍率当前时段未触发。</span></div>
      </div>
      <p class="note" style="margin-top:10px">延迟口径：10 个模型并发、模型内串行、每模型 147 帧 × 2 轮；p50/p90/p95 基于 HTTP 200 调用，反映并发负载下的墙钟，不是单请求隔离延迟。小样本格（carousel 4 帧、dead 7 帧、shop 5 帧）波动大，不作稳定排名。</p></div>
    <div class="panel method-card"><h3>此前做过：提示词优化 & 图片区域裁剪</h3>
      <div class="prior">
        <div class="pcard"><div class="tag">Prompt · 已做过</div><b>dead / loading 清单探针 + 多游戏提示词</b><p>R1 在同一批 4 张 dead 帧上加入“先看返回于 N 秒 / 复活倒计时”清单：qwen3.8 5/8→4/4、DS-base 6/8→4/4、DS-fast 6/8→4/4（qwen3.7 仍弱）；loading 加“暗色原画/无完整 HUD”提示后四模型全对。R2 5 张 dead 帧从 6/20→17/20。R3 把“dead/shop 优先、JCC 先备战/战斗/选秀”写进常规提示。<b>R4 原样使用 R3 提示，没有再加 dead 清单</b>——这是本轮 dead 仍低的原因之一。</p></div>
        <div class="pcard"><div class="tag">Crop · 生产有，评测未做</div><b>按需 ROI：minimap / KDA / TFT / 阵亡</b><p>移动端 <code>QwenMmVisionClient</code> 已支持 <code>source_rects</code> / <code>slot_rois</code>，对局内按需裁小地图、KDA、TFT 状态、阵亡等区域，后端 <code>/vision/analyze</code> 把 <code>crop_geometry</code> 带入提示；但 <b>R3 / R4 评测全部是 512px 宽全图</b>，没有做 ROI 裁剪对照。<b>本轮不能回答“裁剪能救回多少 dead/carousel”</b>；这是下一轮最值得补的 A/B：全图 vs 区域裁剪 × 常规提示 vs dead/选秀清单。</p></div>
      </div>
      <p class="note" style="margin-top:10px"><b>本次没做：</b>没有重做标签审计（沿用 R3 2026-12-21 复核标签）；没有策略建议/主观 rubric；没有 Gemini/Jev 对照（Jev 与 gpt-6-luna-decision 当前 403 RegionError）；没有多帧/视频输入。</p></div>
  </div>
  <div class="cta-band"><div><h3>从“看懂画面”到“给对建议”</h3><p>本报告只覆盖可复现的画面状态理解；策略建议、英雄/强化识别、HUD 数值与长对话需要下一轮任务集。数据、脚本、逐图结果全部可复现。</p></div>
    <div class="links"><a class="btn btn-gold" href="../REPORT.md">完整 REPORT.md ↗</a><a class="btn btn-ghost" href="Round4-Report.pdf">PDF 打印版</a><a class="btn btn-ghost" href="../round4-summary.json">summary.json</a><a class="btn btn-ghost" href="../raw/round4_results.json">raw results</a></div></div>
</div></section>
"""


def page():
    html_out = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>游戏理解，谁更懂这一局？· OpenCode Go Flash + GPT-Luna · Round 04</title>
<meta name="description" content="OpenCode Go 全部 8 个 Flash 模型 + GPT-Luna 的游戏理解（画面状态理解）评测：147 帧、5 端、13 状态、2 轮、2940 次调用。Kimi K3.2 Flash 91.2%% 第一；GPT-6 Luna 84.0%% 第五。">
<meta property="og:title" content="游戏理解，谁更懂这一局？· Round 04">
<meta property="og:description" content="8 Flash + 2 GPT-Luna · 147 帧 · 5 端 · 13 状态 · 逐图 Case Study">
<style>%s</style>
</head>
<body>
<header class="topbar"><div class="wrap"><a class="brand" href="#top"><i></i>金宝 · 游戏理解评测<small>ROUND 04 / 2026.12.25</small></a><nav class="nav"><a href="#leaderboard">总榜</a><a href="#states">状态矩阵</a><a href="#efficiency">效率前沿</a><a href="#luna">GPT-Luna</a><a href="#hard">难样本</a><a href="#cases">Case Study</a><a href="#method">口径</a><a class="nav-cta" href="../REPORT.md">报告 ↗</a></nav></div></header>
%s
%s
%s
%s
%s
%s
%s
%s
%s
<footer><div class="wrap"><div><b>金宝 · Game Understanding Benchmark</b>Round 04 · OpenCode Go Flash + GPT-Luna · 2026-12-25<br>数据：147 帧 / 5 端 / 13 状态 / 10 模型 / 2 轮 · 2,940 次计分调用</div><div class="fine">本报告为对外发布版：图片为 R3 已脱敏 512px 宽截图，不含玩家昵称/聊天/账号信息；逐图结果与脚本可复现。指标与结论仅适用于本轮数据集与 2026-12-25 的模型版本，不构成对策略建议/主观游戏理解的完整评估。<br>对应文件：<a href="../REPORT.md">REPORT.md</a> · <a href="Round4-Report.pdf">PDF 打印版</a> · <a href="../round4-summary.json">round4-summary.json</a> · <a href="../raw/round4_results.json">raw/round4_results.json</a> · <a href="../README.md">README</a></div></div></footer>
<script src="data.js"></script>
<script>%s</script>
</body></html>""" % (CSS, hero_html(), findings_html(), leaderboard_html(), heatmap_html(), charts_html(), luna_html(), hard_cases_html(), case_section_html(), method_html(), JS)
    return html_out


def main():
    site = os.path.join(ROOT, "site")
    os.makedirs(site, exist_ok=True)
    open(os.path.join(site, "data.js"), "w", encoding="utf-8").write(data_js())
    open(os.path.join(site, "index.html"), "w", encoding="utf-8").write(page())
    src_images = os.path.join(ROOT, "images")
    dst_images = os.path.join(site, "images")
    os.makedirs(dst_images, exist_ok=True)
    n = 0
    for c in CASES:
        src = os.path.join(src_images, "r3_" + c["id"] + ".jpg")
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(dst_images, "r3_" + c["id"] + ".jpg"))
            n += 1
    print("WROTE site/index.html, site/data.js, images", n)


if __name__ == "__main__":
    main()
