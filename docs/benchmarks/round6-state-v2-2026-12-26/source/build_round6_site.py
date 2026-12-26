#!/usr/bin/env python3
# Build the Round-6 publication dashboard (state v2, logos, prompts, scenarios) + per-image case study.
import collections
import html
import json
import math
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = json.load(open(os.path.join(ROOT, "round6-summary.json"), encoding="utf-8"))
R = json.load(open(os.path.join(ROOT, "raw", "round6_results.json"), encoding="utf-8"))
MAN = json.load(open(os.path.join(ROOT, "round6-dataset-manifest.json"), encoding="utf-8"))
CSS = open(os.path.join(ROOT, "source", "site.css"), encoding="utf-8").read()
JS = open(os.path.join(ROOT, "source", "site.js"), encoding="utf-8").read()

RANK = S["ranking_acc"]
MODELS = S["models"]
GAMES = ["lol", "lolm", "wzry", "jcc", "jcca"]
GAME_ZH = {"lol": "LoL PC", "lolm": "LOLM", "wzry": "王者荣耀", "jcc": "金铲铲 PC", "jcca": "金铲铲 App"}
GAME_LONG = {"lol": "英雄联盟 PC", "lolm": "英雄联盟手游", "wzry": "王者荣耀", "jcc": "金铲铲 PC", "jcca": "金铲铲 App"}
STATES = ["lobby", "ready", "champ_select", "loading", "laning", "jungle", "teamfight", "shop", "dead", "augment", "carousel", "preparation", "combat", "ended"]
STATE_ZH = {
    "lobby": "大厅", "ready": "准备确认", "champ_select": "选人", "loading": "加载", "laning": "对线/发育",
    "jungle": "刷野/打野", "teamfight": "团战", "shop": "商店", "dead": "阵亡", "augment": "强化选择", "carousel": "共享选秀",
    "preparation": "备战/布阵", "combat": "自动战斗", "ended": "结算", "unknown": "无法判断",
}
MODEL_META = {
    "kimi-k3.2-flash": {"logo": "kimi", "color": "#111827", "display": "Kimi K3.2 Flash", "short": "Kimi K3.2", "family": "flash"},
    "qwen3.8-flash": {"logo": "qwen", "color": "#6757e8", "display": "Qwen3.8 Flash", "short": "Qwen3.8", "family": "flash"},
    "mimo-v2.6-flash": {"logo": "xiaomi", "color": "#ff6900", "display": "MiMo V2.6 Flash", "short": "MiMo 2.6", "family": "flash"},
    "glm-5.3-flash": {"logo": "glm", "color": "#2f5cff", "display": "GLM-5.3 Flash", "short": "GLM-5.3", "family": "flash"},
    "gpt-6-luna": {"logo": "openai", "color": "#10a37f", "display": "GPT-6 Luna", "short": "GPT-6 Luna", "family": "luna"},
    "deepseek-v4.1-flash-fast": {"logo": "deepseek", "color": "#4d6bfe", "display": "DeepSeek V4.1 Flash Fast", "short": "DS Fast", "family": "flash"},
    "deepseek-v4.1-flash": {"logo": "deepseek", "color": "#4d6bfe", "display": "DeepSeek V4.1 Flash", "short": "DS Base", "family": "flash"},
    "minimax-m3.1-flash": {"logo": "minimax", "color": "#e84a5f", "display": "MiniMax M3.1 Flash", "short": "MiniMax 3.1", "family": "flash"},
    "gpt-5.6-luna": {"logo": "openai", "color": "#64748b", "display": "GPT-5.6 Luna", "short": "GPT-5.6 Luna", "family": "luna"},
    "hy4-flash": {"logo": "hy4", "color": "#0052d9", "display": "Hy4.1 Flash", "short": "Hy4", "family": "flash"},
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
            "key": k, "display": meta["display"], "short": meta["short"], "family": meta["family"], "logo": meta.get("logo","openai"), "color": meta.get("color","#334155"),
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
    return "window.R6 = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n"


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
    xmin, xmax = 77.5, 91.5
    ymin, ymax = 900.0, 4300.0

    def X(a):
        return L + (a - xmin) / (xmax - xmin) * pw

    def Y(ms):
        return T + (ms - ymin) / (ymax - ymin) * ph

    out = ['<svg viewBox="0 0 %d %d" role="img" aria-label="准确率与 p50 延迟散点图">' % (W, H)]
    # ideal zone
    out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#0d6e64" opacity=".045" rx="6"/>' % (X(84.5), T, W - Rm - X(84.5), Y(1600) - T))
    out.append(svg_text(W - Rm - 4, T + 17, "更快 · 更准", 10, GOLD, 700, "end"))
    # grid + axes
    for a in [78, 80, 82, 84, 86, 88, 90]:
        out.append('<line x1="%.1f" y1="%s" x2="%.1f" y2="%s" stroke="%s"/>' % (X(a), T, X(a), T + ph, GRID))
        out.append(svg_text(X(a), H - 16, "%d%%" % a, 10, MUTED, 500, "middle"))
    for ms in [1000, 1500, 2000, 2500, 3000, 3500, 4000]:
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
        "kimi-k3.2-flash": (-11, -14, "end"),
        "qwen3.8-flash": (-10, 20, "end"),
        "mimo-v2.6-flash": (-11, -12, "end"),
        "glm-5.3-flash": (-11, 20, "end"),
        "gpt-6-luna": (12, -12, "start"),
        "deepseek-v4.1-flash-fast": (12, -12, "start"),
        "deepseek-v4.1-flash": (-11, 21, "end"),
        "minimax-m3.1-flash": (12, 20, "start"),
        "gpt-5.6-luna": (-11, 20, "end"),
        "hy4-flash": (12, 14, "start"),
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
    xmin, xmax = 0.12, 0.53
    ymin, ymax = 77.0, 92.0

    def X(c):
        return L + (c - xmin) / (xmax - xmin) * pw

    def Y(a):
        return T + (ymax - a) / (ymax - ymin) * ph

    out = ['<svg viewBox="0 0 %d %d" role="img" aria-label="准确率与每千张成本散点图">' % (W, H)]
    out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#0d6e64" opacity=".045" rx="6"/>' % (L, T, X(0.24) - L, Y(86.5) - T))
    out.append(svg_text(L + 10, T + 17, "更省 · 更准", 10, GOLD, 700))
    for c in [0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50]:
        out.append('<line x1="%.1f" y1="%s" x2="%.1f" y2="%s" stroke="%s"/>' % (X(c), T, X(c), T + ph, GRID))
        out.append(svg_text(X(c), H - 16, "$%.2f" % c, 10, MUTED, 500, "middle"))
    for a in [78, 80, 82, 84, 86, 88, 90, 92]:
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
        "hy4-flash": (12, 15, "start"),
        "gpt-6-luna": (12, -12, "start"),
        "mimo-v2.6-flash": (12, 19, "start"),
        "qwen3.8-flash": (-10, -12, "end"),
        "glm-5.3-flash": (12, 19, "start"),
        "deepseek-v4.1-flash": (-11, -12, "end"),
        "gpt-5.6-luna": (-10, 18, "end"),
        "minimax-m3.1-flash": (-10, 19, "end"),
        "kimi-k3.2-flash": (-11, -13, "end"),
        "deepseek-v4.1-flash-fast": (-10, -12, "end"),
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
    xmax = 7000.0

    def X(v):
        return L + min(v, xmax) / xmax * pw

    out = ['<svg viewBox="0 0 %d %d" role="img" aria-label="p50 p90 p95 延迟分布">' % (W, H)]
    for tick in range(0, 7001, 1000):
        out.append('<line x1="%.1f" y1="%s" x2="%.1f" y2="%s" stroke="%s"/>' % (X(tick), T, X(tick), T + ph, GRID))
        out.append(svg_text(X(tick), H - 12, "%dms" % tick if tick else "0", 10, MUTED, 500, "middle"))
    out.append('<line x1="%.1f" y1="%s" x2="%.1f" y2="%s" stroke="%s"/>' % (X(7000), T, X(7000), T + ph, GRID))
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


# ---------- HTML blocks (Round 6) ----------
AUG = json.load(open(os.path.join(ROOT, "raw", "round6_augment_summary.json"), encoding="utf-8"))
PROMPTS = json.load(open(os.path.join(ROOT, "raw", "prompts.json"), encoding="utf-8"))
CALLS = [r for r in R["records"] if r.get("kind") == "call"]
N_INVALID = sum(1 for r in CALLS if not r.get("valid_json"))
N_HTTP = sum(1 for r in CALLS if r.get("http_status") != 200 or r.get("error"))
N_RETRIES = sum(max(0, (r.get("attempts") or 1) - 1) for r in CALLS)
RANK_OF = {k: i for i, k in enumerate(RANK, 1)}
COMMON = S["common_excl_relabel_with_r4"]
COMMON_IMPROVED = sum(1 for k in RANK if COMMON["by_model"][k]["r6_acc"] > COMMON["by_model"][k]["r4_acc"])
COMMON_DELTA = {k: COMMON["by_model"][k]["r6_acc"] - COMMON["by_model"][k]["r4_acc"] for k in RANK}
COMMON_AVG = sum(COMMON_DELTA.values()) / len(COMMON_DELTA)
JUNGLE = S["jungle_results"]


def logo(k, cls="model-logo"):
    m = MODEL_META.get(k, {})
    return f'<span class="{cls}" style="background:{m.get("color", "#334155")}"><img src="../logos/{m.get("logo", "openai")}.svg?v=2" alt=""></span>'


def model_chips():
    return '<div class="model-chip-row">' + "".join(
        f'<span class="model-chip">{logo(k)}<span>{esc(MODEL_META[k]["display"])}</span></span>' for k in RANK) + "</div>"


def hero_html():
    top = MODELS[RANK[0]]
    g6 = MODELS["gpt-6-luna"]
    return f"""
<section class="hero" id="top"><div class="wrap">
  <div class="eyebrow">Jinbao Game Intelligence · Round 06 · 2026.12.26</div>
  <h1>游戏理解，<br><em>谁更懂这一局？</em></h1>
    <p class="lede">8 个 Flash 模型 × GPT-Luna 两档，四游戏五端状态理解 <b>v2</b>：<b>149 帧、14 种状态、2 轮、2,980 次计分调用</b>。从 512px 重度马赛克升级为 <b>1024px 高分辨率 + 轻量模糊脱敏</b>，新增 <b>刷野/打野</b>、模型 Logo、完整提示词与多场景路线图。</p>
  <div class="hero-meta">
    <span class="chip gold">ROUND 06 · 状态理解 v2</span>
    <span class="chip">149 帧 / 5 端 / 14 状态</span>
    <span class="chip">2 轮 × 10 模型</span>
    <span class="chip">0 块状马赛克</span>
    <span class="chip">2026-12-26</span>
  </div>
  <div class="hero-grid">
    <div class="hstat"><div class="k">Top model · accuracy</div><div class="v">{pct(top["acc"])}<small>{esc(MODEL_META[RANK[0]]["short"])}</small></div><div class="d">总准确率 {pct(top["acc"])} · 五端宏平均 {pct(top["macro_endpoint_acc"])}<br>LOLM {pct(top["per_game"]["lolm"]["acc"])} · 王者 {pct(top["per_game"]["wzry"]["acc"])} · JCC {pct(top["per_game"]["jcc"]["acc"])}</div></div>
    <div class="hstat"><div class="k">GPT-6 Luna · rank</div><div class="v">#{g6["rank_acc"]}<small>{esc(MODEL_META["gpt-6-luna"]["short"])}</small></div><div class="d">总准确率 {pct(g6["acc"])} · 宏平均 {pct(g6["macro_endpoint_acc"])}<br>与 DeepSeek V4.1 Flash 并列第 2；dead 100%</div></div>
    <div class="hstat"><div class="k">Scored calls</div><div class="v">2,980</div><div class="d">149 帧 × 2 轮 × 10 模型<br>另有 10 次 warmup（不计分）</div></div>
    <div class="hstat"><div class="k">Jungle · new state</div><div class="v">68.0%<small>pooled</small></div><div class="d">5 帧 / 100 次调用；Qwen3.8 最高 100%<br>2026-12-26 标签更正后重算；LoL PC 为 ARAM 样本，无经典野区</div></div>
  </div>
  <div class="hero-cta">
    <a class="btn btn-gold" href="#leaderboard">查看总榜 →</a>
    <a class="btn btn-ghost" href="#cases">进入 Case Study · 149 张逐图对照</a>
    <a class="btn btn-ghost" href="#prompts">查看完整提示词</a>
    <a class="btn btn-ghost" href="../REPORT.md">阅读完整报告 ↗</a>
  </div>
  {model_chips()}
</div></section>
"""


def findings_html():
    top = MODELS[RANK[0]]
    g6 = MODELS["gpt-6-luna"]
    g56 = MODELS["gpt-5.6-luna"]
    best_j = S["best_by_state"]["jungle"][0]
    worst_j = S["best_by_state"]["jungle"][-1]
    max_k = max(COMMON_DELTA, key=COMMON_DELTA.get)
    return f"""
<section class="section tight"><div class="wrap">
  <div class="findings">
    <div class="finding"><div class="n">01 / QUALITY</div><div class="big">{pct(top["acc"])}</div><div class="t">Kimi K3.2 Flash 第一</div><div class="d">宏平均 {pct(top["macro_endpoint_acc"])}；LOLM {pct(top["per_game"]["lolm"]["acc"])}、JCC {pct(top["per_game"]["jcc"]["acc"])}。GPT-6 Luna 与 DeepSeek V4.1 Flash 同为 {pct(g6["acc"])}，并列第 2。</div></div>
    <div class="finding warn"><div class="n">02 / GPT-LUNA</div><div class="big">{pct(g6["acc"])}</div><div class="t">GPT-6 Luna 升到并列第 2</div><div class="d">GPT-5.6 Luna {pct(g56["acc"])} 第 {g56["rank_acc"]}；GPT-6 dead 100%、JCC {pct(g6["per_game"]["jcc"]["acc"])}，但 GPT-5.6 的 ECE {g56["ece5"]}、高置信错答 {g56["conf89_error"]} 次，校准仍差。</div></div>
    <div class="finding red"><div class="n">03 / JUNGLE · NEW</div><div class="big">68.0%</div><div class="t">刷野识别，小样本 5 帧</div><div class="d">{esc(MODEL_META[best_j[0]]["short"])} 最高 {pct(best_j[1])}，{esc(MODEL_META[worst_j[0]]["short"])} 最低 {pct(worst_j[1])}；最难的 jungle 帧是 LOLM 红 buff e544 与王者 f148（各 9/20）；LOLM 蓝 buff e610 为 20/20。样本仅 5 帧，不作稳定排名；LoL PC 为 ARAM 无经典野区。</div></div>
    <div class="finding"><div class="n">04 / VISUAL UPGRADE</div><div class="big">+{COMMON_AVG*100:.1f}pt</div><div class="t">轻量脱敏 + 1024px：共同帧平均提升</div><div class="d">排除 4 张重新标注的帧后，R4→R6 共同 {COMMON["n_frames"]} 帧：{COMMON_IMPROVED}/10 模型提升；GPT-6 +{COMMON_DELTA["gpt-6-luna"]*100:.1f}pt、MiniMax +{COMMON_DELTA["minimax-m3.1-flash"]*100:.1f}pt；Qwen 持平。提示词同时新增刷野/打野，属合并效果。</div></div>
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
        fam = "GPT-Luna" if meta["family"] == "luna" else "Flash"
        per = []
        for g in GAMES:
            v = m["per_game"][g]["acc"]
            c = "high" if v >= 0.90 else ("low" if v < 0.75 else "")
            per.append('<td><span class="end-mini %s">%s</span></td>' % (c, pct(v)))
        rows.append(
            '<tr class="%s"><td><span class="rank %s">%d</span></td>'
            '<td><div class="model-cell">%s<div><div class="model-name">%s</div><div class="model-id">%s</div></div></div></td>'
            '<td><span class="pill%s">%s</span></td>'
            '<td class="acc-cell"><div class="acc-top"><span class="acc-num">%s</span><span class="acc-count">%d/%d</span></div><div class="acc-bar"><i style="width:%.1f%%"></i></div></td>'
            '<td class="macro-num">%s</td>%s'
            '<td class="lat-cell"><b>%d</b> / %d / %d</td>'
            '<td class="cost-cell">$%.4f</td></tr>' % (
                cls.strip(), rank_cls, i, logo(k), esc(meta["display"]), esc(k), (" luna" if meta["family"] == "luna" else ""), fam,
                pct(m["acc"]), m["ok"], m["n"], m["acc"] * 100, pct(m["macro_endpoint_acc"]), "".join(per),
                m["p50_ms"], m["p90_ms"], m["p95_ms"], m["cost_per_1k"])
        )
    winners = []
    for g in GAMES:
        best = S["best_by_game"][g][0]
        bm = MODELS[best]
        winners.append('<div class="ew"><div class="g">%s</div><div class="w">%s %s</div><div class="v">%s</div><div class="d">%s · 宏平均 %s</div></div>' % (
            esc(GAME_ZH[g]), logo(best), esc(MODEL_META[best]["display"]), pct(bm["per_game"][g]["acc"]), pct(bm["acc"]), pct(bm["macro_endpoint_acc"])))
    return f"""
<section class="section" id="leaderboard"><div class="wrap">
  <div class="section-head"><div><div class="kicker">01 — Leaderboard</div><h2>总榜 <small>149 帧 × 2 轮 / 298 次每模型</small></h2>
  <p class="section-sub">按总准确率排序；宏平均为五端等权平均。R6 使用 1024px 轻量脱敏图，MOBA 提示词新增 <code>jungle</code>；首轮 154 帧经标签审计后收敛为 149 帧（见方法）。与 R4 共同 141 帧的对比仅作合并效果参考。</p></div>
  <div class="side">2,980 scored calls<br>{N_INVALID} invalid JSON · {N_HTTP} HTTP error · {N_RETRIES} retries</div></div>
  <div class="panel"><div class="leaderboard-wrap"><table class="lb"><thead><tr>
    <th>#</th><th>模型</th><th>类型</th><th>准确率</th><th>宏平均</th><th>LoL</th><th>LOLM</th><th>王者</th><th>JCC PC</th><th>JCC App</th><th>p50 / p90 / p95</th><th>$/千张</th>
  </tr></thead><tbody>{"".join(rows)}</tbody></table></div>
  <div class="pad" style="padding-top:12px;padding-bottom:16px"><div class="lb-legend"><span><i></i> Flash 模型</span><span><i style="background:#6b4aa4"></i> GPT-Luna</span><span>Logo = 模型品牌标识</span><span>p50 / p90 / p95 = 延迟分位（并发负载下）</span></div></div></div>
  <div class="end-winners">{"".join(winners)}</div>
</div></section>
"""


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
                cls, bg, fg, esc(MODEL_META[k]["display"]), esc(st), pct(v), MODELS[k]["per_state"][st]["ok"], n, pct(v)))
        rows.append('<tr><td class="state">%s</td>%s</tr>' % (esc(STATE_ZH[st]), "".join(cells)))
    return f"""
<section class="section" id="states"><div class="wrap">
  <div class="section-head"><div><div class="kicker">02 — State heatmap</div><h2>状态 × 模型 <small>14 状态 · 10 模型</small></h2>
  <p class="section-sub">颜色越深越准；金框 = 该行最高。每格为该状态 2 轮合并准确率。样本量：jungle 5 帧、carousel 4 帧、dead 7 帧、shop 5 帧；小格请勿过度解读。</p></div>
  <div class="side">★ 该状态第一<br>jungle 最高 {pct(S["best_by_state"]["jungle"][0][1])}</div></div>
  <div class="panel"><div class="heat-wrap"><table class="hm"><thead><tr><th>状态 / 样本</th>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>
  <div class="hm-legend"><span>低</span><span class="hm-scale"><i style="background:#efb3aa"></i><i style="background:#f0d7a8"></i><i style="background:#b8d8ca"></i><i style="background:#4a9a86"></i><i style="background:#0d6e64"></i></span><span>高</span><span style="margin-left:10px">金框 = 行内最佳</span></div>
  <div class="hm-note"><b>读表：</b>lobby / ready / shop / augment 全对；dead 从 R4 最高 57.1% 提升到 GPT-6 100%；<b>jungle</b>（2026-12-26 标签更正后 5 帧）最高 Qwen3.8 100%、最低 MiMo 40%；<b>carousel</b> 最高 Kimi 50%；preparation 从 Hy4 22.2% 到 DS-base 88.9%；JCC App 仍是最弱端之一。</div>
  </div>
</div></section>
"""


def charts_html():
    fastest = min(RANK, key=lambda k: MODELS[k]["p50_ms"])
    cheapest = min(RANK, key=lambda k: MODELS[k]["cost_per_1k"])
    return f"""
<section class="section" id="efficiency"><div class="wrap">
  <div class="section-head"><div><div class="kicker">03 — Efficiency frontier</div><h2>准确率、延迟与成本 <small>没有单一赢家，只有取舍</small></h2>
  <p class="section-sub">左：准确率 × p50 延迟（越靠右上越好）；右：准确率 × 每千张成本（越靠左上越好）。虚线为对应维度的 Pareto 前沿；气泡颜色区分 Flash / GPT-Luna。</p></div>
  <div class="side">p50 中位数 / p90 90分位 / p95 95分位<br>10 模型并发负载，模型内串行</div></div>
  <div class="chart-grid">
    <div class="panel chart-card"><div class="chart-head"><div><div class="chart-kicker">Speed vs accuracy</div><div class="chart-title">准确率 × p50 延迟</div><div class="chart-sub">越靠右上：更准、更快；虚线为延迟-准确率前沿。</div></div></div>{latency_accuracy_svg()}
      <div class="chart-foot">p50 = 一半调用快于该值。延迟为 10 模型并发、模型内串行的墙钟值，不是单路基线；p50 最快为 {esc(MODEL_META[fastest]["short"])}（{MODELS[fastest]["p50_ms"]}ms），但其准确率为 {pct(MODELS[fastest]["acc"])}。</div></div>
    <div class="panel chart-card"><div class="chart-head"><div><div class="chart-kicker">Cost vs accuracy</div><div class="chart-title">准确率 × 每千张成本</div><div class="chart-sub">越靠左上：更省、更准；虚线为成本-准确率前沿。</div></div></div>{cost_accuracy_svg()}
      <div class="chart-foot">每千张 = 2 轮 × 2 次调用，按列表价与 token 估算；最低成本为 {esc(MODEL_META[cheapest]["short"])}（${MODELS[cheapest]["cost_per_1k"]:.4f}/千张），准确率 {pct(MODELS[cheapest]["acc"])}。</div></div>
    <div class="panel chart-card chart-wide"><div class="chart-head"><div><div class="chart-kicker">Latency distribution</div><div class="chart-title">延迟分布：p50 / p90 / p95</div><div class="chart-sub">深绿 = p50；金色段 = p50→p90；浅红段 = p90→p95。数字为 p50 · p90 · p95（ms）。</div></div></div>{latency_tail_svg()}
      <div class="chart-foot"><b>p50（中位数）</b>：一半调用快于它；<b>p90</b>：90% 调用快于它；<b>p95</b>：95% 调用快于它。三者均基于 HTTP 200 调用；并发负载下受其他模型拖尾影响，不应当作单请求 SLA。</div></div>
  </div>
  <div class="pareto-note">
    <div class="pn"><div class="h">质量前沿 · {esc(MODEL_META[RANK[0]]["short"])}</div><div class="b">{pct(MODELS[RANK[0]]["acc"])} / {pct(MODELS[RANK[0]]["macro_endpoint_acc"])} 宏平均；p50 {MODELS[RANK[0]]["p50_ms"]}ms、${MODELS[RANK[0]]["cost_per_1k"]:.4f}/千张。</div></div>
    <div class="pn"><div class="h">GPT-6 Luna · 质量/成本平衡</div><div class="b">{pct(MODELS["gpt-6-luna"]["acc"])}、p50 {MODELS["gpt-6-luna"]["p50_ms"]}ms、${MODELS["gpt-6-luna"]["cost_per_1k"]:.4f}/千张；在本轮并列第 2。</div></div>
    <div class="pn"><div class="h">成本前沿 · {esc(MODEL_META[cheapest]["short"])}</div><div class="b">${MODELS[cheapest]["cost_per_1k"]:.4f}/千张、{pct(MODELS[cheapest]["acc"])}；成本最低但准确率与校准（ECE {MODELS[cheapest]["ece5"]}）都靠后。</div></div>
  </div>
</div></section>
"""


def luna_html():
    g6 = MODELS["gpt-6-luna"]; g56 = MODELS["gpt-5.6-luna"]
    def mini(m):
        return "".join(f"<div>{STATE_ZH[st]}<b>{pct(m['per_state'][st]['acc'])}</b></div>" for st in ["loading", "teamfight", "dead", "carousel"])
    return f"""
<section class="section" id="luna"><div class="wrap">
  <div class="luna-band">
    <div class="luna-head"><div><div class="kicker">04 — GPT-Luna spotlight</div><h2>GPT-Luna：一个到并列第 2，一个仍校准掉队</h2>
    <p class="section-sub">GPT-6 Luna 总榜第 {g6["rank_acc"]}、宏平均第 {g6["rank_macro"]}；GPT-5.6 Luna 第 {g56["rank_acc"]}。高分辨率 + 轻量脱敏后，两个 Luna 在共同帧上都明显提升，但 GPT-5.6 的过度自信问题没有解决。</p></div>
    <div class="hero-meta" style="margin:0"><span class="chip gold">GPT-6 Luna #{g6["rank_acc"]}</span><span class="chip">GPT-5.6 Luna #{g56["rank_acc"]}</span></div></div>
    <div class="luna-grid">
      <div class="lcard luna-strong"><div class="tag">GPT-6 Luna · #{g6["rank_acc"]}</div><div class="name">{logo("gpt-6-luna")} GPT-6 Luna</div><div class="id">gpt-6-luna · GPT-Luna family</div><div class="big">{pct(g6["acc"])}<small>总准确率</small></div><div class="sub">宏平均 {pct(g6["macro_endpoint_acc"])} · p50 {g6["p50_ms"]}ms · ${g6["cost_per_1k"]:.4f}/千张</div>
        <div class="mini">{mini(g6)}</div>
        <ul><li>dead 100%（14/14）、JCC {pct(g6["per_game"]["jcc"]["acc"])}、LOLM {pct(g6["per_game"]["lolm"]["acc"])}；JCCA {pct(g6["per_game"]["jcca"]["acc"])} 仍偏弱。</li><li>高置信错答 {g6["conf89_error"]} 次、ECE {g6["ece5"]}；准确率并列第 2，但校准不如 DS-base（ECE {MODELS["deepseek-v4.1-flash"]["ece5"]}）。</li><li>与 R4 共同 141 帧相比 +{COMMON_DELTA["gpt-6-luna"]*100:.1f}pt，是本次视觉升级中提升最大的模型之一。</li></ul></div>
      <div class="lcard luna-weak"><div class="tag">GPT-5.6 Luna · #{g56["rank_acc"]}</div><div class="name">{logo("gpt-5.6-luna")} GPT-5.6 Luna</div><div class="id">gpt-5.6-luna · GPT-Luna family</div><div class="big">{pct(g56["acc"])}<small>总准确率</small></div><div class="sub">宏平均 {pct(g56["macro_endpoint_acc"])} · p50 {g56["p50_ms"]}ms · ${g56["cost_per_1k"]:.4f}/千张</div>
        <div class="mini">{mini(g56)}</div>
        <ul><li>carousel 0%、preparation {pct(g56["per_state"]["preparation"]["acc"])}、JCCA {pct(g56["per_game"]["jcca"]["acc"])}；但 teamfight 100%、combat 100%。</li><li>高置信错答 {g56["conf89_error"]} 次、ECE {g56["ece5"]}；错误时平均置信度 {g56["wrong_conf_mean"]}，比 GPT-6 更危险。</li><li>价格 ${g56["cost_per_1k"]:.4f}/千张，约为 GPT-6 的两倍；如果只选一个 Luna，选 GPT-6。</li></ul></div>
      <div class="luna-compare"><div class="chart-kicker">Key states · Luna vs Flash</div><table><thead><tr><th>状态</th><th>GPT-6</th><th>GPT-5.6</th><th>Kimi</th><th>Qwen3.8</th><th>GLM</th></tr></thead><tbody>{"".join('<tr><td>%s</td>%s</tr>' % (esc(STATE_ZH[st]), "".join('<td class="%s">%s</td>' % ("good" if MODELS[k]["per_state"].get(st, {}).get("acc", 0) >= 0.9 else ("bad" if MODELS[k]["per_state"].get(st, {}).get("acc", 0) < 0.6 else ""), pct(MODELS[k]["per_state"].get(st, {}).get("acc", 0))) for k in ["gpt-6-luna", "gpt-5.6-luna", "kimi-k3.2-flash", "qwen3.8-flash", "glm-5.3-flash"])) for st in ["loading", "teamfight", "dead", "carousel", "laning", "preparation"])}</tbody></table>
        <div class="luna-conclusion"><b>结论：</b>GPT-6 Luna 已进入第一梯队（并列第 2），不再是 R4 那个“第 5 的对照项”；但 Kimi 仍以 {pct(MODELS[RANK[0]]["acc"])} 领先。GPT-5.6 准确率第 {g56["rank_acc"]}、校准更差、价格更高，不建议作为状态理解主模型。若用 Luna，优先 GPT-6，并配合置信度阈值使用。</div></div>
    </div>
  </div>
</div></section>
"""


def whatsnew_html():
    return f"""
<section class="section" id="whatsnew"><div class="wrap">
  <div class="section-head"><div><div class="kicker">00 — What's new in Round 6</div><h2>这一轮，改了什么 <small>更清晰、更有辨识度、更透明</small></h2>
  <p class="section-sub">不是把 R4 的图换一批就重发：从数据、标注、视觉到任务边界都做了升级，并把未完成的部分明确写出来。</p></div>
  <div class="side">1024px · 149 帧 · 14 状态<br>0 块状马赛克 · 10 个模型 Logo</div></div>
  <div class="audit-grid">
    <div class="audit-card"><div class="tagline">01 / LOGOS</div><h4>每个模型都有品牌 Logo</h4><p>排行榜、Case Study 逐图模型列、难样本、海报与 README 统一使用模型品牌标识。<b>2026-12-26 图标校正</b>：Qwen / DeepSeek / MiniMax 改白色填充（原品牌色贴同色底看不清）；GLM 用 Z.ai 的 Z 标；Hy4.1 用腾讯混元标；MiMo 用 MiMo 字标，不再用小米 mi 代用。来源见 <code>logos/README.md</code>。</p>{model_chips()}</div>
    <div class="audit-card"><div class="tagline">02 / VISUAL</div><h4>1024px + 轻量模糊，不再重马赛克</h4><p>145 张原图从 1920×1080 / 3200×1440 重新导出为 1024px 宽；旧的重块马赛克改为只在昵称/聊天等 PII 区域做轻量高斯模糊，保留 HUD、图标、英雄与战场细节。替换了 2 张只剩 512px 重马赛克的旧选人帧。</p></div>
    <div class="audit-card"><div class="tagline">03 / JUNGLE</div><h4>新增刷野/打野，并做了两轮标签审计</h4><p>MOBA 标签加入 <code>jungle</code>（口径：英雄在普通峡谷模式野区攻击野怪）。首轮 8 个候选帧经复核后，剔除 3 个 LoL 团战/阵亡帧与 2 个王者河道帧，4 张原标 laning 的野区营地帧复核改为 jungle。<b>2026-12-26 追加复核</b>：<code>lolm_e315</code> / <code>lolm_e434</code> 实为复活出门，并非攻击野怪，由 jungle 改回 laning。最终 <b>5 帧 jungle</b>：王者 3、LOLM 2；预测不变、correct 重算。LoL PC 当前是 ARAM 样本，无经典野区。</p></div>
    <div class="audit-card"><div class="tagline">04 / TRANSPARENCY</div><h4>提示词、场景矩阵与未完成项</h4><p>完整 system / MOBA / JCC / JCCA 提示词与 R5 清单都在看板与 <a href="../PROMPTS.md">PROMPTS.md</a>；新增 10 类场景可行性矩阵，并跑通 <b>强化符文识别</b> 118 例 × 5 模型 pilot。其余场景按数据可得性排期，不拿“计划”冒充结果。</p></div>
  </div>
</div></section>
"""


def coverage_html():
    COV = S["dataset"]["coverage"]
    states = STATES
    head = "".join(f"<th>{esc(GAME_ZH[g])}</th>" for g in GAMES)
    rows = []
    for st in states:
        cells = []
        for g in GAMES:
            n = COV[g].get(st, 0)
            if n:
                cells.append(f'<td class="yes">{n}</td>')
            elif st == "jungle" and g == "lol":
                cells.append('<td class="no" title="LoL PC 当前 ARAM 样本无经典野区">N/A</td>')
            else:
                cells.append('<td class="no">—</td>')
        cls = ' class="new"' if st == "jungle" else ""
        rows.append(f'<tr{cls}><td>{esc(STATE_ZH[st])} <small>{esc(st)}</small></td>{"".join(cells)}</tr>')
    return f"""
<section class="section" id="coverage"><div class="wrap">
  <div class="section-head"><div><div class="kicker">05 — State coverage audit</div><h2>各游戏还缺什么状态 <small>先看覆盖，再谈分数</small></h2>
  <p class="section-sub">R6 的 149 帧覆盖 14 个状态。下表是每端每状态的真实帧数；空白不代表“模型不行”，而是“本轮没测”。jungle 行高亮。</p></div>
  <div class="side">149 帧 / 5 端<br>14 状态</div></div>
  <div class="panel"><div style="overflow:auto"><table class="coverage-table"><thead><tr><th>状态 / 端</th>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>
  <div class="legend-inline"><span><b>N/A</b> = 当前样本模式不适用（LoL PC 为 ARAM 类，无经典野区）</span><span><b>—</b> = 本轮未收录</span><span>数字 = 帧数（每帧 2 轮）</span></div></div>
  <div class="audit-grid" style="margin-top:14px">
    <div class="audit-card"><div class="tagline">本轮已补</div><h4>jungle：5 帧（王者 3 / LOLM 2）</h4><p>最终保留：王者 <code>wz_f116</code>（蓝区）、<code>wz_f124</code>、<code>wz_f148</code>；LOLM <code>lolm_e610</code>（蓝 buff）、<code>lolm_e544</code>（红 buff）。其中 4 张原标 laning 的野区营地帧（f124/f148/e610/e544）复核改为 jungle；首轮 3 帧新候选中仅 <code>wz_f116</code> 保留为 jungle，<code>lolm_e315</code> / <code>lolm_e434</code> 为复活出门，2026-12-26 改回 laning。<b>LoL PC 当前为 ARAM 样本，无经典野区</b>，因此不强行造 LoL jungle 标签。</p></div>
    <div class="audit-card"><div class="tagline">下一批优先补</div><h4>recall / objective / shop / loading</h4><p><b>MOBA</b>：recall（回城读条）、objective（小龙/大龙/暴君/主宰/先锋）、WZ &amp; LOLM 的 shop。<b>LoL PC</b>：lobby / ready / ended。<b>JCC PC</b>：loading。都是清晰可标注、且有产品价值的下一批。</p></div>
    <div class="audit-card"><div class="tagline">不建议硬塞</div><h4>JCC 的 jungle / shop、赛季/版本</h4><p>JCC 的商店已并入 preparation，强行拆 shop 会与备战重叠；赛季/版本通常不在单帧游戏画面里，建议做“带元数据的上下文问答”，不要伪装成纯截图识别。低优先：spectate / reconnect / pause。</p></div>
  </div>
</div></section>
"""


def prompts_html():
    def card(tag, title, key, open_=False):
        return f'<details class="prompt-card" {"open" if open_ else ""}><summary><span class="ptag">{esc(tag)}</span>{esc(title)}</summary><pre class="prompt-block">{esc(PROMPTS[key])}</pre></details>'
    return f"""
<section class="section" id="prompts"><div class="wrap">
  <div class="section-head"><div><div class="kicker">06 — Prompt transparency</div><h2>把提示词摊开给你看 <small>模型到底被问了什么</small></h2>
  <p class="section-sub">R6 的 MOBA prompt 在 R3 基础上把「打野」从 laning 中拆出，新增 <code>jungle</code> 定义与优先级；JCC / JCCA 与 R3 相同。完整文件见 <a href="../PROMPTS.md">PROMPTS.md</a>。</p></div>
  <div class="side">system + 3 个 user prompt<br>+ R5 checklist 参考</div></div>
  <p class="prompt-note"><b>状态键说明：</b>以下提示词代码块是模型实际收到的原文，状态键保留英文机器键；报告正文、看板筛选与 Case Study 的可见状态名统一用中文。</p>
  <div class="prompt-grid">
    {card("SYSTEM", "系统提示词（所有模型相同）", "system")}
    {card("MOBA", "MOBA 状态判定提示词 · 含 jungle（LoL / LOLM / 王者）", "moba", True)}
    {card("JCC PC", "金铲铲 PC 提示词", "jcc")}
    {card("JCC APP", "金铲铲 App 提示词", "jcca")}
    {card("R5", "R5 状态判定清单（未用于 R6 主表）", "moba_check")}
    {card("R5 · ROI", "R5 ROI 局部图前缀", "roi_prefix")}
  </div>
  <p class="prompt-note">提示词刻意保留“状态优先级”（augment &gt; shop &gt; dead &gt; ready &gt; champ_select &gt; loading &gt; teamfight &gt; jungle &gt; laning），让模型按“当前最显著 UI 状态”作答。R6 主表<b>没有</b>启用 R5 checklist，以保持与 R4/R3 的可比性；R5 清单仅作后续 A/B 参考。<br><b>注：</b>prompt 中“部分文字/头像/聊天可能被马赛克遮挡”是沿用 R3 的措辞；R6 图像实际使用轻量高斯模糊。为保持与 R4 的可比性未改这句话，特此说明。</p>
</div></section>
"""


def scenarios_html():
    au = AUG["models"]
    rows = [
        ("状态识别", "live", "R6 已跑", "149 帧 × 10 模型 × 2 轮；14 状态（含 jungle）。"),
        ("强化符文识别", "pilot", "R6 pilot 已跑", "118 例 × 5 模型 × 1 轮；读三选一强化名，集合/顺序/部分分。"),
        ("英雄识别", "next", "待扩样", "已有 1 个 seed（loading 页 10 英雄称号）；建议扩 20 例 loading / champ_select，允许称号与英雄名别名。"),
        ("装备识别", "next", "待标注", "schema 已有 equipment-recognition 思路；真值优先来自日志 me.items / 商店，不靠模型自标；先做 10–20 例商店/结算帧。"),
        ("游戏模式识别", "next", "待补多样本", "当前 LoL 样本为 ARAM、JCC 为标准模式，模式方差不足；需补 5 种模式 × 10 帧，真值来自采集元数据。"),
        ("HUD / 场景读数", "next", "有 3 个 seed", "读 clock / score / KDA / level / gold；字段级比对；已有 tools/eval/cases 3 例，先扩到 20 例。"),
        ("决策建议", "next", "需 rubric + 裁判", "无唯一答案；沿用 strategy-advice 的 4 维 rubric（可执行 / 针对 / 证据一致 / 像人说话），人工+judge 双评，单独成表，不混入准确率。"),
        ("聊天转写", "next", "链路已有", "已有聊天区裁切 + OCR 链路；按 CER 评估，阈值建议 5%。"),
        ("赛季 / 版本", "meta", "不建议纯单帧", "单帧通常看不到赛季/版本；建议给 patch/season 元数据的上下文问答，或专门 UI 截图。"),
        ("多帧 / 时序", "next", "待建", "“刚才发生了什么 / 下一步做什么”需要视频或多帧；可与决策建议一起做。"),
    ]
    tr = "".join(f'<tr><td class="sc-name">{esc(n)}</td><td><span class="sc-status {st}">{esc(lbl)}</span></td><td>{esc(desc)}</td></tr>' for n, st, lbl, desc in rows)
    aug_rows = []
    for k in AUG["ranking"]:
        m = au[k]
        aug_rows.append(f'<tr><td>{logo(k)} {esc(MODEL_META[k]["display"])}</td><td><b>{m["partial"]*100:.1f}%</b></td><td>{m["all3"]}/{m["n"]}</td><td>{m["valid_json"]}/{m["n"]}</td><td>{m["p50_ms"]}ms</td></tr>')
    return f"""
<section class="section" id="scenarios"><div class="wrap">
  <div class="section-head"><div><div class="kicker">07 — Beyond state recognition</div><h2>从“状态识别”到多场景评测 <small>能加什么、先加什么、哪些不能硬加</small></h2>
  <p class="section-sub">状态识别只是画面理解的第一层。我们按“数据是否可得、真值是否可靠、评分是否客观”把候选场景分成 已跑 / pilot / 待补 / 需元数据，而不是把所有问题都塞进一个准确率。</p></div>
  <div class="side">10 类场景<br>1 个新 pilot · 强化符文 118 例</div></div>
  <div class="panel"><div style="overflow:auto"><table class="scenario-table"><thead><tr><th>场景</th><th>状态</th><th>当前情况 / 说明</th></tr></thead><tbody>{tr}</tbody></table></div></div>
  <div class="panel" style="margin-top:14px"><div class="pad">
    <div class="chart-kicker">New pilot · 强化符文（augment）识别</div>
    <h3 style="margin:6px 0 4px;font-size:16px">读三选一：118 例 × 5 模型 × 1 轮，Qwen3.8 最强</h3>
    <p class="section-sub" style="margin:0 0 10px">输入一张海克斯/强化三选一截图，输出从左到右三个强化名称；按 3 个位置逐项计分（部分分 = 命中/3），并记录 exact-set 与合法 JSON。真值来自对局日志，不来自模型。</p>
    <div style="overflow:auto"><table class="scenario-table"><thead><tr><th>模型</th><th>部分分</th><th>3/3 全对</th><th>合法 JSON</th><th>p50</th></tr></thead><tbody>{"".join(aug_rows)}</tbody></table></div>
    <p class="prompt-note">pilot 结论：强化识别明显比状态识别更“饱和”（前三名 ≥92.7% 部分分），但 <b>Kimi 有 8/118 非法 JSON</b>、GLM 只有 63/118 全对；说明“识别准”与“格式稳”是两件事。该 pilot 仅 5 模型、1 轮，不外推为总榜；完整记录见 <a href="../raw/round6_augment_results.json">round6_augment_results.json</a>。</p>
  </div></div>
  <div class="audit-grid" style="margin-top:14px">
    <div class="audit-card"><div class="tagline">推荐顺序</div><h4>先做“可验证”的，再做“主观”的</h4><p>① 强化（已 pilot）→ ② 装备 / 英雄 / HUD 读数（有客观真值）→ ③ 游戏模式（补多样本）→ ④ 决策建议（rubric + 裁判校准）→ ⑤ 赛季/版本（带元数据的上下文任务）。</p></div>
    <div class="audit-card"><div class="tagline">为什么不把所有场景混成一个分数</div><h4>任务性质不同，不能平均</h4><p>状态/装备/英雄/读数有客观真值；决策建议是开放式 rubric；赛季/版本依赖外部元数据。混在一起会制造“总分幻觉”，所以分任务报告，策略类不进准确率主表。</p></div>
    <div class="audit-card"><div class="tagline">下一步最小闭环</div><h4>装备 10–20 例 + 英雄 20 例 + 模式 30 例</h4><p>先补可客观判定的样本，再给决策建议做 10 个情境的双评校准；赛季/版本先做带元数据的对照实验。所有新用例遵守“按对局划分、真值不来自模型”的规则。</p></div>
  </div>
</div></section>
"""


def hard_cases_html():
    cards = []
    for h in S["hard_images"][:8]:
        c = CASE_BY_ID[h["id"]]
        top_preds = sorted(h["pred_counts"].items(), key=lambda kv: -kv[1])[:3]
        preds = " · ".join("%s ×%d" % (STATE_ZH.get(k, k), v) for k, v in top_preds)
        cards.append('<button type="button" class="hard-card" data-open-case="%s"><div class="img"><img loading="lazy" src="../images/r6_%s.jpg" alt="%s"><span class="score">%d/10 模型全对</span></div><div class="meta"><div class="row"><span class="gold">%s <span class="mono" style="font-weight:400;font-size:9px;color:#98a1ae">%s</span></span><span class="game">%s</span></div><div class="id">%s · %d/20 次正确</div><div class="preds">%s</div><div class="cta">查看 10 模型逐轮结果 →</div></div></button>' % (
            esc(h["id"]), esc(h["id"]), esc(h["id"]), c["ok_models"], esc(STATE_ZH.get(h["label"], h["label"])), esc(h["label"]), esc(GAME_ZH[h["game"]]), esc(h["id"]), h["ok"], esc(preds)))
    side = " · ".join(f"{h['id']} {h['ok']}/20" for h in S["hard_images"][:4])
    return f"""
<section class="section" id="hard"><div class="wrap">
  <div class="section-head"><div><div class="kicker">08 — Hard cases</div><h2>最难的 8 张图 <small>10 模型 × 2 轮 = 20 次/图</small></h2>
  <p class="section-sub">按全模型正确调用数排序。点击任意卡片进入 Case Study，查看每个模型的两轮预测、置信度与耗时。</p></div>
  <div class="side">{esc(side)}</div></div>
  <div class="hard-grid">{"".join(cards)}</div>
</div></section>
"""


def case_section_html():
    return """
<section class="section" id="cases"><div class="wrap">
  <div class="section-head"><div><div class="kicker">09 — Case study</div><h2>逐图 Case Study <small>149 张 · 10 模型 · 每图 2 轮</small></h2>
  <p class="section-sub">左侧选图，右侧看大图与全部 10 个模型的逐轮结果。支持按端、状态、结果、模型筛选与搜索；<b>←/→</b> 翻页，点击图片放大，复制链接可分享单图案例。模型列带品牌 Logo，列表中的小图标也按模型区分。</p></div>
  <div class="side">绿色 ✓ = 与审计后标注一致<br>红色 ✗ = 误判</div></div>
  <div class="cases-shell">
    <div>
      <div class="case-controls">
        <div class="controls-row"><div class="seg" id="game-seg"><button type="button" class="on" data-game="all">全部</button><button type="button" data-game="lol">LoL PC</button><button type="button" data-game="lolm">LOLM</button><button type="button" data-game="wzry">王者</button><button type="button" data-game="jcc">金铲铲 PC</button><button type="button" data-game="jcca">金铲铲 App</button></div></div>
        <div class="controls-row"><select id="state-filter" aria-label="按状态筛选"><option value="all">全部状态</option></select><select id="outcome-filter" aria-label="按结果筛选"><option value="all">全部结果</option><option value="perfect">10/10 模型全对</option><option value="split">有分歧（1–9 模型全对）</option><option value="majorityWrong">多数错（≤4 模型全对）</option><option value="allWrong">全错（0/20 次对）</option></select><select id="focus-model" aria-label="聚焦模型"><option value="all">聚焦：全部模型</option></select><label class="chk"><input type="checkbox" id="only-wrong" disabled> 只看该模型错题</label></div>
        <div class="controls-row"><input type="search" id="case-search" placeholder="搜索图片 ID / 备注…" aria-label="搜索案例"><select id="case-sort" aria-label="排序"><option value="hard">难 → 易</option><option value="easy">易 → 难</option><option value="id">按 ID</option></select><button type="button" class="mini-btn" id="case-reset">重置</button><span class="case-count" id="case-count">149 / 149 张</span></div>
      </div>
      <div class="panel" style="margin-top:10px"><div class="case-list" id="case-list" aria-label="案例列表"></div></div>
    </div>
    <div class="case-detail" id="case-detail"><div class="empty">正在加载案例…</div></div>
  </div>
<div class="note" style="margin-top:10px">数据说明：每张图 10 个模型 × 2 轮，共 20 次预测；颜色按 R6 审计后标签。图片为 1024px 宽、轻量高斯模糊脱敏版（不是块状马赛克）；旧版 512px 重马赛克图不再用于 R6 展示。首轮 154 帧经标签审计后为 149 帧（剔除 5 张、重标 4 张）；2026-12-26 再复核：2 帧复活出门（lolm_e315 / lolm_e434）由 jungle 改回 laning，最终 jungle 5 帧，预测未重跑、分数重算。原始逐条记录见 <a href="../raw/round6_results.json">raw/round6_results.json</a>。</div>
</div></section>
<div class="zoom" id="zoom" role="dialog" aria-modal="true" aria-label="放大查看"><img id="zoom-img" alt=""><div class="cap" id="zoom-cap"></div></div>
<div class="toast" id="toast" role="status"></div>
"""


def method_html():
    top = MODELS[RANK[0]]
    return f"""
<section class="section" id="method"><div class="wrap">
  <div class="section-head"><div><div class="kicker">10 — Method & prior work</div><h2>怎么测的，哪些地方还不足</h2>
  <p class="section-sub">这一轮不是“拍脑袋打分”，而是把 R4 的 145 张原图重制、补 1 张高清选人帧、加 5 帧 jungle（经 2026-12-26 复核更正），再按审计后的标签重算 2,980 次调用。下面把口径、标签审计、前序工作和没做的事写清楚。</p></div></div>
  <div class="method-grid">
    <div class="panel method-card"><h3>指标口径（p50 / p90 / p95 是什么）</h3>
      <div class="metric-defs">
        <div class="mdef"><b>p50 · 中位数</b><span>一半调用快于这个值。它比平均值更不受极端长尾影响，用来描述“典型一次有多快”。</span></div>
        <div class="mdef"><b>p90 · 90 分位</b><span>90% 的调用快于这个值。用来观察常见尾部：产品里用户遇到“比这更慢”的概率约 10%。</span></div>
        <div class="mdef"><b>p95 · 95 分位</b><span>95% 的调用快于这个值，更接近极端长尾；本报告同时给出 p90 和 p95。</span></div>
        <div class="mdef"><b>准确率 / 宏平均</b><span>准确率 = 2 轮合并正确次数 / 298；宏平均 = 5 个端各自准确率再等权平均，避免样本多的端“刷分”。</span></div>
        <div class="mdef"><b>ECE5 / ≥0.9 错答</b><span>ECE 越低，置信度越“说到做到”；≥0.9 且错 = 高置信错误，是线上最危险的放行信号。</span></div>
        <div class="mdef"><b>成本 · 每千张</b><span>按列表价 × token 用量；每千张 = 2 轮调用。不含缓存/折扣/重试；价格为 2026-12-26 评估配置。</span></div>
      </div>
      <p class="note" style="margin-top:10px">延迟口径：10 个模型并发、模型内串行、每模型 149 帧 × 2 轮；p50/p90/p95 基于 HTTP 200 调用，反映并发负载下的墙钟，不是单请求隔离延迟。小样本格（jungle 5 帧、carousel 4 帧、dead 7 帧、shop 5 帧）波动大，不作稳定排名。</p></div>
    <div class="panel method-card"><h3>R6 数据与标签审计：我们改了什么</h3>
      <div class="prior">
        <div class="pcard"><div class="tag">Image · 重制</div><b>从原图重出 1024px，轻量模糊替代重马赛克</b><p>145 张原图来自 1920×1080 / 3200×1440 源文件，统一导出 1024px 宽；旧 PII 区域改用 Gaussian blur（半径 11），保留 HUD/英雄/战场细节。替换了 2 张只剩 512px 重马赛克的旧选人帧（cs03/cs04 → 高清 cs05）。</p></div>
        <div class="pcard"><div class="tag">Label · 审计</div><b>首轮 154 → 149 帧；4 张 laning 重标 jungle；2 帧 jungle 改回 laning</b><p>首轮尝试的 3 张 LoL jungle 实为团战/阵亡，2 张王者河道帧不明确，已剔除；<code>wz_f124</code> / <code>wz_f148</code> / <code>lolm_e610</code> / <code>lolm_e544</code> 明确是红/蓝 buff 营地，从 laning 改为 jungle。<b>2026-12-26 复核更正</b>：<code>lolm_e315</code> / <code>lolm_e434</code> 是复活出门，不是在野区攻击野怪，由 jungle 改回 laning（最终 jungle 5 帧、laning 15 帧）。模型预测未变，仅按更正后的标签重算正确性；原始首轮日志保留在 <code>raw/round6-eval.log</code>（本地保留）。</p></div>
        <div class="pcard"><div class="tag">Mode · 限制</div><b>LoL PC 当前是 ARAM 样本，没有经典野区</b><p>R3/R4 的 LoL PC 帧来自 ARAM/海克斯大乱斗（notes 明确为 ARAM），没有 Summoner's Rift 野区营地。因此本轮 jungle 只覆盖 LOLM（2 帧）与王者荣耀（3 帧）；LoL PC 的 jungle 标 N/A，不硬造标签。要测 LoL SR 野区，需要另采 SR 对局。</p></div>
        <div class="pcard"><div class="tag">Prompt · 变更</div><b>MOBA prompt 新增刷野/打野 与优先级</b><p>把“打野”从 laning 描述中拆出，新增 <code>jungle</code> 定义；优先级变为 augment &gt; shop &gt; dead &gt; ready &gt; champ_select &gt; loading &gt; teamfight &gt; jungle &gt; laning。R5 checklist 未启用，完整提示词见 <a href="../PROMPTS.md">PROMPTS.md</a>。</p></div>
      </div></div>
  </div>
  <div class="panel method-card" style="margin-top:14px"><h3>和 R4 比，视觉升级带来什么</h3>
    <p class="section-sub" style="margin-top:0">排除 4 张重新标注的帧，R4 与 R6 在共同 141 帧上的准确率对比。注意：R6 同时改了图片、加了 jungle 提示词，因此这是<b>合并效果</b>，不能单独归因于“去马赛克”。</p>
    <div style="overflow:auto"><table class="scenario-table"><thead><tr><th>模型</th><th>R4（512px 重马赛克）</th><th>R6（1024px 轻模糊）</th><th>Δ</th></tr></thead><tbody>{"".join('<tr><td>%s %s</td><td>%s</td><td>%s</td><td><b>%+.1fpt</b></td></tr>' % (logo(k), esc(MODEL_META[k]["display"]), pct(COMMON["by_model"][k]["r4_acc"]), pct(COMMON["by_model"][k]["r6_acc"]), COMMON_DELTA[k]*100) for k in RANK)}</tbody></table></div>
    <p class="note" style="margin-top:10px">{COMMON_IMPROVED}/10 模型提升，平均 {COMMON_AVG*100:+.1f}pt；Qwen 持平；dead 从 R4 最高 57.1% 提升到 GPT-6 100%，说明“看清 UI”确实影响判断。但 R6 的 14 状态与 R4 的 13 状态不可直接比总榜。</p></div>
  <div class="panel method-card" style="margin-top:14px"><h3>前序工作（R4 / R5）与本次没做的事</h3>
    <div class="prior">
      <div class="pcard"><div class="tag">R4 · 2026-12-25</div><b>10 模型 × 147 帧 × 13 状态</b><p>8 个 Flash + GPT-Luna 两档的首轮横评；Kimi 91.2% 第一、GPT-6 84.0% 第 5、GPT-5.6 78.2% 第 9。R6 重制其 145 张原图并修正标签；旧报告仍作为历史版本保留（<a href="https://github.com/YuanCao1996/dsh-game-jinbao/blob/main/docs/benchmarks/round4-flash-luna-2026-12-25/REPORT.md">R4 归档</a>）。</p></div>
      <div class="pcard"><div class="tag">R5 · 2026-12-25</div><b>Prompt checklist × ROI 裁剪 A/B</b><p>5 模型、2 轮：checklist 使 pooled 87.3→88.2%，但 ended −4.5pt；ROI 局部图子集 35 帧上 ROI+checklist 比 full+checklist 低 3.7pt，ROI v1 不成立。结论：checklist 按模型启用，ROI 需“全图 + inset”再验证（<a href="https://github.com/YuanCao1996/dsh-game-jinbao/blob/main/docs/benchmarks/round5-roi-prompt-2026-12-25/REPORT.md">R5 归档</a>）。</p></div>
      <div class="pcard"><div class="tag">Multi-scenario · pilot</div><b>强化符文识别 118 例 × 5 模型</b><p>Qwen3.8 部分分 96.6% 最高，Kimi 92.7%（但 8 例非法 JSON）、MiMo 92.7%、GPT-6 84.5%、GLM 78.3%。其余场景（英雄/装备/模式/HUD/决策/赛季）的可行性与数据缺口见 <a href="../SCENARIOS.md">SCENARIOS.md</a>。</p></div>
      <div class="pcard"><div class="tag">本次没做</div><b>边界写清楚</b><p>没有重训/微调模型；没有多帧/视频；没有决策建议的裁判校准；没有 LoL Summoner's Rift 野区样本；没有把 5 模型 augment pilot 外推为全模型排名；没有重跑 R4/R5 的旧数字。</p></div>
    </div></div>
  <div class="cta-band"><div><h3>从“看懂画面”到“给对建议”</h3><p>状态识别、强化识别已跑；英雄/装备/模式/HUD 读数有明确的数据补齐路径；决策建议与赛季/版本单独设计。数据、脚本、逐图结果全部可复现。</p></div>
    <div class="links"><a class="btn btn-gold" href="../REPORT.md">完整 REPORT.md ↗</a><a class="btn btn-ghost" href="Round6-Report.pdf">PDF 打印版</a><a class="btn btn-ghost" href="../round6-summary.json">summary.json</a><a class="btn btn-ghost" href="../raw/round6_results.json">raw results</a></div></div>
</div></section>
"""


def page():
    html_out = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>游戏理解，谁更懂这一局？· Round 06 · 状态理解 v2</title>
<meta name="description" content="8 个 Flash 模型 + GPT-Luna 的游戏理解评测 Round 6：149 帧、5 端、14 状态（新增刷野/打野，2026-12-26 标签更正后 5 帧）、1024px 轻量脱敏、模型 Logo、完整提示词、强化符文 pilot。Kimi 91.3% 第一。">
<meta property="og:title" content="游戏理解，谁更懂这一局？· Round 06">
<meta property="og:description" content="149 帧 · 5 端 · 14 状态 · 1024px 轻量脱敏 · 模型 Logo · 完整提示词 · 强化符文 pilot">
<style>{CSS}</style>
</head>
<body>
<header class="topbar"><div class="wrap"><a class="brand" href="#top"><i></i>金宝 · 游戏理解评测<small>ROUND 06 / 2026.12.26</small></a><nav class="nav"><a href="#leaderboard">总榜</a><a href="#states">状态矩阵</a><a href="#coverage">覆盖审计</a><a href="#scenarios">多场景</a><a href="#prompts">提示词</a><a href="#luna">GPT-Luna</a><a href="#cases">Case Study</a><a href="#method">口径</a><a class="nav-cta" href="../REPORT.md">报告 ↗</a></nav></div></header>
{hero_html()}
{findings_html()}
{whatsnew_html()}
{leaderboard_html()}
{heatmap_html()}
{charts_html()}
{coverage_html()}
{luna_html()}
{scenarios_html()}
{prompts_html()}
{hard_cases_html()}
{case_section_html()}
{method_html()}
<footer><div class="wrap"><div><b>金宝 · Game Understanding Benchmark</b>Round 06 · 状态理解 v2 · 2026-12-26<br>数据：149 帧 / 5 端 / 14 状态 / 10 模型 / 2 轮 · 2,980 次计分调用</div><div class="fine">本报告为对外发布版：图片为 1024px 宽、轻量高斯模糊脱敏截图，不含玩家昵称/聊天/账号信息；逐图结果与脚本可复现。指标与结论仅适用于本轮数据集与 2026-12-26 的模型版本；LoL PC 当前为 ARAM 样本，不含经典野区；强化符文为 5 模型 pilot，不代表全模型排名。<br>对应文件：<a href="../REPORT.md">REPORT.md</a> · <a href="Round6-Report.pdf">PDF 打印版</a> · <a href="../round6-summary.json">round6-summary.json</a> · <a href="../raw/round6_results.json">raw/round6_results.json</a> · <a href="../PROMPTS.md">PROMPTS.md</a> · <a href="../SCENARIOS.md">SCENARIOS.md</a> · <a href="../README.md">README</a></div></div></footer>
<script src="data.js"></script>
<script>{JS}</script>
</body></html>"""
    return html_out


def main():
    site = os.path.join(ROOT, "site")
    os.makedirs(site, exist_ok=True)
    open(os.path.join(site, "data.js"), "w", encoding="utf-8").write(data_js())
    open(os.path.join(site, "index.html"), "w", encoding="utf-8").write(page())
    print("WROTE site/index.html, site/data.js; cases", len(CASES))


if __name__ == "__main__":
    main()
