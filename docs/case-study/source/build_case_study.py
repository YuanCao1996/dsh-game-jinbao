#!/usr/bin/env python3
# Build the unified Case Study hub: R7 state 148 (corrected), R7 augment/equipment, R8 HUD/hero/decision, R9 calibration + SR.
import html, json, os, re
from collections import Counter, defaultdict

WT = r"D:\work\DSH\.tmp\jinbao-overview"
B = os.path.join(WT, "docs", "benchmarks")
OUT = os.path.join(WT, "docs", "case-study", "index.html")
R6 = "../benchmarks/round6-state-v2-2026-12-26"
R7 = "../benchmarks/round7-multi-scenario-2026-12-26"
R8 = "../benchmarks/round8-sample-expansion-2026-12-26"
R9 = "../benchmarks/round9-decision-calibration-2026-12-26"
R4 = "../benchmarks/round4-flash-luna-2026-12-25"
R5 = "../benchmarks/round5-roi-prompt-2026-12-25"
OV = "../overview/"
LB = "../leaderboard/"
REPO = "https://github.com/YuanCao1996/dsh-game-jinbao/blob/main"
MODELS = [
    ("deepseek-v4.1-flash", "DeepSeek V4.1 Flash", "deepseek", "#4d6bfe"),
    ("deepseek-v4.1-flash-fast", "DeepSeek V4.1 Flash Fast", "deepseek", "#4d6bfe"),
    ("glm-5.3-flash", "GLM-5.3 Flash", "glm", "#2f5cff"),
    ("hy4-flash", "Hy4.1 Flash", "hy4", "#0052d9"),
    ("kimi-k3.2-flash", "Kimi K3.2 Flash", "kimi", "#111827"),
    ("mimo-v2.6-flash", "MiMo V2.6 Flash", "xiaomi", "#ff6900"),
    ("minimax-m3.1-flash", "MiniMax M3.1 Flash", "minimax", "#e84a5f"),
    ("qwen3.8-flash", "Qwen3.8 Flash", "qwen", "#6757e8"),
    ("gpt-6-luna", "GPT-6 Luna", "openai", "#10a37f"),
    ("gpt-5.6-luna", "GPT-5.6 Luna", "openai", "#64748b"),
]
META = {m[0]: m for m in MODELS}
ORDER = [m[0] for m in MODELS]
STATE_ZH = {
    "lobby": "大厅", "ready": "准备确认", "champ_select": "选人", "loading": "加载",
    "laning": "对线/发育", "jungle": "刷野/打野", "teamfight": "团战", "shop": "商店",
    "dead": "阵亡", "augment": "强化选择", "carousel": "共享选秀", "preparation": "备战/布阵",
    "combat": "自动战斗", "ended": "结算", "unknown": "无法判断",
}
def sz(s):
    return STATE_ZH.get(s, s) if s else "∅"
def note_zh(n):
    if not n: return ""
    out = re.sub(r"R6 label audit:\s*relabeled from ([a-z_]+) to ([a-z_]+)", lambda m: f"R6 标签审计：重标{sz(m.group(1))} → {sz(m.group(2))}", n)
    out = out.replace("respawn walk-out from base", "基地复活出门（非野区刷野）")
    out = out.replace("blue-side jungle camp", "蓝色方野区营地").replace("jungle camp", "野区营地")
    out = re.sub(r"\bcarousel (\d+-\d+)", r"共享选秀 \1", out)
    out = re.sub(r"\baugment 3 cards\b", "强化选择三选一", out)
    out = re.sub(r"\bCombat\b", "自动战斗", out)
    out = re.sub(r"\bLoading screen before match\b", "对局前加载画面", out)
    out = re.sub(r"\bIn-game\b", "局内", out)
    pat = r"(?<![A-Za-z0-9_/-])(" + "|".join(STATE_ZH) + r")(?![A-Za-z0-9_/-])"
    out = re.sub(pat, lambda m: sz(m.group(1).lower()), out, flags=re.I)
    for t in STATE_ZH.values():
        out = re.sub(r"(?<=[\u4e00-\u9fff]) +" + re.escape(t), t, out)
        out = re.sub(re.escape(t) + r" +(?=[\u4e00-\u9fff])", t, out)
    out = out.replace("纯刷野/打野", "纯刷野")
    return out
def esc(v): return html.escape(str(v), quote=True)
def logo(k, size=18):
    if k not in META: return ""
    _, _, slug, color = META[k]
    return f'<span class="model-logo" style="width:{size}px;height:{size}px;background:{color}"><img src="{R9}/logos/{slug}.svg?v=2" alt=""></span>'
def mname(k): return META.get(k, (k, k, "glm", "#888"))[1]
def pct(x, d=0): return f"{x*100:.{d}f}%"
def L(p): return os.path.join(B, p)

# ---------- data ----------
state_man = json.load(open(L("round7-multi-scenario-2026-12-26/round7-state-manifest.json"), encoding="utf-8"))
state_res = json.load(open(L("round7-multi-scenario-2026-12-26/raw/round7_state_results.json"), encoding="utf-8"))
st = defaultdict(dict)
for r in state_res["records"]:
    if r.get("kind") == "call":
        st[r["id"]][(r["key"], r["pass"])] = r

aug_res = json.load(open(L("round7-multi-scenario-2026-12-26/raw/round7_augment_results.json"), encoding="utf-8"))
aug_cases = aug_res["cases"] if isinstance(aug_res.get("cases"), list) else json.load(open(L("round7-multi-scenario-2026-12-26/raw/round7-augment-cases.json"), encoding="utf-8"))
aug = defaultdict(dict)
for r in aug_res["records"]:
    if r.get("kind") == "call":
        aug[r["id"]][(r["key"], r["pass"])] = r

eq_res = json.load(open(L("round7-multi-scenario-2026-12-26/raw/round7_equip_results.json"), encoding="utf-8"))
eq_cases = eq_res["cases"]; eq = defaultdict(dict)
for r in eq_res["records"]:
    if r.get("kind") == "call":
        eq[r["id"]][(r["key"], r["pass"])] = r

hud_res = json.load(open(L("round8-sample-expansion-2026-12-26/raw/round8_hud_results.json"), encoding="utf-8"))
hud_cases = hud_res["cases"]; hud = defaultdict(dict)
for r in hud_res["records"]:
    if r.get("kind") == "call":
        hud[r["id"]][(r["key"], r["pass"])] = r

hero_res = json.load(open(L("round8-sample-expansion-2026-12-26/raw/round8_hero_results.json"), encoding="utf-8"))
hero_cases = hero_res["cases"]; hero = defaultdict(dict)
for r in hero_res["records"]:
    if r.get("kind") == "call":
        hero[r["id"]][(r["key"], r["pass"])] = r

dec_res = json.load(open(L("round8-sample-expansion-2026-12-26/raw/round8_decision_results.json"), encoding="utf-8"))
dec_cases = dec_res["cases"]; dec_cands = dec_res["candidates"]; dec_judges = dec_res["judges"]
dec_ans = {(a["id"], a["key"]): a.get("content") or "" for a in dec_res["answers"]}
dec_jud = defaultdict(dict)
for j in dec_res["judgements"]:
    dec_jud[j["id"]][(j["judge"], j["candidate"])] = j["scores"]

gold = json.load(open(L("round9-decision-calibration-2026-12-26/raw/decision_gold_labels.json"), encoding="utf-8"))
cal_res = json.load(open(L("round9-decision-calibration-2026-12-26/raw/calibrated_results.json"), encoding="utf-8"))
cal_jud = defaultdict(dict)
for j in cal_res["judgements"]:
    cal_jud[j["id"]][(j["judge"], j["candidate"])] = j["scores"]

sr_res = json.load(open(L("round9-decision-calibration-2026-12-26/raw/sr_results.json"), encoding="utf-8"))
sr_cases = sr_res["cases"]; sr = defaultdict(dict)
for r in sr_res["records"]:
    if r.get("kind") == "call":
        sr[r["id"]][(r["key"], r["pass"])] = r

DIMS = ["executable", "targeted", "evidence", "human"]
BOOLS = ["must_mention", "must_cover", "must_not_mention", "unsafe_claim", "format_ok"]
BOOL_SHORT = {"must_mention": "must_mention", "must_cover": "must_cover", "must_not_mention": "must_not", "unsafe_claim": "unsafe", "format_ok": "format"}
def pass_of(scores, b):
    return (not bool(scores.get(b))) if b == "unsafe_claim" else bool(scores.get(b))
def majority_pass(scores_list):
    out = {}
    n = len(scores_list)
    for b in BOOLS:
        vs = [pass_of(s, b) for s in scores_list]
        out[b] = sum(vs) >= (n + 1) // 2 if n else False
    return out
def bool_chips(scores_list, gold_lab=None, cal_scores=None):
    n = len(scores_list); out = []
    for b in BOOLS:
        if b == "unsafe_claim":
            cnt = sum(1 for s in scores_list if bool(s.get(b)))
            txt = f"unsafe {cnt}/{n}"
        else:
            cnt = sum(1 for s in scores_list if bool(s.get(b)))
            txt = f"{BOOL_SHORT[b]} {cnt}/{n}"
        cls = "ok" if (cnt == 0 if b == "unsafe_claim" else cnt == n) else ("bad" if (cnt == n if b == "unsafe_claim" else cnt == 0) else "mid")
        out.append(f'<span class="achip {cls}">{txt}</span>')
    if gold_lab is not None:
        gl = []
        for b in BOOLS:
            ok = (not gold_lab[b]) if b == "unsafe_claim" else bool(gold_lab[b])
            label = f"A:{BOOL_SHORT[b]}" if b != "unsafe_claim" else ("A:编造" if gold_lab[b] else "A:安全")
            gl.append(f'<span class="achip gold {"ok" if ok else "bad"}">{label}</span>')
        out.append('<span class="achip gold">作者参考</span>' + "".join(gl))
    if cal_scores is not None:
        mp = majority_pass(cal_scores)
        cs = []
        for b in BOOLS:
            ok = mp[b]; cs.append(f'<span class="achip cal {"ok" if ok else "bad"}">C:{BOOL_SHORT[b]}</span>')
        out.append(''.join(cs))
    return '<div class="achips">' + "".join(out) + '</div>'

# ---------- shared HTML ----------
def model_table_state(recs, truth):
    rows = []
    for mk in ORDER:
        a = recs.get((mk, 1)); b = recs.get((mk, 2))
        cells = []
        for rec in (a, b):
            if not rec: cells.append('<td class="muted">—</td>'); continue
            p = rec.get("pred") or ""; ok = bool(rec.get("correct"))
            cells.append(f'<td class="{"good" if ok else "badcell"}">{esc(sz(p))}</td>')
        acc = sum(1 for rec in (a, b) if rec and rec.get("correct"))
        rows.append(f'<tr><td class="mcell">{logo(mk)}<span>{esc(mname(mk))}</span></td>{cells[0]}{cells[1]}<td class="num">{acc}/2</td></tr>')
    return f'<table class="cs-table model-table"><thead><tr><th>模型</th><th>第 1 轮</th><th>第 2 轮</th><th>命中</th></tr></thead><tbody>{"".join(rows)}</tbody></table>'

def details_open_wrap(cid, attrs, summary, body):
    return f'<details class="cs-card" id="{esc(cid)}" {attrs}><summary>{summary}</summary><div class="cs-body">{body}</div></details>'

def state_section():
    cards = []
    for c in state_man:
        recs = st[c["id"]]; correct = sum(1 for r in recs.values() if r.get("correct")); acc = correct / 20
        stt = c["label"]; game = c["game"]; gcn = c["game_cn"]
        attrs = f'data-state="{esc(stt)}" data-game="{esc(game)}" data-wrong="{1 if acc < 1 else 0}" data-search="{esc(c["id"] + " " + gcn + " " + sz(stt) + " " + stt)}"'
        summary = f'<img loading="lazy" src="{R6}/images/{esc(os.path.basename(c["image"]))}" alt="{esc(c["id"])}"><div class="cs-meta"><div class="cs-id">{esc(c["id"])}</div><div class="cs-truth"><span class="tpill">{esc(sz(stt))}</span><span class="gpill">{esc(gcn)}</span></div></div><div class="acc-badge {"perfect" if acc == 1 else ("bad" if acc < .7 else "")}">{int(round(acc*20))}/20<br><small>{pct(acc)}</small></div>'
        body = f'<div><img class="cs-big" loading="lazy" src="{R6}/images/{esc(os.path.basename(c["image"]))}" alt="{esc(c["id"])}"><div class="cs-note">R7 修正版（148 帧）：已移除 R6 首版重复帧 <code>lol_cs05 = lol_cs02</code>。图像沿用 R6 1024px 版。真值：<b>{esc(sz(stt))}</b>。{esc(note_zh(c.get("note", "")))}</div></div><div><div class="chart-kicker">10 模型 × 2 轮 · 预测 vs 真值（中文状态名）</div>{model_table_state(recs, stt)}</div>'
        cards.append((acc, details_open_wrap("state-" + c["id"], attrs, summary, body)))
    states = sorted(set(c["label"] for c in state_man))
    games = [("lol", "LoL PC"), ("lolm", "LOLM"), ("wzry", "王者荣耀"), ("jcc", "金铲铲 PC"), ("jcca", "金铲铲 App")]
    opts = "".join(f'<option value="{esc(g)}">{esc(n)}</option>' for g, n in games)
    sopts = "".join(f'<option value="{esc(s)}">{esc(sz(s))}</option>' for s in states)
    return f'''
<section class="section" id="state"><div class="wrap">
  <div class="section-head"><div><div class="kicker">01 — 状态识别 · R7 修正版 · 148 帧</div><h2>状态 148：把重复帧删掉之后</h2>
  <p class="section-sub">这里才是 <b>R7 修正版 148 帧</b>的逐图 Case Study：10 模型 × 2 轮 = 2,960 次。R6 首版的 149 帧 Case Study 仍作为历史页保留（含重复帧 <code>lol_cs05</code>）。按难度排序，最易错在前；点开看原图、真值与 10 个模型两轮预测（状态名统一用中文）。</p></div>
  <div class="side">148 帧 / 2,960 次<br>Kimi 91.9% · GPT-6 90.2%<br>刷野/打野 68.0%（5 帧）</div></div>
  <div class="notice mini"><b>R6 → R7 更正：</b><code>lol_cs05</code> 与 <code>lol_cs02</code> 同源（shot-215504）；R6 首版 149 帧作废，R7 移除后重算 148 帧 / 2,960 次。本页是修正版逐图；<a href="{R6}/site/index.html#cases">R6 首版 149 帧 Case Study</a> 只作归档。</div>
  <div class="filterbar"><select id="stateFilter"><option value="">全部状态（{len(states)}）</option>{sopts}</select><select id="gameFilter"><option value="">全部游戏/端</option>{opts}</select><select id="stateOutcome"><option value="">全部结果</option><option value="1">只有非满分图</option><option value="0">只有 20/20 图</option></select><input id="stateSearch" placeholder="搜 id / 状态 / 游戏…"><span class="filter-count" id="stateCount"></span></div>
  <div class="cs-grid" id="stateGrid">{"".join(c for _, c in sorted(cards, key=lambda x: (x[0], x[1])))}</div>
  <div class="geo-note">共 {len(state_man)} 帧；每帧 20 次调用。真值来自 R6 标签审计；R7 未重新调用模型。原图 1024px 轻量模糊；完整 R6 首版交互页在归档。R7 状态结果与汇总：<a href="{R7}/raw/round7_state_results.json">raw</a> · <a href="{R7}/round7-state-summary.json">summary</a>。</div>
</div></section>'''

def augment_section():
    cards = []
    for c in aug_cases:
        recs = aug[c["id"]]; perfect = sum(1 for r in recs.values() if r.get("partial") == 1.0); acc = sum((r.get("partial") or 0) for r in recs.values()) / max(1, len(recs))
        truth = c["ground_truth"].get("options", [])
        attrs = f'data-wrong="{1 if acc < 1 else 0}" data-perfect="{1 if acc == 1 else 0}" data-search="{esc(c["id"] + " " + " ".join(str(x) for x in truth))}"'
        summary = f'<img loading="lazy" src="{R7}/images/augment/{esc(c["id"])}.jpg" alt="{esc(c["id"])}"><div class="cs-meta"><div class="cs-id">{esc(c["id"])}</div><div class="cs-truth"><span class="tpill">强化选择</span><span class="gpill">三选一</span></div></div><div class="acc-badge {"perfect" if acc == 1 else ("bad" if acc < .7 else "")}">{pct(acc)}<br><small>平均分</small></div>'
        rows = []
        for mk in ORDER:
            cells = []
            for p in (1, 2):
                r = recs.get((mk, p))
                if not r: cells.append('<td class="muted">—</td>'); continue
                arr = r.get("pred_array"); txt = " / ".join(str(x) for x in arr) if isinstance(arr, list) else (r.get("content") or "")
                ok = r.get("partial") == 1.0
                cells.append(f'<td class="{"good" if ok else "badcell"}">{esc(txt or "∅")}</td>')
            rows.append(f'<tr><td class="mcell">{logo(mk)}<span>{esc(mname(mk))}</span></td>{cells[0]}{cells[1]}<td class="num">{r.get("hits") if (r:=recs.get((mk,1))) else ""}</td></tr>')
        body = f'<div><img class="cs-big" loading="lazy" src="{R7}/images/augment/{esc(c["id"])}.jpg" alt="{esc(c["id"])}"><div class="cs-note">真值（左→右）：<b>{esc(" / ".join(truth))}</b><br>R7 新增 118 张原图到公开仓库（此前 R7 报告写“原图未公开”）；图片沿用 R6 强化选择评估集。</div></div><div><div class="chart-kicker">10 模型 × 2 轮 · 数组顺序 / 部分分</div><table class="cs-table model-table"><thead><tr><th>模型</th><th>第 1 轮</th><th>第 2 轮</th><th>命中</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
        cards.append((acc, details_open_wrap("aug-" + c["id"], attrs, summary, body)))
    cards.sort(key=lambda x: (x[0], x[1]))
    return f'''
<section class="section" id="augment"><div class="wrap">
  <div class="section-head"><div><div class="kicker">02 — 强化选择识别 · R7 · 118 例</div><h2>强化 118：三选一，谁读漏了字</h2>
  <p class="section-sub">118 例 × 10 模型 × 2 轮 = 2,360 次；真值来自对局日志 <code>_truth.json</code>，不是模型猜的。按平均部分分排序；点开看原图、真值三选一、10 模型两轮输出与命中数。DS-fast 98.9% / DS-base 98.5%；Kimi 90.0%（20/236 非法 JSON）。</p></div>
  <div class="side">118 例 / 2,360 次<br>DS-fast 98.9%<br>Kimi 20/236 非法 JSON</div></div>
  <div class="filterbar"><select id="augOutcome"><option value="">全部结果</option><option value="1">只有非满分</option><option value="0">只有满分</option></select><input id="augSearch" placeholder="搜 id / 强化名…"><span class="filter-count" id="augCount"></span></div>
  <div class="cs-grid" id="augGrid">{"".join(c for _, c in cards)}</div>
  <div class="geo-note">R7 之前报告说“强化原图不在公开仓库”；本次已把 118 张图补入 <code>round7.../images/augment/</code>。原始模型输出、部分分与非法 JSON 记录在 <a href="{R7}/raw/round7_augment_results.json">raw</a>。</div>
</div></section>'''

def equip_section():
    cards = []
    for c in eq_cases:
        recs = eq[c["id"]]; acc = sum((r.get("partial") or 0) for r in recs.values()) / max(1, len(recs))
        gt = c["ground_truth"]; kind = gt.get("kind"); img = R7 + "/" + c["image"]["local"]
        truth_txt = " / ".join(gt.get("names", [])) + (f"（{gt.get('price')} 金币）" if kind == "hover" else "")
        rows = []
        for mk in ORDER:
            cells = []
            for p in (1, 2):
                r = recs.get((mk, p))
                if not r: cells.append('<td class="muted">—</td>'); continue
                pred = r.get("pred_names") or r.get("pred_obj") or []
                txt = " / ".join(str(x) for x in pred) if isinstance(pred, list) else str(pred)
                ok = r.get("partial") == 1.0
                cells.append(f'<td class="{"good" if ok else "badcell"}">{esc(txt or "∅")}</td>')
            rows.append(f'<tr><td class="mcell">{logo(mk)}<span>{esc(mname(mk))}</span></td>{cells[0]}{cells[1]}<td class="num">{recs.get((mk,1), {}).get("hits", "")}/{len(gt.get("names", [])) if kind == "recommend3" else 1}</td></tr>')
        body = f'<div><img class="cs-big" loading="lazy" src="{img}" alt="{esc(c["id"])}"><div class="cs-note">任务：<b>{"推荐三件（左→右）" if kind == "recommend3" else "悬停装备名 + 价格"}</b><br>真值：<b>{esc(truth_txt)}</b><br>{esc(c.get("meta", {}).get("note", ""))}</div></div><div><div class="chart-kicker">10 模型 × 2 轮 · 位置/集合部分分</div><table class="cs-table model-table"><thead><tr><th>模型</th><th>第 1 轮</th><th>第 2 轮</th><th>命中</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
        summary = f'<img loading="lazy" src="{img}" alt="{esc(c["id"])}"><div class="cs-meta"><div class="cs-id">{esc(c["id"])}</div><div class="cs-truth"><span class="tpill">{esc("推荐三件" if kind == "recommend3" else "悬停")}</span><span class="gpill">LoL 商店</span></div></div><div class="acc-badge {"perfect" if acc == 1 else ""}">{pct(acc)}<br><small>平均分</small></div>'
        cards.append(details_open_wrap("equip-" + c["id"], f'data-search="{esc(c["id"] + " " + truth_txt)}"', summary, body))
    return f'''
<section class="section" id="equipp"><div class="wrap">
  <div class="section-head"><div><div class="kicker">03 — 装备识别 · R7 pilot · 5 例</div><h2>装备 5：商店里的推荐三件与悬停</h2>
  <p class="section-sub">LoL 商店 5 例（推荐三件 2 例 + 悬停 3 例）；10 模型 × 2 轮 = 100 次。4 模型 100%；hover 60/60。只有 LoL，没有 WZ / LOLM 商店；只是 pilot，不是“装备已覆盖”。</p></div>
  <div class="side">5 例 / 100 次<br>4 模型 100%<br>hover 60/60</div></div>
  <div class="cs-grid" id="equipGrid">{"".join(cards)}</div>
  <div class="geo-note">图来自 R7 的 LoL 商店截图；<code>equip_cases.json</code> 的 <code>image.local</code> 指向本包 <code>images/</code>。原始记录：<a href="{R7}/raw/round7_equip_results.json">raw</a>。</div>
</div></section>'''

def hud_section():
    cards = []
    cdata = []
    for c in hud_cases:
        recs = hud[c["id"]]; acc = sum((r.get("partial") or 0) for r in recs.values()) / max(1, len(recs)); wrong_union = set()
        for r in recs.values():
            for k, v in (r.get("details") or {}).items():
                if not v.get("ok"): wrong_union.add(k)
        cdata.append((acc, c, recs, wrong_union))
    cdata.sort(key=lambda x: x[0])
    for acc, c, recs, wrong in cdata:
        gt = c["ground_truth"]; img = R8 + "/" + c["image"]["local"]
        summary = f'<img loading="lazy" src="{img}" alt="{esc(c["id"])}"><div class="cs-meta"><div class="cs-id">{esc(c["id"])}</div><div class="cs-truth"><span class="tpill">HUD</span><span class="gpill">{esc(c["meta"].get("game", "lol"))}</span></div></div><div class="acc-badge {"perfect" if acc == 1 else ("bad" if acc < .8 else "")}">{pct(acc)}<br><small>字段均分</small></div>'
        rows = []
        for mk in ORDER:
            cells = []
            for p in (1, 2):
                r = recs.get((mk, p))
                if not r: cells.append('<td class="muted">—</td>'); continue
                bad = [k for k, v in (r.get("details") or {}).items() if not v.get("ok")] if r.get("schema_ok", True) else ["schema"]
                ok = r.get("partial") == 1.0
                txt = f'{r.get("fields_ok", "?")}/{r.get("fields_n", 8)}' + (f' · 错 {esc(", ".join(bad))}' if bad else "")
                cells.append(f'<td class="{"good" if ok else "badcell"}">{txt}</td>')
            raw = (recs.get((mk, 1), {}).get("content") or "")[:150]
            rows.append(f'<tr><td class="mcell">{logo(mk)}<span>{esc(mname(mk))}</span></td>{cells[0]}{cells[1]}<td class="num">{recs.get((mk,1), {}).get("fields_ok", "")}/8</td></tr>')
        truth_json = json.dumps(gt, ensure_ascii=False).replace('{"', "{\n  \"").replace('", "', '",\n  "').replace('}', "\n}")
        body = f'<div><img class="cs-big" loading="lazy" src="{img}" alt="{esc(c["id"])}"><div class="cs-note"><b>真值：</b><code>{esc(json.dumps(gt, ensure_ascii=False))}</code><br>错得最多的字段（全模型并集）：<b>{esc(", ".join(sorted(wrong)) or "无")}</b><br>固定 schema：clock / score{{left,right}} / kda{{k,d,a}} / level / gold；level 取技能栏左侧等级圆圈，不是顶部 CS。</div></div><div><div class="chart-kicker">10 模型 × 2 轮 · 字段命中（满分 8/8）</div><table class="cs-table model-table hud-table"><thead><tr><th>模型</th><th>第 1 轮</th><th>第 2 轮</th><th>命中</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
        cards.append(details_open_wrap("hud-" + c["id"], f'data-search="{esc(c["id"] + " " + json.dumps(gt, ensure_ascii=False))}"', summary, body))
    return f'''
<section class="section" id="hud"><div class="wrap">
  <div class="section-head"><div><div class="kicker">04 — HUD 读数 · R8 · 20 例</div><h2>HUD 20：8 个字段，错一个就不算全对</h2>
  <p class="section-sub">20 例 × 10 模型 × 2 轮 = 400 次；全部 LoL ARAM，固定 JSON schema。GPT-6 98.8%（38/40）；Kimi 91.9%；<b>kda.d 79.8% 最弱</b>。按字段均分升序（最易错在前）；点开逐模型看错在哪个字段。</p></div>
  <div class="side">20 例 / 400 次<br>GPT-6 98.8%<br>kda.d 79.8%</div></div>
  <div class="cs-grid" id="hudGrid">{"".join(cards)}</div>
  <div class="geo-note">HUD 全是 LoL ARAM；没有 LOLM / 王者 HUD、无 OCR 交叉、未逐条人工复核全部 20 例。R8 内部 HUD 重标（dd01/dd02 删除，换 au02/au03）见 R8 报告；原始记录：<a href="{R8}/raw/round8_hud_results.json">raw</a>。</div>
</div></section>'''

def hero_section():
    cards = []
    for c in sorted(hero_cases, key=lambda c: -sum((r.get("partial") or 0) for r in hero[c["id"]].values()) / max(1, len(hero[c["id"]]))):
        recs = hero[c["id"]]; acc = sum((r.get("partial") or 0) for r in recs.values()) / max(1, len(recs)); img = R8 + "/" + c["image"]["local"]
        gt = c["ground_truth"]
        summary = f'<img loading="lazy" src="{img}" alt="{esc(c["id"])}"><div class="cs-meta"><div class="cs-id">{esc(c["id"])}</div><div class="cs-truth"><span class="tpill">英雄</span><span class="gpill">LoL 选人卡片</span></div></div><div class="acc-badge {"perfect" if acc == 1 else ("bad" if acc < .7 else "")}">{pct(acc)}<br><small>平均分</small></div>'
        rows = []
        for mk in ORDER:
            cells = []
            for p in (1, 2):
                r = recs.get((mk, p))
                if not r: cells.append('<td class="muted">—</td>'); continue
                arr = r.get("pred_arr") or []; ok = r.get("partial") == 1.0
                cells.append(f'<td class="{"good" if ok else "badcell"}">{esc(" / ".join(str(x) for x in arr) or "∅")}</td>')
            rows.append(f'<tr><td class="mcell">{logo(mk)}<span>{esc(mname(mk))}</span></td>{cells[0]}{cells[1]}<td class="num">{recs.get((mk,1), {}).get("hits", "")}/{len(gt.get("displayed", [])) if gt.get("displayed") else len(gt.get("champions", []))}</td></tr>')
        body = f'<div><img class="cs-big" loading="lazy" src="{img}" alt="{esc(c["id"])}"><div class="cs-note"><b>真值（左→右）：</b>{esc(" / ".join(gt.get("displayed", [])))}<br><b>英雄别名：</b>{esc(" / ".join(gt.get("champions", [])))}<br>{esc(note_zh(c.get("meta", {}).get("note", "")))}</div></div><div><div class="chart-kicker">10 模型 × 2 轮 · 称号 / 别名 / 集合部分分</div><table class="cs-table model-table"><thead><tr><th>模型</th><th>第 1 轮</th><th>第 2 轮</th><th>命中</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
        cards.append(details_open_wrap("hero-" + c["id"], f'data-search="{esc(c["id"] + " " + " ".join(gt.get("displayed", []) + gt.get("champions", [])))}"', summary, body))
    return f'''
<section class="section" id="hero"><div class="wrap">
  <div class="section-head"><div><div class="kicker">05 — 英雄识别 · R8 · 7 例 / 49 称号</div><h2>英雄 7：称号、别名，还有多输出的坑</h2>
  <p class="section-sub">7 例 / 49 称号 × 10 模型 × 2 轮 = 140 次；全部 1024px 卡片裁切（去玩家名）。Kimi 100%（13/14 全对，一次多输出 1 个）；DS-base / DS-fast 97.1%；MiniMax 28.6%（9 条非法 JSON 全来自它）。</p></div>
  <div class="side">7 例 / 49 称号<br>Kimi 100%<br>MiniMax 28.6%</div></div>
  <div class="cs-grid" id="heroGrid">{"".join(cards)}</div>
  <div class="geo-note">只覆盖 LoL 选人卡片；没有王者英雄，LOLM 仅少量；素材接近穷尽，扩 20 例需新采。原始记录：<a href="{R8}/raw/round8_hero_results.json">raw</a>。</div>
</div></section>'''

def decision_section():
    cards = []
    gsc = set(gold["labels"].keys())
    for c in dec_cases:
        cid = c["id"]; is_gold = cid in gsc
        img = R8 + "/" + c["image"]["local"]
        summary = f'<img loading="lazy" src="{img}" alt="{esc(cid)}"><div class="cs-meta"><div class="cs-id">{esc(cid)}</div><div class="cs-truth"><span class="tpill">{esc(note_zh(c["title"]))}</span><span class="gpill">{esc(c.get("game", "").upper())}</span></div></div><div class="acc-badge {"perfect" if is_gold else ""}">{"R9 校准" if is_gold else "R8 情境"}<br><small>{"20 条作者参考" if is_gold else "5 候选 × 3 裁判"}</small></div>'
        facts = dict(c.get("facts", {})); assertions = c.get("assertions", {})
        if "state" in facts:
            facts["状态"] = sz(facts.pop("state"))
        fact_html = "".join(f'<span class="fchip"><b>{esc(k)}</b> {esc(v)}</span>' for k, v in facts.items())
        assert_html = "".join(f'<div class="assert"><b>{esc(BOOL_SHORT.get(k, k))}</b> {esc(v)}</div>' for k, v in assertions.items())
        cand_html = []
        for mk in dec_cands:
            ans = dec_ans.get((cid, mk), "")
            js = [dec_jud[cid].get((j, mk), {}) for j in dec_judges]
            js = [s for s in js if s]
            avg = sum(sum(s.get(d, 0) for d in DIMS) / 4 for s in js) / len(js) if js else 0
            r8_maj = majority_pass(js)
            r8_pass_count = sum(1 for b in BOOLS if r8_maj.get(b))
            gl = gold["labels"].get(cid, {}).get(mk) if is_gold else None
            gl_pass = sum(1 for b in BOOLS if ((not gl[b]) if b == "unsafe_claim" else bool(gl[b]))) if gl else None
            cal = [cal_jud[cid].get((j, mk), {}) for j in dec_judges] if is_gold else None
            cal = [s for s in cal if s] if cal else None
            cal_maj = majority_pass(cal) if cal else None
            cal_pass_count = sum(1 for b in BOOLS if cal_maj.get(b)) if cal_maj else None
            goldline = ""
            if gl:
                goldline = f'<div class="goldline"><span class="achip gold">R9 作者参考 {gl_pass}/5</span><span class="achip gold">基线多数 {r8_pass_count}/5</span><span class="achip cal">校准多数 {cal_pass_count}/5</span><span class="goldnote">作者理由：{esc(gl.get("note", ""))}</span></div>'
            chips = bool_chips(js, gl, cal)
            cand_html.append(f'''<div class="dcand"><div class="dhead">{logo(mk)}<b>{esc(mname(mk))}</b><span class="dscore">R8 均分 {avg:.2f}</span><span class="dpass">R8 断言 {r8_pass_count}/5</span>{'<span class="dpass gold">R9 校准</span>' if is_gold else ''}</div><p class="danswer">{esc(ans) if ans.strip() else "（空回答）"}</p>{chips}{goldline}</div>''')
        body = f'''<div><img class="cs-big" loading="lazy" src="{img}" alt="{esc(cid)}"><div class="cs-note"><b>情境：</b>{esc(note_zh(c.get("context", "")))}<br><b>问题：</b>{esc(note_zh(c.get("question", "")))}<br><b>给定事实：</b>{esc(json.dumps(facts, ensure_ascii=False))}</div><div class="assertbox"><div class="chart-kicker">5 个断言（R8）</div>{assert_html}</div></div><div><div class="chart-kicker">{'R9 校准 4 情景之一 · 20 条作者参考 / 3 裁判基线 vs 校准' if is_gold else 'R8 决策 pilot · 5 候选 × 3 裁判（未人工校准）'}</div><div class="candlist">{"".join(cand_html)}</div></div>'''
        cards.append(details_open_wrap("dec-" + cid, f'data-gold="{1 if is_gold else 0}" data-search="{esc(cid + " " + note_zh(c["title"]) + " " + note_zh(c.get("context", "")))}"', summary, body))
    return f'''
<section class="section" id="decision"><div class="wrap">
  <div class="section-head"><div><div class="kicker">06 — 决策建议 · R8 10 情境 + R9 校准 20 条</div><h2>决策 10：同一张图，五种回答，三种审判</h2>
  <p class="section-sub">R8：10 情境 × 5 候选（Kimi、DS-base、DS-fast、GPT-6、MiniMax）× 3 裁判（GLM、GPT-5.6、Hy4.1）= 50 条回答 / 150 票；<b>未人工校准</b>。其中 4 个情境（dead-01 / tf-01 / shop-01 / aug-01）的 20 条回答，R9 做了 <b>作者参考 20 条 / 100 标签</b> 与校准复测（60 票）；<b>不是独立人工金标</b>，不重排模型名次。</p></div>
  <div class="side">10 情境 × 5 候选<br>50 回答 / 150 票<br>R9 20 条作者参考</div></div>
  <div class="filterbar"><label class="chk"><input type="checkbox" id="decGoldOnly"> 只看 R9 校准的 4 个情境</label><input id="decSearch" placeholder="搜情境 / 标题…"><span class="filter-count" id="decCount"></span></div>
  <div class="cs-grid" id="decGrid">{"".join(cards)}</div>
  <div class="geo-note">R8 决策 10 情境未人工校准；R9 的作者参考为 AI 单标注、in-sample、4 情境。<code>A:</code> = 作者参考；<code>C:</code> = 校准后多数；<code>R8</code> = 基线。完整边界与报告：<a href="{R9}/DECISION_RUBRIC.md">R9 rubric</a> · <a href="{R9}/REPORT.md">R9 REPORT</a>；原始 50 回答/150 票：<a href="{R8}/raw/round8_decision_results.json">raw</a>。</div>
</div></section>'''

def sr_section():
    cards = []
    for c in sr_cases:
        recs = sr[c["id"]]; correct = sum(1 for r in recs.values() if r.get("correct")); acc = correct / 20; truth = c["ground_truth"]["state"]; zone = c["meta"].get("zone", "other"); img = R9 + "/" + c["image"]["local"]
        note = c["meta"].get("note", "")
        attrs = f'data-state="{esc(truth)}" data-zone="{esc(zone)}" data-wrong="{1 if acc < 1 else 0}" data-search="{esc(c["id"] + " " + sz(truth) + " " + truth + " " + ("野区团战" if zone == "jungle" else "其他"))}"'
        summary = f'<img loading="lazy" src="{img}" alt="{esc(c["id"])}"><div class="cs-meta"><div class="cs-id">{esc(c["id"])}</div><div class="cs-truth"><span class="tpill">{esc(sz(truth))}</span>{"<span class=\"zpill\">野区团战</span>" if zone == "jungle" else ""}</div></div><div class="acc-badge {"perfect" if acc == 1 else ("bad" if acc < .7 else "")}">{int(round(acc*20))}/20<br><small>{pct(acc)}</small></div>'
        body = f'<div><img class="cs-big" loading="lazy" src="{img}" alt="{esc(c["id"])}"><div class="cs-note"><b>真值：</b>{esc(sz(truth))}；<b>区域：</b>{"野区（团战）" if zone == "jungle" else "其他"}<br>{esc(note)}<br><b>纯刷野 0：</b>这是 SR 中后期团战/推进；2 帧红 buff 野区团战仍标<b>团战</b>，不是纯刷野。</div></div><div><div class="chart-kicker">10 模型 × 2 轮 · 状态预测（中文状态名）</div>{model_table_state(recs, truth)}</div>'
        cards.append((acc, details_open_wrap("sr-" + c["id"], attrs, summary, body)))
    return f'''
<section class="section" id="sr"><div class="wrap">
  <div class="section-head"><div><div class="kicker">07 — LoL SR 状态补充 · R9 · 20 帧</div><h2>SR 20：补到的是状态，不是纯野区</h2>
  <p class="section-sub">20 帧 × 10 模型 × 2 轮 = 400 次；R6 MOBA prompt（12 标签不变）。4 模型 90%；团战 88.2%；<b>对线/发育仅 50%</b>；2 帧红 buff 野区团战 62.5%；<b>纯刷野 0</b>。按难度排序；点开看原图、真值与模型两轮预测。</p></div>
  <div class="side">20 帧 / 400 次<br>对线/发育 50%<br>纯刷野 0</div></div>
  <div class="notice mini"><b>标签更正：</b><code>sr-17-225916_884</code> 初标对线/发育，复核（画面变暗 + 复活倒计时 17s）→ <b>阵亡</b>；用同次 400 次调用重算，不补跑、不删样本。2 帧野区团战标<b>团战</b>并单列“野区”区域，不是纯刷野。</div>
  <div class="filterbar"><select id="srFilter"><option value="">全部状态（5）</option><option value="teamfight">团战（14）</option><option value="laning">对线/发育（2）</option><option value="dead">阵亡（1）</option><option value="augment">强化选择（2）</option><option value="shop">商店（1）</option></select><select id="srZone"><option value="">全部区域</option><option value="jungle">野区团战（2 帧）</option><option value="other">其他（18 帧）</option></select><select id="srOutcome"><option value="">全部结果</option><option value="1">只有非满分图</option></select><input id="srSearch" placeholder="搜 id / 状态…"><span class="filter-count" id="srCount"></span></div>
  <div class="cs-grid" id="srGrid">{"".join(c for _, c in sorted(cards, key=lambda x: (x[0], x[1])))}</div>
  <div class="geo-note">20 帧来自 2 个 SR 会话（2026-09-13 / 09-16）；对线/发育只有 2 帧；单标注者；不并入 R6 148 帧、不是 SR 总榜。原始记录（英文键）在 <a href="{R9}/raw/sr_results.json">raw</a> · <a href="{R9}/raw/sr_cases.json">cases</a>。</div>
</div></section>'''

def legacy_section():
    return f'''
<section class="section" id="legacy"><div class="wrap">
  <div class="section-head"><div><div class="kicker">08 — Legacy full case pages · R4 / R6 / R5</div><h2>R4 / R6 的完整逐图页还在</h2>
  <p class="section-sub">R4（147 张）和 R6（149 张）原本就有完整可交互的逐图 Case Study；R6 的 149 首版含重复帧，现作为归档保留；<b>R7 修正版 148 帧</b>的逐图页已在上方重建。R5 只有报告里的 ROI 案例变化，没有独立逐例页；R1–R3 为历史内部报告。</p></div></div>
  <div class="legacy-grid">
    <a class="legacy-card" href="{R4}/site/index.html#cases"><div class="lk">R4 · 2026-12-25 · 147 张</div><h4>R4 完整逐图 Case Study ↗</h4><p>147 张 × 10 模型 × 2 轮；512px 脱敏图、旧 prompt；可筛选/搜索/放大。</p></a>
    <a class="legacy-card" href="{R6}/site/index.html#cases"><div class="lk">R6 · 2026-12-26 · 149 首版</div><h4>R6 首版 Case Study（归档）↗</h4><p>1024px 视觉升级；含重复帧 <code>lol_cs05</code>；数字已被 R7 148 修正版替代。</p></a>
    <a class="legacy-card" href="{R5}/REPORT.md"><div class="lk">R5 · 2026-12-25 · 5 模型补充</div><h4>R5 报告：ROI / checklist 案例变化 ↗</h4><p>只有报告与摘要（无逐例交互页）；无留出集。</p></a>
    <div class="legacy-card plain"><div class="lk">R1–R3 · 2026-12-19/20</div><h4>早期内部轮次</h4><p>LoL 34 帧首轮、31 帧隐私补测、147 帧四游戏五端；无公开 Case Study。摘要见 R4 raw 与评测索引。</p></div>
  </div>
</div></section>'''

CSS_EXTRA = """
.notice{background:#fbf4e2;border:1px solid #e3d1a5;border-left:5px solid #ad874a;border-radius:12px;padding:14px 18px;margin-top:18px;font-size:12px;line-height:1.75;color:#4a4436}
.notice b{color:#111827}.notice a{font-weight:700;color:#8b6630}
.warnbox{background:#fbeee8;border:1px solid #e6c3b5;border-left:5px solid #b4483e;border-radius:12px;padding:13px 18px;margin-top:12px;font-size:12px;line-height:1.75;color:#4b3b37}.warnbox b{color:#7e2f27}.warnbox a{color:#8b3a2e;font-weight:700}
.geo-note{font-size:11px;color:var(--muted);line-height:1.7;margin-top:8px}.geo-note a{color:#8b6630;font-weight:700;text-decoration:none}
.notice.mini{padding:11px 16px;font-size:11px;margin:0 0 14px;line-height:1.7}
.filterbar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 14px;background:#fffdf8;border:1px solid var(--line);border-radius:12px;padding:9px 11px;position:sticky;top:64px;z-index:20;box-shadow:0 4px 18px rgba(30,35,45,.06)}
.filterbar select,.filterbar input{font:inherit;font-size:11px;border:1px solid #ded5c2;background:#fff;border-radius:8px;padding:6px 8px;color:#2b313b;outline:none;min-height:30px}
.filterbar input{flex:1;min-width:150px;max-width:320px}
.filterbar select:focus,.filterbar input:focus{border-color:#b59a62;box-shadow:0 0 0 2px rgba(216,188,132,.2)}
.filterbar .chk{font-size:11px;display:flex;align-items:center;gap:5px;color:#4c5462;white-space:nowrap}.filterbar .chk input{min-height:0;flex:none;width:14px;height:14px;max-width:none;padding:0}
.filter-count{margin-left:auto;font-family:var(--mono);font-size:10px;color:#8a7a5e;white-space:nowrap}
.cs-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:11px;align-items:start}
.cs-card{background:#fffdf8;border:1px solid var(--line);border-radius:13px;overflow:hidden;transition:box-shadow .18s,border-color .18s;min-width:0}
.cs-card:hover{border-color:#d6c6a7;box-shadow:0 6px 20px rgba(40,35,25,.08)}
.cs-card[open]{grid-column:1/-1;border-color:#d8bc84;box-shadow:0 10px 32px rgba(80,60,25,.12);background:#fffefb}
.cs-card summary{display:flex;align-items:center;gap:10px;padding:9px 11px;cursor:pointer;list-style:none;user-select:none}
.cs-card summary::-webkit-details-marker{display:none}
.cs-card summary::after{content:"＋";font-family:var(--mono);font-size:13px;color:#a58a57;margin-left:2px;flex:0 0 auto}
.cs-card[open] summary::after{content:"－"}
.cs-card summary>img{width:110px;height:62px;object-fit:cover;border-radius:8px;flex:0 0 110px;background:#121a28}
.cs-card[open] summary>img{width:190px;height:auto;max-height:130px;flex:0 0 190px}
.cs-meta{min-width:0;flex:1}
.cs-id{font-family:var(--mono);font-size:9.5px;color:#8b6630;letter-spacing:.02em;line-height:1.35;overflow-wrap:anywhere}
.cs-truth{display:flex;flex-wrap:wrap;gap:4px;margin-top:5px;align-items:center}
.tpill{font-size:10px;font-weight:800;background:#eef3ea;border:1px solid #cfdfc8;color:#315c3b;border-radius:20px;padding:2px 8px;line-height:1.4}
.gpill{font-size:9px;background:#f4efe4;border:1px solid #e4d8c2;color:#766748;border-radius:20px;padding:2px 7px;line-height:1.4}
.zpill{font-size:9px;background:#f6e9dd;border:1px solid #e6c7b2;color:#8a4b2d;border-radius:20px;padding:2px 7px;line-height:1.4}
.acc-badge{flex:0 0 auto;text-align:right;font-family:var(--mono);font-size:13px;font-weight:700;color:#315c3b;line-height:1.25}
.acc-badge small{font-size:8.5px;font-weight:400;color:#8a8377}
.acc-badge.bad{color:#a34a3e}.acc-badge.perfect{color:#1f7a4d}
.cs-body{display:grid;grid-template-columns:minmax(250px,400px) minmax(0,1fr);gap:18px;padding:12px 14px 16px;border-top:1px dashed #e6dcc8;background:#fffefb}
.cs-body>div{min-width:0}
.cs-big{display:block;width:100%;border-radius:10px;border:1px solid #e8dfcf;background:#121a28}
.cs-note{font-size:10.5px;line-height:1.75;color:#5d6674;margin-top:9px}
.cs-note code{font-size:9.5px;background:#f3eee3;padding:1px 4px;border-radius:4px;overflow-wrap:anywhere}
.cs-table{width:100%;border-collapse:collapse;font-size:10px;table-layout:fixed}
.cs-table th{text-align:left;font-family:var(--mono);font-size:8.5px;letter-spacing:.08em;color:#95866a;font-weight:600;border-bottom:1px solid #e9e0cf;padding:5px 6px;text-transform:uppercase}
.cs-table td{padding:6px 6px;border-bottom:1px solid #f1ebdf;vertical-align:middle;overflow-wrap:anywhere;line-height:1.45}
.cs-table tr:last-child td{border-bottom:none}
.cs-table .mcell{width:145px;font-weight:700;color:#222a35;font-size:10px;white-space:nowrap}
.cs-table .mcell .model-logo{flex:0 0 auto;width:18px;height:18px;border-radius:5px;box-shadow:none}
.cs-table .mcell .model-logo{margin-right:4px;vertical-align:middle}
.cs-table .mcell .model-logo img{width:11px;height:11px}
.cs-table .num{width:44px;text-align:right;font-family:var(--mono);font-size:10px;color:#5b6472}
.cs-table .good{color:#23643e;background:#f4faf5}
.cs-table .badcell{color:#9a3f35;background:#fdf3ef;font-weight:600}
.cs-table .muted{color:#b4ac9d}
.hud-table{font-size:9.5px}.hud-table th:nth-child(2),.hud-table th:nth-child(3){width:26%}
.achips{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px;align-items:center}
.achip{font-family:var(--mono);font-size:8.5px;border-radius:5px;padding:1.5px 5px;line-height:1.4;white-space:nowrap;border:1px solid #e4ded2;background:#f8f5ee;color:#71695c}
.achip.ok{background:#eef8f0;border-color:#c9e4d0;color:#276340}.achip.bad{background:#fdf1ed;border-color:#ecc8bc;color:#9e4035}.achip.mid{background:#faf4df;border-color:#e9d9ae;color:#806223}
.achip.gold{background:#fff7e4;border-color:#e5cf9f;color:#87601d;font-weight:700}.achip.cal{background:#edf2ff;border-color:#cdd9f6;color:#3452a2;font-weight:700}
.candlist{display:flex;flex-direction:column;gap:11px}
.dcand{border:1px solid #ebe2d2;border-radius:11px;padding:10px 12px;background:#fffdf8}
.dhead{display:flex;align-items:center;gap:7px;flex-wrap:wrap}
.dhead b{font-size:12px;color:#1e2530}.dscore{font-family:var(--mono);font-size:9.5px;color:#7d6a49;margin-left:auto}.dpass{font-family:var(--mono);font-size:8.5px;background:#f3eee3;color:#766748;padding:2px 6px;border-radius:5px}.dpass.gold{background:#fbf0d7;color:#83601c}
.danswer{font-size:11.5px;line-height:1.75;color:#2f3742;margin:7px 0 0;white-space:pre-wrap}
.goldline{display:flex;align-items:center;gap:4px;flex-wrap:wrap;margin-top:5px;padding-top:5px;border-top:1px dashed #eadfc8}
.goldnote{font-size:9.5px;color:#8a7a5f;line-height:1.5;flex:1;min-width:200px}
.assertbox{margin-top:12px}.assert{font-size:10px;line-height:1.6;color:#4f5866;margin:4px 0}.assert b{font-family:var(--mono);font-size:8.5px;color:#8a6b33;text-transform:uppercase;margin-right:5px}
.legacy-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:11px}
.legacy-card{display:block;text-decoration:none;background:#fffdf8;border:1px solid var(--line);border-radius:13px;padding:14px 15px;transition:box-shadow .18s,border-color .18s}
.legacy-card:hover{box-shadow:0 8px 24px rgba(40,35,25,.1);border-color:#d8bc84}
.legacy-card .lk{font-family:var(--mono);font-size:8.5px;letter-spacing:.07em;color:#9a7b45;text-transform:uppercase}
.legacy-card h4{font-size:13px;color:#18202b;margin:4px 0 5px}.legacy-card p{font-size:10.5px;line-height:1.65;color:#5e6774;margin:0}
.legacy-card code{font-size:9px;background:#f3eee3;padding:1px 4px;border-radius:4px}.legacy-card.plain{border-style:dashed}
.section-sub code,.cs-note code{font-size:9.5px;background:#f3eee3;padding:1px 4px;border-radius:4px;overflow-wrap:anywhere}
@media(max-width:1100px){.cs-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.legacy-grid{grid-template-columns:repeat(2,1fr)}.cs-body{grid-template-columns:minmax(200px,320px) minmax(0,1fr)}}
@media(max-width:760px){.cs-grid{grid-template-columns:1fr}.legacy-grid{grid-template-columns:1fr}.cs-body{grid-template-columns:1fr}.cs-card[open] summary>img{width:140px;flex:0 0 140px}.cs-card summary>img{width:92px;height:52px;flex:0 0 92px}.filterbar{position:static}.cs-table .mcell{width:108px;font-size:9px}.cs-table{font-size:9.5px}}
"""

def page():
    css = open(L("round9-decision-calibration-2026-12-26/source/site.css"), encoding="utf-8").read() + CSS_EXTRA
    hero = f"""
<section class="hero" id="top"><div class="wrap">
  <div class="eyebrow">JINBAO GAME INTELLIGENCE · CASE STUDIES · 2026.12.26</div>
  <h1>把错题，<br><em>摊开看。</em></h1>
  <p class="lede">不是看“谁第一”，是看<b>每一张图、每一条回答到底错在哪</b>。R7 状态 148 修正版、R7 强化 118 / 装备 5、R8 HUD 20 / 英雄 7 / 决策 10、R9 决策校准 20 条 + SR 20 帧——逐例原图、真值、模型两轮预测与裁判票，全摊开。</p>
  <div class="hero-meta"><span class="chip gold">CASE STUDY HUB · 328 个逐例</span><span class="chip">R4 / R6 完整旧页直达</span><span class="chip">R7 状态 148 修正版</span><span class="chip">不是新分数榜</span><span class="chip">2026-12-26</span></div>
  <div class="hero-grid">
    <div class="hstat"><div class="k">CASES · 逐例</div><div class="v">328<small>例</small></div><div class="d">148 状态 · 118 强化 · 5 装备<br>20 HUD · 7 英雄 · 10 决策 · 20 SR</div></div>
    <div class="hstat"><div class="k">CALLS · 逐例背后的调用</div><div class="v">6,620<small>次</small></div><div class="d">模型调用 6,360：R7 状态 2,960 + 强化 2,360 + 装备 100；R8 HUD 400 + 英雄 140；R9 SR 400<br>+ 决策 260：50 回答 + 150 基线裁判票 + 60 校准票</div></div>
    <div class="hstat"><div class="k">DECISION · 回答 + 裁判</div><div class="v">50<small>回答</small></div><div class="d">R8 150 裁判票 + R9 60 校准票<br>20 条作者参考 / 100 标签</div></div>
    <div class="hstat"><div class="k">LEGACY · 完整旧页</div><div class="v">02<small>页</small></div><div class="d">R4 147 张 · R6 149 张（首版归档）<br>R7 修正版 148 已在本页重建</div></div>
  </div>
  <div class="hero-cta"><a class="btn btn-gold" href="#state">先看状态 148 →</a><a class="btn btn-ghost" href="#hud">HUD 20</a><a class="btn btn-ghost" href="#decision">决策 10 + R9 校准</a><a class="btn btn-ghost" href="#sr">SR 20</a><a class="btn btn-ghost" href="{OV}">全部轮次总览 ↗</a></div>
</div></section>"""
    body = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Case Study 案例库 · 逐例看错在哪 · 金宝游戏理解评测</title>
<meta name="description" content="金宝游戏理解评测 Case Study 案例库：R7 状态148修正版、强化118、装备5、R8 HUD20/英雄7/决策10、R9 决策校准与 LoL SR 20 帧；逐例原图、真值、10模型两轮预测与裁判票，全摊开。">
<style>{css}</style></head><body>
<header class="topbar"><div class="wrap"><a class="brand" href="#top"><i></i>金宝 · Case Study<small>CASE STUDY HUB / 328 CASES</small></a><nav class="nav"><a href="#state">状态 148</a><a href="#augment">强化 118</a><a href="#hud">HUD 20</a><a href="#hero">英雄 7</a><a href="#decision">决策</a><a href="#sr">SR 20</a><a href="#legacy">R4/R6</a><a href="{LB}">分榜总览</a><a class="nav-cta" href="{OV}">总览 ↗</a></nav></div></header>
{hero}
<section class="section tight"><div class="wrap">
  <div class="notice"><b>这是逐例案例库，不是新榜单。</b>这里把 328 个案例的图、真值、两轮模型输出摊开；分数仍以各轮报告为准。R7 状态为 <b>148 帧修正版</b>（R6 首版 149 帧含重复帧，只作归档）；<b>2026-12-26 21:35 标签更正</b>：<code>lolm_e315</code>、<code>lolm_e434</code> 是复活出门，不是刷野，由 <code>jungle</code> 改回 <code>laning</code>（修正后 jungle 5 帧 / 100 次、pooled 68.0%；预测未重跑、分数重算）。R7 强化 118 张原图是本次补进公开仓库；R8 决策未人工校准；R9 作者参考是 <b>AI 单标注、in-sample、4 情境</b>，不是独立人工金标。LoL SR <b>纯刷野 0</b>，2 帧野区团战标<b>团战</b>。<b>状态名统一用中文</b>；代码键、raw 数据与 prompt 原文保留英文状态键。</div>
  <div class="warnbox"><b>怎么用：</b>每个区先看筛选条 → 点卡片展开原图与 10 模型 × 2 轮预测；红色 = 错/未命中，绿色 = 对。按难度排序的地方，最易错的在最前。看统计结论回到 <a href="{OV}">总览「现在什么还有效」</a>；看方法/边界点进各轮 REPORT。</div>
</div></section>
{state_section()}
{augment_section()}
{equip_section()}
{hud_section()}
{hero_section()}
{decision_section()}
{sr_section()}
{legacy_section()}
<footer><div class="wrap"><div><b>金宝 · Game Understanding Benchmark</b>Case Study 案例库 · 328 个逐例 · 2026-12-26<br>R7 状态 148（修正）· R7 强化 118 / 装备 5 · R8 HUD 20 / 英雄 7 / 决策 10 · R9 校准 + SR 20</div><div class="fine">本页不新增实验数字：所有预测、真值、分数来自各轮 raw；R7 状态使用 <code>round7_state_results.json</code>（148 帧 / 2,960 次）；R7 强化图片本次补入 <code>round7.../images/augment/</code>；R6 首版 149 帧 Case Study 保留归档。作者参考为 AI 单标注、in-sample、4 情境，不是独立人工金标；LoL SR 纯刷野 0。状态名统一用中文，raw 保留英文键。<br>对应文件：<a href="{REPO}/docs/case-study/index.html">case-study/index.html</a> · <a href="{OV}">全部轮次总览</a> · <a href="{REPO}/docs/benchmarks/README.md">评测索引</a> · <a href="{R9}/REPORT.md">R9 报告</a> · <a href="{R7}/REPORT.md">R7 报告</a> · <a href="{R8}/REPORT.md">R8 报告</a></div></div></footer>
<script>
(function(){{
  function apply(group, cardSel, countId, rules){{
    var cards = Array.from(document.querySelectorAll('#'+group+' .cs-card'));
    var n = 0;
    cards.forEach(function(c){{
      var ok = true;
      for (var i=0;i<rules.length;i++){{
        var r = rules[i]; var el = document.getElementById(r.id); if(!el) continue;
        var v = (el.type === 'checkbox') ? (el.checked ? '1' : '') : el.value.trim();
        if(!v) continue;
        if(r.type === 'equals'){{ if(c.getAttribute(r.attr) !== v) ok = false; }}
        else if(r.type === 'neq'){{ if(c.getAttribute(r.attr) === v) ok = false; }}
        else if(r.type === 'contains'){{ if(c.getAttribute(r.attr).toLowerCase().indexOf(v.toLowerCase()) < 0) ok = false; }}
      }}
      c.style.display = ok ? '' : 'none'; if(ok) n++;
    }});
    var el = document.getElementById(countId); if(el) el.textContent = n + ' / ' + cards.length + ' 例';
  }}
  var S = [
    ['state','stateGrid','stateCount',[{{id:'stateFilter',type:'equals',attr:'data-state'}},{{id:'gameFilter',type:'equals',attr:'data-game'}},{{id:'stateOutcome',type:'equals',attr:'data-wrong'}},{{id:'stateSearch',type:'contains',attr:'data-search'}}]],
    ['augment','augGrid','augCount',[{{id:'augOutcome',type:'equals',attr:'data-perfect'}},{{id:'augSearch',type:'contains',attr:'data-search'}}]],
    ['decision','decGrid','decCount',[{{id:'decGoldOnly',type:'equals',attr:'data-gold'}},{{id:'decSearch',type:'contains',attr:'data-search'}}]],
    ['sr','srGrid','srCount',[{{id:'srFilter',type:'equals',attr:'data-state'}},{{id:'srZone',type:'equals',attr:'data-zone'}},{{id:'srOutcome',type:'equals',attr:'data-wrong'}},{{id:'srSearch',type:'contains',attr:'data-search'}}]]
  ];
  S.forEach(function(g){{
    g[3].forEach(function(r){{ var el=document.getElementById(r.id); if(!el) return; el.addEventListener(el.type==='checkbox'?'change':'input', function(){{ apply(g[0],null,g[2],g[3]); }}); el.addEventListener('change', function(){{ apply(g[0],null,g[2],g[3]); }}); }});
    apply(g[0],null,g[2],g[3]);
  }});
}})();
</script>
</body></html>"""
    return body

def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    s = page()
    open(OUT, "w", encoding="utf-8").write(s)
    print("WROTE", OUT, len(s), "chars")

if __name__ == "__main__":
    main()
