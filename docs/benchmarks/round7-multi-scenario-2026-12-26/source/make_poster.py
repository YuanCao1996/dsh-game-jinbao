import json
import os
import re
import shutil

ROOT = r"D:\work\DSH\deliverables\round7-multi-scenario-2026-12-26"
R6 = r"D:\work\DSH\deliverables\round6-state-v2-2026-12-26"
ST = json.load(open(os.path.join(ROOT, "round7-state-summary.json"), encoding="utf-8"))
AU = json.load(open(os.path.join(ROOT, "round7-augment-summary.json"), encoding="utf-8"))
EQ = json.load(open(os.path.join(ROOT, "round7-equipment-summary.json"), encoding="utf-8"))
HU = json.load(open(os.path.join(ROOT, "round7-hud-summary.json"), encoding="utf-8"))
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


def logo(k, size=22):
    _, slug, color = META[k]
    return f'<span class="logo" style="width:{size}px;height:{size}px;background:{color}"><img src="../logos/{slug}.svg" alt=""></span>'


def css_of(path):
    s = open(path, encoding="utf-8").read()
    return re.search(r"<style>(.*?)</style>", s, re.S).group(1)


# ---------------- POSTER ----------------
css = css_of(os.path.join(R6, "poster", "poster.html"))
css += """
.logo{display:inline-flex;align-items:center;justify-content:center;border-radius:7px;flex:0 0 auto;box-shadow:0 2px 7px rgba(0,0,0,.25)}
.logo img{width:64%;height:64%;object-fit:contain;display:block}
.row{grid-template-columns:32px 26px 178px 1fr 62px;gap:8px;padding:6px 0}
.row .m{font-size:12.5px}.row .v{font-size:17px}.row .r{font-size:10px}.row .m small{font-size:8px}
.side .card{padding:11px 16px}
.winners{grid-template-columns:repeat(6,1fr)}
.win{padding:8px 11px}.win .w{font-size:10px}.win .v{font-size:15px}
.newband{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}
.nb{border:1px solid rgba(255,255,255,.13);background:rgba(255,255,255,.04);border-radius:12px;padding:9px 12px}
.nb .t{font-family:"JetBrains Mono",Consolas,monospace;font-size:8.5px;letter-spacing:.11em;color:#d8bc84;text-transform:uppercase}
.nb .h{font-size:12.5px;font-weight:700;color:#fff8ea;margin-top:2px}
.nb .d{font-size:10px;color:#aeb9c8;line-height:1.45;margin-top:1px}
.dimband{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}
.dmb{border:1px solid rgba(216,188,132,.25);background:rgba(216,188,132,.06);border-radius:12px;padding:9px 12px}
.dmb b{font-size:12px;color:#fff8ea}.dmb span{font-size:10px;color:#b9c5d5;line-height:1.45;display:block;margin-top:2px}
"""
rows = []
for i, k in enumerate(AU["ranking"], 1):
    m = AU["models"][k]; name, slug, color = META[k]
    top = " top" if i == 1 else ""
    rows.append(f'<div class="row"><div class="r{top}">{i:02d}</div>{logo(k, 21)}<div class="m">{name}<small>{k}</small></div><div class="bar"><i style="width:{m["partial"]*100:.1f}%"></i></div><div class="v">{m["partial"]*100:.1f}%</div></div>')
rows = "\n      ".join(rows)
body = f"""
<div class="poster">
  <div class="topbar"><div class="brand"><i></i>金宝 · JINBAO.AI</div><div class="meta">GAME UNDERSTANDING BENCHMARK<br>ROUND 07 / 2026.12.26</div></div>
  <div class="eyebrow">游戏理解能力评测 · 多场景扩展 · 对外发布版</div>
  <h1>多场景评测，<br><em>把理解拆开看。</em></h1>
  <p class="lede"><b>强化符文 10 模型 × 2 轮</b> + <b>装备 / HUD / 英雄 pilot</b> + <b>决策 4 情境 pilot</b>；状态基线修正为 <b>148 帧 / 2,960 次</b>。</p>

  <div class="hero">
    <div class="hero-main">
      <div class="k">强化选择识别 · TOP PARTIAL</div>
      <div class="big">98.9<small>%</small></div>
      <div class="who">DeepSeek V4.1 Flash Fast <span>强化符文 第 1</span></div>
      <div class="d">DS-base <b>98.5%</b> · Qwen <b>96.8%</b> · MiMo 92.8%<br>2,360 次调用；Kimi 20/236 非法 JSON，格式稳定性是独立风险。</div>
    </div>
    <div class="hero-stats">
      <div class="hs"><div class="n">2,360</div><div class="t"><b>强化符文</b> · 118 例 × 10 模型 × 2 轮</div></div>
      <div class="hs"><div class="n">148</div><div class="t"><b>状态帧</b> · 修正基线 / 2,960 次</div></div>
      <div class="hs"><div class="n">100%</div><div class="t"><b>英雄 pilot</b> · Kimi 10/10 全对 / 5 例 39 称号</div></div>
      <div class="hs"><div class="n">4.08</div><div class="t"><b>决策 pilot</b> · Kimi rubric 第一 / 断言 4/8</div></div>
    </div>
  </div>

  <div class="board">
    <div class="board-main">
      <div class="bt"><div class="title">强化符文 · Top 10</div><div class="sub">部分分 · 118 例 × 2 轮</div></div>
      {rows}
    </div>
    <div class="side">
      <div class="card luna-card"><div class="tag">STATE BASELINE · 148 帧</div><div class="h">Kimi <em>91.9%</em> 第一</div><div class="d">GPT-6 90.2% · DS-base 89.5%；R6 首版 149 帧含 1 张重复帧，R7 已去重；2026-12-26 再将 2 帧复活出门 jungle→laning 并重算。</div></div>
      <div class="card"><div class="tag">EQUIPMENT · HUD · PILOT</div><div class="h">装备 4 模型 <em>100%</em> · HUD Kimi <em>100%</em></div><div class="d">hover 60/60；HUD 3 seed 需固定 schema；均只 LoL。</div></div>
      <div class="card warn"><div class="tag">HERO · DECISION · PILOT</div><div class="h">英雄 Kimi <em>100%</em> · 决策 Kimi <em>4.08</em></div><div class="d">英雄 MiniMax 33%；决策断言仅 4/8、GPT-6 7/8；2 LLM 裁判、未人工校准。</div></div>
    </div>
  </div>

  <div class="winners">
    <div class="win"><div class="g">状态识别</div><div class="w">Kimi K3.2 Flash</div><div class="v">91.9%</div></div>
    <div class="win"><div class="g">强化符文</div><div class="w">DeepSeek V4.1 Flash Fast</div><div class="v">98.9%</div></div>
    <div class="win"><div class="g">装备 pilot</div><div class="w">4 models · 100%</div><div class="v">hover 60/60</div></div>
    <div class="win"><div class="g">HUD seed</div><div class="w">Kimi K3.2 Flash</div><div class="v">100%</div></div>
    <div class="win"><div class="g">英雄 pilot</div><div class="w">Kimi K3.2 Flash</div><div class="v">100%</div></div>
    <div class="win"><div class="g">决策 pilot</div><div class="w">Kimi · 断言 4/8</div><div class="v">4.08</div></div>
  </div>

  <div class="newband">
    <div class="nb"><div class="t">CORRECTION</div><div class="h">R6 149 → R7 148 帧 + 2 帧更正</div><div class="d">去重 lol_cs05；e315/e434 复活出门 jungle→laning；重算</div></div>
    <div class="nb"><div class="t">强化选择</div><div class="h">10 模型 × 2 轮</div><div class="d">2,360 次；DS-fast 98.9% / DS-base 98.5%</div></div>
    <div class="nb"><div class="t">EQUIPMENT · HUD · HERO</div><div class="h">3 个 pilot</div><div class="d">装备 4 模型 100%；HUD/英雄 Kimi 100%</div></div>
    <div class="nb"><div class="t">DECISION · PILOT</div><div class="h">4 情境 · 2 LLM 裁判</div><div class="d">Kimi 4.08 / 断言 4/8；未人工校准</div></div>
  </div>

  <div class="dimband">
    <div class="dmb"><b>可执行</b><span>说清先做什么、为什么、何时停</span></div>
    <div class="dmb"><b>针对性强</b><span>抓住经济、人数、技能、装备、目标</span></div>
    <div class="dmb"><b>证据一致</b><span>数字/英雄与输入一致，区分事实与推测</span></div>
    <div class="dmb"><b>像人说话</b><span>短句、有优先级、不堆术语</span></div>
  </div>

  <div class="qr-card">
    <div class="qr-box" id="qr"></div>
    <div class="qr-copy">
      <div class="k">OPEN SOURCE · READ THE FULL REPORT</div>
      <h3>多场景评测 · 报告与数据全开放</h3>
      <p>强化/装备/HUD/英雄逐条结果、决策 4 情境 pilot、10 类场景矩阵、rubric 与 10 情境；<br>状态修正、标签审计、完整脚本与交互看板都在仓库。</p>
      <div class="url">github.com/YuanCao1996/dsh-game-jinbao</div>
      <div class="path">docs/benchmarks/round7-multi-scenario-2026-12-26/</div>
      <div class="pills"><span class="pill">强化 10×2</span><span class="pill">装备 5 例</span><span class="pill">HUD 3 例</span><span class="pill">英雄 5 例</span><span class="pill">决策 pilot</span><span class="pill">MIT</span></div>
    </div>
  </div>

  <div class="foot"><span>2026-12-26 评估配置 · 8 Flash + 2 GPT-Luna · 10 个模型 Logo · 英雄/决策 pilot 未人工校准</span><span><b>金宝 · 游戏教练</b> / JINBAO.AI</span></div>
</div>
<script src="qrcode-generator.js"></script>
<script>
(function(){{
  var url='https://github.com/YuanCao1996/dsh-game-jinbao';
  var qr=qrcode(0,'M'); qr.addData(url); qr.make();
  document.getElementById('qr').innerHTML=qr.createSvgTag(8, 2, 'dsh-game-jinbao GitHub QR', 'dsh-game-jinbao GitHub repository');
}})();
</script>
"""
poster = f'<!doctype html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n<title>多场景评测 · Round 07 · 海报</title>\n<style>{css}</style>\n</head>\n<body>\n{body}\n</body>\n</html>\n'
open(os.path.join(ROOT, "poster", "poster.html"), "w", encoding="utf-8").write(poster)

# ---------------- BANNER ----------------
bcss = css_of(os.path.join(R6, "poster", "banner.html"))
bcss += """
.logos{display:flex;gap:5px;margin-top:7px;align-items:center}
.logo{display:inline-flex;align-items:center;justify-content:center;border-radius:6px;flex:0 0 auto}
.logo img{width:64%;height:64%;object-fit:contain;display:block}
"""
logos = "".join(logo(k, 24) for k in ST["ranking_acc"])
banner_body = f"""
<div class="banner">
  <div class="top"><div class="brand"><i></i>金宝 · JINBAO.AI</div><div>GAME UNDERSTANDING BENCHMARK · ROUND 07 · 2026.12.26</div></div>
  <div class="main">
    <div class="left">
      <div class="eye">游戏理解能力评测 · 多场景扩展 · 对外发布版</div>
      <h1>多场景评测，<em>把理解拆开看。</em></h1>
      <p><b>强化符文 10 模型 × 2 轮</b> · 2,360 次 · 装备 5 例 · HUD 3 例 · 英雄 5 例 / 39 称号 · 决策 4 情境 pilot<br>状态修正基线 148 帧 / 2,960 次；R6 首版 1 张重复帧已移除；2026-12-26 再将 2 帧复活出门 jungle→laning 并重算。</p>
    </div>
    <div class="right">
      <div class="k">强化选择 · 最高部分分</div>
      <div class="big">98.9<small>%</small></div>
      <div class="who">DeepSeek V4.1 Flash Fast <span>强化符文 第 1 · DS-base 98.5%</span></div>
      <div class="d">Kimi 90.0% 但 20/236 非法 JSON；装备/HUD/英雄 Kimi 100%；决策 Kimi 4.08 但断言 4/8</div>
      <div class="logos">{logos}</div>
    </div>
  </div>
  <div class="bottom">
    <div class="chips"><span class="chip">强化 10×2</span><span class="chip">状态 148 帧</span><span class="chip">装备 5 例</span><span class="chip">HUD 3 例</span><span class="chip">英雄 5 例</span><span class="chip">决策 pilot</span><span class="chip">MIT</span></div>
    <div class="url">github.com/YuanCao1996/dsh-game-jinbao</div>
  </div>
</div>
"""
banner = f'<!doctype html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n<title>多场景评测 · Round 07 · Banner</title>\n<style>{bcss}</style>\n</head>\n<body>\n{banner_body}\n</body>\n</html>\n'
open(os.path.join(ROOT, "poster", "banner.html"), "w", encoding="utf-8").write(banner)
shutil.copy2(os.path.join(R6, "poster", "qrcode-generator.js"), os.path.join(ROOT, "poster", "qrcode-generator.js"))
print("wrote R7 poster/banner")
