#!/usr/bin/env python3
"""Build the 2026-12 "scan-first" round posters (and the R9 banner).

Design goals:
  * one clear hook + 3 big proof points (less report-wall);
  * real game-screenshot collage for visual pull;
  * a huge, high-contrast QR ticket that states the benefit and the URL;
  * QR goes to the live benchmark hub (overview → leaderboard / Case Study).

Usage:
  py -3.12 docs/benchmarks/tools/make_scan_posters.py --only r9
  py -3.12 docs/benchmarks/tools/make_scan_posters.py            # all rounds

The generated HTML is rendered with Chrome at 1200x1800 (@2x) for poster.png
and 1600x440 (@2x) for banner.png by:
  powershell -NoProfile -File docs/benchmarks/tools/render_scan_posters.ps1
The poster QR points at the live hub (https://yuancao1996.github.io/dsh-game-jinbao/).
"""
import argparse
import os

HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.dirname(HERE)
QR_URL = "https://yuancao1996.github.io/dsh-game-jinbao/"
QR_LABEL = "dsh-game-jinbao benchmark overview QR"
URL_SHORT = "yuancao1996.github.io/dsh-game-jinbao"


ROUNDS = {
    "r9": {
        "dir": "round9-decision-calibration-2026-12-26",
        "badge": "ROUND 09",
        "date": "2026.12.26",
        "num": "09",
        "kicker": "DECISION AUDIT · 决策评审校准",
        "title": "AI 裁判，<br><em>也会看走眼。</em>",
        "title_size": "102px",
        "sub": "3 位 LLM 裁判，同一批 <b>100 个断言</b>：校准后更准，却更不一致。",
        "tags": ["20 条作者复核回答", "100 个断言", "120 票", "AI 单标注 · 非人工金标"],
        "accent": "#D7F36A",
        "stats": [
            {"num": "94", "unit": "%", "label": "GLM-5.3 对作者参考", "sub": "校准后 · 基线 89% → 94%", "hot": True},
            {"num": "90→92", "unit": "%", "label": "多数断言准确率", "sub": "校准前 → 校准后"},
            {"num": "70→40", "unit": "%", "label": "三裁判 unsafe 一致率", "sub": "校准后反而更分裂", "warn": True},
        ],
        "board_kicker": "3 LLM JUDGES · 对作者参考准确率",
        "board_title": "校准让尺子更准，却不让裁判更一致。",
        "board_side": "基线 → 校准",
        "rows": [
            {"logo": "glm", "color": "#2f5cff", "name": "GLM-5.3 Flash", "note": "unsafe 75%→95%", "before": "89%", "after": "94%"},
            {"logo": "openai", "color": "#64748b", "name": "GPT-5.6 Luna", "note": "", "before": "85%", "after": "86%"},
            {"logo": "hy4", "color": "#0052d9", "name": "Hy4.1 Flash", "note": "", "before": "87%", "after": "91%"},
        ],
        "pull_left": "更准，<br><em>不等于更一致。</em>",
        "pull_right": "校准后多数断言准确率 <b>90→92%</b>，但三裁判 unsafe 一致率 <b>70→40%</b>。口径更清楚了，共识反而更难——这是 R9 最想公开的发现。",
        "shots": {
            "main": "../images/sr/sr_11_225627_401.jpg",
            "second": "../images/sr/sr_04_225755_642.jpg",
            "caption": "真实 LoL SR 截图 · R9 附 20 帧",
        },
        "cta_kicker": "SCAN TO SEE · 微信 / 相机扫一扫",
        "cta_title": "扫码，<em>自己当裁判。</em>",
        "cta_desc": "100 个断言原文、3 位裁判的票、LoL SR 20 帧，以及全部榜单、328 个逐例与原始数据——手机直接看。",
        "foot": "AI 复核 · 单标注者 · in-sample · 4 情境；非独立人工金标，不重排模型名次。附 LoL SR 20 帧状态补充（纯刷野 0 帧）。",
        "banner_title": "AI 裁判，<em>也会看走眼。</em>",
        "banner_sub": "3 位 LLM 裁判 × 100 个断言：校准后更准，却更不一致；附 LoL SR 20 帧。",
        "banner_desc": "100 个断言原文 · 3 位裁判的票 · 328 个逐例",
        "banner_foot": "AI 复核 · 单标注者 · in-sample · 4 情境；非人工金标，不重排模型名次。",
        "inside_cards": [
            {"n": "01 / LEADERBOARD", "h": "分能力域榜单", "p": "7 个能力域，10 个模型各自排名——不合成“假总分”。"},
            {"n": "02 / CASE STUDY", "h": "328 个逐例", "p": "原图、真值、两轮预测与置信度，点开就能逐条查。"},
            {"n": "03 / OPEN DATA", "h": "裁判原文与数据", "p": "100 个断言、3 位裁判票、Prompt 与 JSON——全公开。"},
        ],
    },
    "r8": {
        "dir": "round8-sample-expansion-2026-12-26",
        "badge": "ROUND 08",
        "date": "2026.12.26",
        "num": "08",
        "kicker": "SAMPLE EXPANSION · 样本扩展",
        "title": "把 pilot，<br><em>变成样本。</em>",
        "title_size": "122px",
        "sub": "HUD 20 例、决策 10 情境、英雄 7 例——<br><b>把 3 个 seed 变成可复现的样本。</b>",
        "tags": ["HUD 3 → 20 例", "决策 4 → 10 情境", "英雄 5 → 7 例", "10 模型 × 2 轮"],
        "accent": "#B6A6FF",
        "stats": [
            {"num": "98.8", "unit": "%", "label": "GPT-6 · HUD 读数", "sub": "20 例 × 10 × 2 = 400 次", "hot": True},
            {"num": "3.97", "unit": "", "label": "GPT-6 · 决策建议", "sub": "10 情境 × 3 LLM 裁判"},
            {"num": "100", "unit": "%", "label": "Kimi · 英雄识别", "sub": "7 例 / 49 称号 · 140 次"},
        ],
        "board_kicker": "TOP SCORES · R8 扩样结果",
        "board_title": "样本变大，分数还站得住吗？",
        "board_side": "HUD / 决策 / 英雄",
        "rows": [
            {"logo": "openai", "color": "#10a37f", "name": "GPT-6 Luna", "note": "HUD 读数 · 20 例", "after": "98.8%"},
            {"logo": "openai", "color": "#10a37f", "name": "GPT-6 Luna", "note": "决策建议 · 10 情境", "after": "3.97"},
            {"logo": "kimi", "color": "#111827", "name": "Kimi K3.2 Flash", "note": "英雄识别 · 7 例 / 49 称号", "after": "100%"},
        ],
        "pull_left": "3 个 seed，<br><em>不等于一个结论。</em>",
        "pull_right": "HUD 从 3 个 seed 扩到 20 例：Kimi 从 100% 回落到 <b>91.9%（第 6）</b>；GPT-6 98.8% 第一。样本效应，是 R8 最诚实的发现。",
        "shots": {
            "main": "../images/decision_wz_teamfight.jpg",
            "second": "../images/hud_lol_tf01.jpg",
            "caption": "真实游戏截图 · R8 HUD / 决策样本",
        },
        "cta_kicker": "SCAN TO SEE · 微信 / 相机扫一扫",
        "cta_title": "扫码，<em>看实测结果。</em>",
        "cta_desc": "HUD 20 例、决策 10 情境、英雄 7 例，全部榜单与 328 个逐例——手机直接看。",
        "foot": "HUD 20 例 / 400 次 · 决策 10 情境 / 3 LLM 裁判 · 英雄 7 例 / 140 次；pilot 与 LLM 裁判结果不等于完整能力结论，决策未人工校准。",
        "banner_title": "把 pilot，<em>变成样本。</em>",
        "banner_sub": "HUD 20 例 · 决策 10 情境 · 英雄 7 例：把 3 个 seed 变成可复现的样本。",
        "banner_desc": "HUD / 决策 / 英雄样本 · 完整榜单 · 328 个逐例",
        "banner_foot": "pilot 扩样；决策未人工校准；样本结果不等于完整能力结论。",
    },
    "r7": {
        "dir": "round7-multi-scenario-2026-12-26",
        "badge": "ROUND 07",
        "date": "2026.12.26",
        "num": "07",
        "kicker": "MULTI-SCENARIO · 多场景评测",
        "title": "把理解，<br><em>拆开看。</em>",
        "title_size": "128px",
        "sub": "强化、状态、装备、HUD、英雄、决策——<b>六条评测线</b>，<br>各自排名，不合成一个总分。",
        "tags": ["强化符文 10×2 / 2,360 次", "装备 / HUD / 英雄 pilot", "决策 4 情境 pilot", "状态 148 帧"],
        "accent": "#FFB45E",
        "stats": [
            {"num": "98.9", "unit": "%", "label": "DS-fast · 强化符文", "sub": "10 模型 × 2 轮 · 2,360 次", "hot": True},
            {"num": "91.9", "unit": "%", "label": "Kimi · 状态识别", "sub": "148 帧 · 标签更正后"},
            {"num": "100", "unit": "%", "label": "装备识别 · 4 模型并列", "sub": "5 例 pilot · hover 60/60"},
        ],
        "board_kicker": "LINE LEADERS · 各评测线第一",
        "board_title": "六条线，各自排名，不合成总分。",
        "board_side": "各线最高分",
        "rows": [
            {"logo": "deepseek", "color": "#4d6bfe", "name": "DeepSeek V4.1 Flash Fast", "note": "强化符文 · 部分分", "after": "98.9%"},
            {"logo": "kimi", "color": "#111827", "name": "Kimi K3.2 Flash", "note": "状态识别 · 148 帧", "after": "91.9%"},
            {"logo": "kimi", "color": "#111827", "name": "Kimi K3.2 Flash", "note": "HUD / 英雄 pilot", "after": "100%"},
        ],
        "pull_left": "不只问总分，<br><em>要问哪一题。</em>",
        "pull_right": "强化断层领先、状态 148 帧、装备 4 模型并列 100%——同一批模型，在不同能力上并不是同一个排名。",
        "shots": {
            "main": "../../round6-state-v2-2026-12-26/images/r6_lol_tf05.jpg",
            "second": "../../round6-state-v2-2026-12-26/images/r6_lol_tf01.jpg",
            "caption": "真实 LoL 截图 · R7 多场景基准",
        },
        "cta_kicker": "SCAN TO SEE · 微信 / 相机扫一扫",
        "cta_title": "扫码，<em>看完整能力榜。</em>",
        "cta_desc": "完整榜单、328 个逐例、全部报告与原始数据——手机直接看。",
        "foot": "强化 2,360 次 · 状态 148 帧 / 2,960 次 · 装备 / HUD / 英雄 / 决策 pilot；pilot 不当作完整能力结论。",
        "banner_title": "把理解，<em>拆开看。</em>",
        "banner_sub": "六条评测线各自排名，不合成总分；强化 2,360 次、状态 148 帧。",
        "banner_desc": "完整榜单 · 全部报告 · 328 个逐例",
        "banner_foot": "pilot 不当作完整能力结论；状态 148 帧含 2026-12-26 标签更正。",
    },
    "r6": {
        "dir": "round6-state-v2-2026-12-26",
        "badge": "ROUND 06",
        "date": "2026.12.26",
        "num": "06",
        "kicker": "STATE UNDERSTANDING v2 · 状态理解",
        "title": "谁更懂<br><em>这一局？</em>",
        "title_size": "128px",
        "sub": "同一批 <b>149 帧</b>真实游戏截图，<b>10 个大模型 × 2 轮</b>——看清 UI，<br>才算看懂这一局。",
        "tags": ["149 帧真实截图", "10 个模型 × 2 轮", "2,980 次计分调用", "状态理解 v2"],
        "accent": "#5CE7D2",
        "stats": [
            {"num": "91.3", "unit": "%", "label": "Kimi · 状态识别总榜", "sub": "272/298 · 五端宏平均 90.6%", "hot": True},
            {"num": "2,980", "unit": "次", "label": "10 模型 × 2 轮", "sub": "149 帧 · 5 端 · 14 个状态"},
            {"num": "+4.8", "unit": "pt", "label": "视觉升级平均提升", "sub": "共同 141 帧 · 9/10 模型提升"},
        ],
        "board_kicker": "TOP MODELS · 状态识别总榜",
        "board_title": "Kimi 第一；GPT-6 与 DS-base 并列第 2。",
        "board_side": "总准确率 · 前 3 / 10",
        "rows": [
            {"logo": "kimi", "color": "#111827", "name": "Kimi K3.2 Flash", "note": "五端宏平均 90.6%", "after": "91.3%"},
            {"logo": "openai", "color": "#10a37f", "name": "GPT-6 Luna", "note": "JCC PC 95.2% · 阵亡 100%", "after": "89.6%"},
            {"logo": "deepseek", "color": "#4d6bfe", "name": "DeepSeek V4.1 Flash", "note": "LoL 93.9% · 王者 95.2%", "after": "89.6%"},
        ],
        "pull_left": "看清 UI，<br><em>才算看懂。</em>",
        "pull_right": "R6 把旧图重制成 1024px 轻量脱敏，再让 10 个模型考同一批 149 帧：Kimi 91.3% 第一，但 LoL 只有 84.9%——<b>总榜第一 ≠ 每个端都第一</b>。",
        "shots": {
            "main": "../images/r6_lol_tf04.jpg",
            "second": "../images/r6_lol_tf02.jpg",
            "caption": "真实 LoL 截图 · 149 帧中的一帧",
        },
        "cta_kicker": "SCAN TO SEE · 微信 / 相机扫一扫",
        "cta_title": "扫码，<em>看谁更懂这局。</em>",
        "cta_desc": "149 帧逐图、10 模型两轮预测、全部提示词与原始数据——手机直接看。",
        "foot": "状态理解 v2 · 149 帧 / 5 端 / 14 状态 / 10 模型 × 2 轮；刷野/打野 5 帧小样本；LoL PC 为 ARAM，无经典野区。",
        "banner_title": "谁更懂<em>这一局？</em>",
        "banner_sub": "149 帧真实截图 × 10 模型 × 2 轮：Kimi 91.3% 第一，但 LoL 仅 84.9%。",
        "banner_desc": "149 帧逐图 · 10 模型两轮预测 · 原始数据",
        "banner_foot": "刷野/打野 5 帧小样本；LoL PC 为 ARAM，无经典野区。",
    },
}


def poster_html(c):
    accent = c["accent"]
    default_inside = [
        {"n": "01 / LEADERBOARD", "h": "分能力域榜单", "p": "7 个能力域，10 个模型各自排名——不合成“假总分”。"},
        {"n": "02 / CASE STUDY", "h": "328 个逐例", "p": "原图、真值、两轮预测与置信度，点开就能逐条查。"},
        {"n": "03 / OPEN DATA", "h": "全部原文与数据", "p": "Prompt、两轮预测、完整报告与脚本——全公开。"},
    ]
    inside_cards = "".join(
        f'<div class="ic"><div class="n">{x["n"]}</div><h4>{x["h"]}</h4><p>{x["p"]}</p></div>'
        for x in c.get("inside_cards", default_inside)
    )
    stats = "".join(
        f'<div class="stat{" hot" if s.get("hot") else ""}{" warn" if s.get("warn") else ""}">'
        f'<div class="num">{s["num"]}<span>{s["unit"]}</span></div>'
        f'<div class="lab">{s["label"]}</div><div class="ssub">{s["sub"]}</div></div>'
        for s in c["stats"]
    )
    rows = []
    for r in c["rows"]:
        before = f'<span class="jbefore">{r["before"]}</span><span class="jarrow">→</span>' if r.get("before") else ""
        note = f'<small>{r["note"]}</small>' if r.get("note") else ""
        rows.append(
            f'<div class="jrow"><span class="jlogo" style="background:{r.get("color", "#243247")}"><img src="../logos/{r["logo"]}.svg?v=2" alt=""></span>'
            f'<div class="jname">{r["name"]}{note}</div>{before}'
            f'<div class="jcal">{r["after"]}</div></div>'
        )
    rows = "".join(rows)
    tags = "".join(f'<span class="tag{" on" if i == 0 else ""}">{t}</span>' for i, t in enumerate(c["tags"]))
    shot = c["shots"]
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=1200">
<title>{c["badge"]} · 游戏理解评测 · 海报</title>
<style>
:root{{--accent:{accent};--gold:#D8BC84;--ink:#08111F;--cream:#F8F2E6}}
*{{box-sizing:border-box}}
html,body{{margin:0;padding:0;background:#040A12}}
.poster{{position:relative;width:1200px;height:1800px;overflow:hidden;background:#07101D;color:#F7F2E7;padding:44px 56px 30px;display:flex;flex-direction:column;font-family:"Inter","Noto Sans SC","Microsoft YaHei",sans-serif}}
.bg{{position:absolute;inset:0;z-index:0;background:
  radial-gradient(760px 540px at 91% 12%,rgba(36,196,176,.24),transparent 62%),
  radial-gradient(700px 560px at 2% 54%,rgba(216,188,132,.15),transparent 64%),
  radial-gradient(700px 500px at 78% 90%,rgba(215,243,106,.09),transparent 65%),
  linear-gradient(152deg,#060D18 0%,#0C182A 50%,#07111D 100%)}}
.bg:after{{content:"";position:absolute;inset:0;opacity:.22;background-image:linear-gradient(rgba(255,255,255,.09) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.09) 1px,transparent 1px);background-size:72px 72px;mask-image:linear-gradient(to bottom,rgba(0,0,0,.75),transparent 78%)}}
.poster>*{{position:relative;z-index:1}}
.top{{display:flex;justify-content:space-between;align-items:center;gap:18px;flex:0 0 auto}}
.brand{{display:flex;align-items:center;gap:12px}}
.gem{{width:11px;height:11px;background:var(--gold);transform:rotate(45deg);box-shadow:0 0 0 5px rgba(216,188,132,.14)}}
.brand .name{{font-family:"Noto Serif SC","Songti SC","SimSun",serif;font-size:22px;font-weight:700;letter-spacing:.08em;color:#FFF8EA}}
.brand .sub{{font-family:"JetBrains Mono",Consolas,monospace;font-size:10.5px;letter-spacing:.15em;color:#8FA0B4;margin-left:5px}}
.topright{{display:flex;align-items:center;gap:10px}}
.rp{{border:1px solid rgba(216,188,132,.45);color:var(--gold);padding:7px 13px;border-radius:99px;font-family:"JetBrains Mono",Consolas,monospace;font-size:11.5px;letter-spacing:.11em;background:rgba(216,188,132,.08)}}
.scanpill{{background:var(--accent);color:#0A1220;font-weight:800;font-size:12px;padding:8px 13px;border-radius:99px;letter-spacing:.02em;white-space:nowrap}}
.hero{{position:relative;display:grid;grid-template-columns:minmax(0,1fr) 438px;gap:24px;align-items:center;margin-top:28px;min-height:468px;flex:0 0 auto}}
.kicker{{display:flex;align-items:center;gap:10px;font-family:"JetBrains Mono",Consolas,monospace;font-size:12.5px;letter-spacing:.15em;color:var(--gold);text-transform:uppercase}}
.kicker:before{{content:"";width:34px;height:1px;background:var(--gold);display:block}}
h1{{font-family:"Noto Serif SC","Songti SC","STSong","SimSun",serif;font-size:{c["title_size"]};line-height:1.08;font-weight:700;letter-spacing:.003em;margin:14px 0 0;color:#FFF8EA}}
h1 em{{font-style:normal;color:var(--accent);position:relative;white-space:nowrap}}
.subcopy{{font-size:22px;line-height:1.64;color:#C8D3DF;margin:18px 0 0;max-width:632px;font-weight:400}}
.subcopy b{{color:#FFF6DF;font-weight:700}}
.tags{{display:flex;gap:8px;flex-wrap:wrap;margin-top:17px;max-width:610px}}
.tag{{border:1px solid rgba(255,255,255,.17);background:rgba(255,255,255,.045);border-radius:99px;padding:6px 11px;font-size:12px;color:#D8E1EB;white-space:nowrap}}
.tag.on{{border-color:var(--accent);color:var(--accent);background:rgba(255,255,255,.035)}}
.shots{{position:relative;height:455px}}
.ghost{{position:absolute;right:-14px;top:-32px;font-family:"Noto Serif SC","Songti SC","SimSun",serif;font-weight:700;font-size:290px;line-height:1;color:transparent;-webkit-text-stroke:1px rgba(255,255,255,.09);pointer-events:none;z-index:0;letter-spacing:-.06em}}
.shot{{position:absolute;border-radius:17px;overflow:hidden;border:1px solid rgba(255,255,255,.22);background:#0d1726;box-shadow:0 24px 54px rgba(0,0,0,.52)}}
.shot img{{display:block;width:100%;height:100%;object-fit:cover;object-position:center 42%}}
.shot.main{{width:440px;height:280px;right:0;top:54px;transform:rotate(2.4deg);z-index:2}}
.shot.second{{width:328px;height:215px;left:0;top:236px;transform:rotate(-5deg);opacity:.96;z-index:1}}
.cap{{position:absolute;left:18px;bottom:14px;z-index:3;display:inline-flex;align-items:center;gap:6px;background:rgba(6,13,24,.84);border:1px solid rgba(255,255,255,.18);color:#E9EEF5;border-radius:99px;padding:6px 10px;font-size:11px;backdrop-filter:blur(6px)}}
.capdot{{width:6px;height:6px;border-radius:50%;background:var(--accent);display:inline-block}}
.stats{{display:grid;grid-template-columns:1.1fr 1fr 1fr;gap:12px;margin-top:12px;flex:0 0 auto}}
.stat{{border:1px solid rgba(255,255,255,.12);background:rgba(255,255,255,.045);border-radius:16px;padding:14px 19px 13px;min-height:150px;display:flex;flex-direction:column;justify-content:center;position:relative;overflow:hidden}}
.stat:before{{content:"";position:absolute;left:0;top:0;bottom:0;width:3px;background:rgba(255,255,255,.12)}}
.stat.hot:before{{background:var(--accent)}}
.stat.warn:before{{background:#FF7B6B}}
.num{{font-family:"Noto Serif SC","Songti SC","STSong","SimSun",serif;font-size:74px;font-weight:700;line-height:1;color:#FFF8EA;letter-spacing:-.02em;white-space:nowrap}}
.num span{{font-family:"Inter","Noto Sans SC",sans-serif;font-size:23px;color:var(--gold);font-weight:500;margin-left:3px;letter-spacing:0}}
.stat.hot .num{{color:var(--accent)}}
.stat.warn .num{{color:#FF9284}}
.lab{{font-size:14.5px;color:#EEF3F9;font-weight:600;margin-top:8px;line-height:1.35}}
.ssub{{font-size:11.5px;color:#93A3B6;margin-top:3px;line-height:1.4}}
.board{{margin-top:12px;border:1px solid rgba(255,255,255,.12);background:rgba(9,16,29,.56);border-radius:18px;padding:15px 20px 9px;flex:0 0 auto}}
.bhead{{display:flex;justify-content:space-between;align-items:flex-end;gap:18px;padding-bottom:8px}}
.bk{{font-family:"JetBrains Mono",Consolas,monospace;font-size:10.5px;letter-spacing:.12em;color:var(--gold);text-transform:uppercase}}
.bt{{font-family:"Noto Serif SC","Songti SC","SimSun",serif;font-size:23px;font-weight:700;color:#FFF8EA;margin-top:3px;line-height:1.35}}
.bside{{font-family:"JetBrains Mono",Consolas,monospace;font-size:10.5px;color:#9DABBF;white-space:nowrap;letter-spacing:.03em;padding-bottom:3px}}
.jrow{{display:flex;align-items:center;gap:11px;padding:7px 0;border-top:1px solid rgba(255,255,255,.075)}}
.jlogo{{display:inline-flex;align-items:center;justify-content:center;width:26px;height:26px;border-radius:7px;flex:0 0 26px;overflow:hidden}}
.jlogo img{{width:15px;height:15px;object-fit:contain;display:block}}
.jname{{flex:1;min-width:0;font-size:14.5px;font-weight:600;color:#EFF4FA;line-height:1.3}}
.jname small{{display:block;font-family:"JetBrains Mono",Consolas,monospace;font-size:9.5px;font-weight:400;color:#92A2B6;margin-top:1px}}
.jbefore{{font-family:"Noto Serif SC","Songti SC","SimSun",serif;font-size:24px;color:#91A2B5;line-height:1;white-space:nowrap}}
.jarrow{{color:#6F8298;font-size:19px;line-height:1}}
.jcal{{font-family:"Noto Serif SC","Songti SC","SimSun",serif;font-size:29px;font-weight:700;color:var(--accent);min-width:76px;text-align:right;line-height:1;white-space:nowrap}}
.inside{{margin-top:14px;flex:0 0 auto}}
.ihead{{display:flex;justify-content:space-between;align-items:flex-end;gap:20px;margin-bottom:8px}}
.ik{{font-family:"JetBrains Mono",Consolas,monospace;font-size:10.5px;letter-spacing:.12em;color:var(--gold);text-transform:uppercase}}
.it{{font-family:"Noto Serif SC","Songti SC","SimSun",serif;font-size:26px;font-weight:700;color:#FFF8EA;margin-top:2px;line-height:1.35}}
.iside{{font-size:11.5px;color:#95A5B8;padding-bottom:3px;white-space:nowrap}}
.igrid{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}}
.ic{{border:1px solid rgba(255,255,255,.11);background:rgba(255,255,255,.035);border-radius:15px;padding:10px 15px 10px;min-height:104px;position:relative;overflow:hidden}}
.ic .n{{font-family:"JetBrains Mono",Consolas,monospace;font-size:10.5px;letter-spacing:.14em;color:var(--accent)}}
.ic h4{{font-family:"Noto Serif SC","Songti SC","SimSun",serif;font-size:22px;font-weight:700;color:#FFF8EA;margin:4px 0 3px;line-height:1.25}}
.ic p{{font-size:12px;line-height:1.5;color:#A9B5C4;margin:0}}
.pull{{display:grid;grid-template-columns:1.06fr 1fr;gap:30px;align-items:center;margin-top:12px;border-top:1px solid rgba(216,188,132,.30);border-bottom:1px solid rgba(216,188,132,.30);padding:9px 2px 10px;flex:0 0 auto}}
.pq{{font-family:"Noto Serif SC","Songti SC","STSong","SimSun",serif;font-size:46px;line-height:1.22;font-weight:700;color:#FFF8EA;letter-spacing:.005em}}
.pq em{{font-style:normal;color:var(--accent)}}
.pr{{font-size:14.5px;line-height:1.68;color:#B5C1CF}}
.pr b{{color:#FFF1D3;font-weight:700}}
.qr-card{{margin-top:auto;background:var(--cream);color:#0B1322;border-radius:24px;padding:24px 28px;display:grid;grid-template-columns:minmax(0,1fr) 342px;gap:24px;align-items:center;position:relative;overflow:hidden;box-shadow:0 26px 64px rgba(0,0,0,.34)}}
.qr-card:before{{content:"";position:absolute;left:0;top:0;bottom:0;width:6px;background:var(--accent)}}
.qr-kick{{display:flex;align-items:center;gap:8px;font-family:"JetBrains Mono",Consolas,monospace;font-size:11px;letter-spacing:.12em;color:#7E642A;font-weight:700;text-transform:uppercase}}
.qdot{{width:7px;height:7px;border-radius:50%;background:#1D9D82;display:inline-block;box-shadow:0 0 0 4px rgba(29,157,130,.12)}}
.qr-title{{font-family:"Noto Serif SC","Songti SC","STSong","SimSun",serif;font-size:58px;line-height:1.22;font-weight:700;color:#0A1220;margin:8px 0 9px;letter-spacing:.005em}}
.qr-title em{{font-style:normal;color:#0A1220;background:linear-gradient(180deg,transparent 56%,var(--accent) 56%,var(--accent) 94%,transparent 94%);padding:0 3px}}
.qr-desc{{font-size:16.5px;line-height:1.64;color:#4B4F57;max-width:600px}}
.qr-urlrow{{display:flex;align-items:center;gap:8px;margin-top:11px;font-family:"JetBrains Mono",Consolas,monospace;font-size:13px;font-weight:700;color:#0B1322}}
.qr-side{{display:flex;flex-direction:column;align-items:center;gap:7px}}
.qr-hint{{display:inline-flex;align-items:center;gap:6px;background:#0B1322;color:#fff;border-radius:99px;padding:6px 12px;font-size:11px;letter-spacing:.03em;white-space:nowrap}}
.qr-hint b{{color:var(--accent);font-weight:700}}
.qr-box{{width:316px;height:316px;background:#fff;border-radius:16px;padding:13px;display:flex;align-items:center;justify-content:center;border:1px solid #E3DAC8;box-shadow:0 10px 26px rgba(11,19,34,.18)}}
.qr-box svg{{display:block;width:100%;height:100%}}
.qr-tiny{{font-size:10.5px;color:#7B786D;letter-spacing:.02em}}
.foot{{display:flex;justify-content:space-between;gap:18px;align-items:flex-end;margin-top:15px;font-size:10.5px;line-height:1.5;color:#8E9CAE;flex:0 0 auto}}
.foot b{{color:#D8BC84;font-weight:600}}
.fine{{max-width:820px}}
</style>
</head>
<body>
<div class="poster">
  <div class="bg"></div>
  <div class="top">
    <div class="brand"><span class="gem"></span><span class="name">金宝 · 游戏理解评测</span><span class="sub">JINBAO.AI</span></div>
    <div class="topright"><span class="rp">{c["badge"]} · {c["date"]}</span><span class="scanpill">扫码看榜 →</span></div>
  </div>

  <div class="hero">
    <div class="hcopy">
      <div class="kicker">{c["kicker"]}</div>
      <h1>{c["title"]}</h1>
      <p class="subcopy">{c["sub"]}</p>
      <div class="tags">{tags}</div>
    </div>
    <div class="shots">
      <div class="ghost">{c["num"]}</div>
      <div class="shot second"><img src="{shot["second"]}" alt="游戏截图"></div>
      <div class="shot main"><img src="{shot["main"]}" alt="游戏截图"></div>
      <div class="cap"><span class="capdot"></span>{shot["caption"]}</div>
    </div>
  </div>

  <div class="stats">{stats}</div>

  <div class="board">
    <div class="bhead"><div><div class="bk">{c["board_kicker"]}</div><div class="bt">{c["board_title"]}</div></div><div class="bside">{c["board_side"]}</div></div>
    {rows}
  </div>

  <div class="inside">
    <div class="ihead"><div><div class="ik">WHAT YOU GET · 扫码能看到</div><div class="it">不是一张结论图，是可逐条翻的评测。</div></div><div class="iside">4 轮评测 · 10 个模型 · 328 个逐例 · 100% 公开</div></div>
    <div class="igrid">{inside_cards}</div>
  </div>

  <div class="pull"><div class="pq">{c["pull_left"]}</div><div class="pr">{c["pull_right"]}</div></div>

  <div class="qr-card">
    <div class="qrcopy">
      <div class="qr-kick"><span class="qdot"></span>{c["cta_kicker"]}</div>
      <div class="qr-title">{c["cta_title"]}</div>
      <div class="qr-desc">{c["cta_desc"]}</div>
      <div class="qr-urlrow"><span>→</span> {URL_SHORT}</div>
    </div>
    <div class="qr-side">
      <div class="qr-hint"><b>微信 / 相机</b> 扫一扫 · 免费看</div>
      <div class="qr-box" id="qr"></div>
      <div class="qr-tiny">长按图片识别二维码 · 手机直接看</div>
    </div>
  </div>

  <div class="foot"><div class="fine">{c["foot"]}</div><div><b>金宝 · 游戏教练</b> / JINBAO.AI</div></div>
</div>
<script src="qrcode-generator.js"></script>
<script>
(function(){{
  var url='{QR_URL}';
  var qr=qrcode(0,'M'); qr.addData(url); qr.make();
  document.getElementById('qr').innerHTML=qr.createSvgTag(8, 4, '{QR_LABEL}', 'Open benchmark overview');
}})();
</script>
</body>
</html>
"""


def banner_html(c):
    accent = c["accent"]
    bstats = "".join(
        f'<div class="bstat{" hot" if s.get("hot") else ""}"><div class="bn">{s["num"]}<span>{s["unit"]}</span></div>'
        f'<div class="bl">{s["label"]}</div></div>'
        for s in c["stats"]
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=1600">
<title>{c["badge"]} · 游戏理解评测 · Banner</title>
<style>
:root{{--accent:{accent};--gold:#D8BC84;--cream:#F8F2E6}}
*{{box-sizing:border-box}}
html,body{{margin:0;padding:0;background:#040A12}}
.banner{{position:relative;width:1600px;height:440px;overflow:hidden;background:#07101D;color:#F7F2E7;padding:27px 46px 21px;display:flex;flex-direction:column;font-family:"Inter","Noto Sans SC","Microsoft YaHei",sans-serif}}
.bbg{{position:absolute;inset:0;z-index:0;background:
  radial-gradient(620px 340px at 92% 8%,rgba(36,196,176,.22),transparent 64%),
  radial-gradient(620px 380px at 4% 70%,rgba(216,188,132,.14),transparent 66%),
  linear-gradient(145deg,#060D18,#0C182A 55%,#07111D)}}
.bbg:after{{content:"";position:absolute;inset:0;opacity:.20;background-image:linear-gradient(rgba(255,255,255,.08) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.08) 1px,transparent 1px);background-size:64px 64px;mask-image:linear-gradient(to bottom,rgba(0,0,0,.7),transparent 85%)}}
.banner>*{{position:relative;z-index:1}}
.btop{{display:flex;justify-content:space-between;align-items:center;flex:0 0 auto}}
.brand{{display:flex;align-items:center;gap:10px}}
.gem{{width:9px;height:9px;background:var(--gold);transform:rotate(45deg);box-shadow:0 0 0 4px rgba(216,188,132,.14)}}
.brand .name{{font-family:"Noto Serif SC","Songti SC","SimSun",serif;font-size:19px;font-weight:700;letter-spacing:.08em;color:#FFF8EA}}
.brand .sub{{font-family:"JetBrains Mono",Consolas,monospace;font-size:9.5px;letter-spacing:.14em;color:#8FA0B4;margin-left:3px}}
.btr{{display:flex;align-items:center;gap:9px}}
.brp{{border:1px solid rgba(216,188,132,.45);color:var(--gold);padding:6px 11px;border-radius:99px;font-family:"JetBrains Mono",Consolas,monospace;font-size:10px;letter-spacing:.1em;background:rgba(216,188,132,.08)}}
.bpill{{background:var(--accent);color:#0A1220;font-weight:800;font-size:10.5px;padding:7px 11px;border-radius:99px;white-space:nowrap}}
.bmain{{display:grid;grid-template-columns:minmax(0,1fr) 600px;gap:26px;align-items:center;flex:1;min-height:0;margin-top:6px}}
.bkick{{display:flex;align-items:center;gap:9px;font-family:"JetBrains Mono",Consolas,monospace;font-size:11px;letter-spacing:.15em;color:var(--gold);text-transform:uppercase}}
.bkick:before{{content:"";width:28px;height:1px;background:var(--gold);display:block}}
.bh1{{font-family:"Noto Serif SC","Songti SC","STSong","SimSun",serif;font-size:73px;line-height:1.08;font-weight:700;color:#FFF8EA;margin:7px 0 6px;white-space:nowrap;letter-spacing:.002em}}
.bh1 em{{font-style:normal;color:var(--accent)}}
.bsub{{font-size:18.5px;line-height:1.55;color:#C7D2DE;margin:0;max-width:850px}}
.bstats{{display:flex;gap:22px;align-items:flex-end;margin-top:11px}}
.bstat{{border-left:2px solid rgba(216,188,132,.36);padding-left:10px}}
.bstat.hot{{border-left-color:var(--accent)}}
.bn{{font-family:"Noto Serif SC","Songti SC","STSong","SimSun",serif;font-size:30px;font-weight:700;line-height:1;color:#FFF8EA;white-space:nowrap}}
.bn span{{font-family:"Inter","Noto Sans SC",sans-serif;font-size:13px;color:var(--gold);margin-left:2px;font-weight:500}}
.bstat.hot .bn{{color:var(--accent)}}
.bl{{font-size:10.5px;color:#A7B4C3;margin-top:3px;white-space:nowrap}}
.bqr{{background:var(--cream);color:#0B1322;border-radius:22px;padding:15px 17px;display:grid;grid-template-columns:minmax(0,1fr) 232px;gap:15px;align-items:center;position:relative;overflow:hidden;box-shadow:0 20px 46px rgba(0,0,0,.34)}}
.bqr:before{{content:"";position:absolute;left:0;top:0;bottom:0;width:5px;background:var(--accent)}}
.bqk{{display:flex;align-items:center;gap:7px;font-family:"JetBrains Mono",Consolas,monospace;font-size:9.5px;letter-spacing:.11em;color:#7E642A;font-weight:700;text-transform:uppercase}}
.bqdot{{width:6px;height:6px;border-radius:50%;background:#1D9D82;display:inline-block;box-shadow:0 0 0 3px rgba(29,157,130,.12)}}
.bqt{{font-family:"Noto Serif SC","Songti SC","STSong","SimSun",serif;font-size:29px;line-height:1.24;font-weight:700;color:#0A1220;margin:6px 0 5px;letter-spacing:.004em}}
.bqt em{{font-style:normal;background:linear-gradient(180deg,transparent 56%,var(--accent) 56%,var(--accent) 94%,transparent 94%);padding:0 2px}}
.bqd{{font-size:11.5px;line-height:1.55;color:#4B4F57}}
.bqu{{font-family:"JetBrains Mono",Consolas,monospace;font-size:10.5px;font-weight:700;margin-top:5px;color:#0B1322;white-space:nowrap}}
.bqside{{display:flex;flex-direction:column;align-items:center;gap:4px}}
.bhint{{display:inline-flex;align-items:center;gap:4px;background:#0B1322;color:#fff;border-radius:99px;padding:4px 9px;font-size:9px;white-space:nowrap}}
.bhint b{{color:var(--accent);font-weight:700}}
.bqbox{{width:232px;height:232px;background:#fff;border-radius:13px;padding:9px;display:flex;align-items:center;justify-content:center;border:1px solid #E3DAC8;box-shadow:0 7px 18px rgba(11,19,34,.16)}}
.bqbox svg{{display:block;width:100%;height:100%}}
.btiny{{font-size:8.5px;color:#7B786D;letter-spacing:.01em}}
.bfoot{{display:flex;justify-content:space-between;align-items:center;gap:16px;font-size:9.5px;line-height:1.4;color:#8E9CAE;margin-top:6px;flex:0 0 auto}}
.bfoot b{{color:#D8BC84;font-weight:600}}
</style>
</head>
<body>
<div class="banner">
  <div class="bbg"></div>
  <div class="btop"><div class="brand"><span class="gem"></span><span class="name">金宝 · 游戏理解评测</span><span class="sub">JINBAO.AI</span></div><div class="btr"><span class="brp">{c["badge"]} · {c["date"]}</span><span class="bpill">扫码看完整评测 →</span></div></div>
  <div class="bmain">
    <div class="bleft">
      <div class="bkick">{c["kicker"]}</div>
      <h1 class="bh1">{c["banner_title"]}</h1>
      <p class="bsub">{c["banner_sub"]}</p>
      <div class="bstats">{bstats}</div>
    </div>
    <div class="bqr">
      <div class="bql"><div class="bqk"><span class="bqdot"></span>SCAN TO SEE · 微信 / 相机扫一扫</div><div class="bqt">{c["cta_title"]}</div><div class="bqd">{c["banner_desc"]}</div><div class="bqu">→ {URL_SHORT}</div></div>
      <div class="bqside"><div class="bhint"><b>微信 / 相机</b> 扫一扫 · 免费看</div><div class="bqbox" id="qr"></div><div class="btiny">长按图片识别 · 手机直接看</div></div>
    </div>
  </div>
  <div class="bfoot"><div>{c["banner_foot"]}</div><div><b>金宝 · 游戏教练</b> / JINBAO.AI</div></div>
</div>
<script src="qrcode-generator.js"></script>
<script>
(function(){{
  var url='{QR_URL}';
  var qr=qrcode(0,'M'); qr.addData(url); qr.make();
  document.getElementById('qr').innerHTML=qr.createSvgTag(8, 4, '{QR_LABEL}', 'Open benchmark overview');
}})();
</script>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=sorted(ROUNDS), default=None)
    args = ap.parse_args()
    keys = [args.only] if args.only else list(ROUNDS)
    for key in keys:
        c = ROUNDS[key]
        out = os.path.join(BENCH, c["dir"], "poster", "poster.html")
        with open(out, "w", encoding="utf-8") as f:
            f.write(poster_html(c))
        print("wrote", out)
        bout = os.path.join(BENCH, c["dir"], "poster", "banner.html")
        with open(bout, "w", encoding="utf-8") as f:
            f.write(banner_html(c))
        print("wrote", bout)


if __name__ == "__main__":
    main()
