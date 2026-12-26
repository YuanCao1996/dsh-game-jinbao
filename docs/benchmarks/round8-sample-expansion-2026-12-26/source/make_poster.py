import json, os, re, shutil

ROOT = r"D:\work\DSH\deliverables\round8-sample-expansion-2026-12-26"
R7 = r"D:\work\DSH\deliverables\round7-multi-scenario-2026-12-26"
HU = json.load(open(os.path.join(ROOT, "round8-hud-summary.json"), encoding="utf-8"))
DE = json.load(open(os.path.join(ROOT, "round8-decision-summary.json"), encoding="utf-8"))
HE = json.load(open(os.path.join(ROOT, "round8-hero-summary.json"), encoding="utf-8"))
JUDGED = json.load(open(os.path.join(ROOT, "raw", "round8_decision_judged_rows.json"), encoding="utf-8"))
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
    return f'<span class="logo" style="width:{size}px;height:{size}px;background:{color}"><img src="../logos/{slug}.svg?v=2" alt=""></span>'


def css_of(path):
    s = open(path, encoding="utf-8").read()
    return re.search(r"<style>(.*?)</style>", s, re.S).group(1)


# ---------------- POSTER ----------------
css = css_of(os.path.join(R7, "poster", "poster.html"))
# keep only base styles from R7 poster that fit R8; R7 page-specific classes are fine.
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
for i, k in enumerate(HU["ranking"][:8], 1):
    m = HU["models"][k]; name, slug, color = META[k]
    top = " top" if i == 1 else ""
    rows.append(f'<div class="row"><div class="r{top}">{i:02d}</div>{logo(k, 21)}<div class="m">{name}<small>{k}</small></div><div class="bar"><i style="width:{m["mean_partial"]*100:.1f}%"></i></div><div class="v">{m["mean_partial"]*100:.1f}%</div></div>')
rows = "\n      ".join(rows)
body = f"""
<div class="poster">
  <div class="topbar"><div class="brand"><i></i>金宝 · JINBAO.AI</div><div class="meta">GAME UNDERSTANDING BENCHMARK<br>ROUND 08 / 2026.12.26</div></div>
  <div class="eyebrow">游戏理解能力评测 · 样本扩展 · 对外发布版</div>
  <h1>把 pilot，<br><em>变成样本。</em></h1>
  <p class="lede"><b>HUD 3 → 20 例</b> + <b>决策 4 → 10 情境 / 3 裁判</b> + <b>英雄 5 → 7 例 / 49 称号</b>；状态 148 帧 / 强化 10×2 / 装备 5 例沿用 R7。</p>

  <div class="hero">
    <div class="hero-main">
      <div class="k">HUD READING · 20 CASES · TOP FIELD SCORE</div>
      <div class="big">98.8<small>%</small></div>
      <div class="who">GPT-6 Luna <span>HUD 20 例 第 1</span></div>
      <div class="d">38/40 全字段全对；DS-base / DS-fast <b>96.9%</b>；Kimi 91.9%<br>固定 JSON schema 后 9/10 模型 100% 合规；KDA 死亡数最弱。</div>
    </div>
    <div class="hero-stats">
      <div class="hs"><div class="n">20</div><div class="t"><b>HUD 例数</b> · 3 seed → 20 例 / 400 次</div></div>
      <div class="hs"><div class="n">10</div><div class="t"><b>决策情境</b> · 5 候选 × 3 LLM 裁判</div></div>
      <div class="hs"><div class="n">7</div><div class="t"><b>英雄样本</b> · 49 称号 / 140 次</div></div>
      <div class="hs"><div class="n">3</div><div class="t"><b>LLM 裁判</b> · 50 回答 / 150 裁判票</div></div>
    </div>
  </div>

  <div class="board">
    <div class="board-main">
      <div class="bt"><div class="title">HUD 读数 · Top 8</div><div class="sub">20 例 × 10 模型 × 2 轮 · 字段级</div></div>
      {rows}
    </div>
    <div class="side">
      <div class="card luna-card"><div class="tag">DECISION · 10 情境</div><div class="h">GPT-6 <em>3.97</em> · 断言 18/30</div><div class="d">unsafe 7/30；DS-base / DS-fast 证据一致仅 2.18 / 2.42、unsafe 22–23/30；未人工校准，不进主榜。</div></div>
      <div class="card"><div class="tag">HERO · 7 例 / 49 称号</div><div class="h">Kimi <em>100%</em> · 13/14 全对</div><div class="d">DS-base / DS-fast 97.1%；MiniMax 28.6%（合法 5/14）；cs02 上排 75% 最难。</div></div>
      <div class="card warn"><div class="tag">JUDGES · 仍不一致</div><div class="h">unsafe 一致率 <em>62%</em> · 分差 0.87</div><div class="d">80/150 票 unsafe 不能当真实幻觉率；需人工金标；R7 dead-01 等级误读已更正。</div></div>
    </div>
  </div>

  <div class="winners">
    <div class="win"><div class="g">HUD 20</div><div class="w">GPT-6 Luna</div><div class="v">98.8%</div></div>
    <div class="win"><div class="g">决策 10</div><div class="w">GPT-6 · 断言 18/30</div><div class="v">3.97</div></div>
    <div class="win"><div class="g">英雄 7</div><div class="w">Kimi K3.2 Flash</div><div class="v">100%</div></div>
    <div class="win"><div class="g">状态 · R7</div><div class="w">Kimi K3.2 Flash</div><div class="v">91.9%</div></div>
    <div class="win"><div class="g">强化 · R7</div><div class="w">DeepSeek V4.1 Flash Fast</div><div class="v">98.9%</div></div>
    <div class="win"><div class="g">装备 · R7</div><div class="w">4 models · 100%</div><div class="v">hover 60/60</div></div>
  </div>

  <div class="newband">
    <div class="nb"><div class="t">FIXED SCHEMA</div><div class="h">HUD 40/40 · 9/10 模型</div><div class="d">字段名 ≠ schema；写死结构后合规</div></div>
    <div class="nb"><div class="t">DECISION · 10 SCENARIOS</div><div class="h">3 裁判 / 150 票</div><div class="d">must_cover 一致 92%；unsafe 仅 62%</div></div>
    <div class="nb"><div class="t">HERO · 7 CASES</div><div class="h">49 称号 · 素材上限</div><div class="d">Kimi 100%；多输出不罚看 exact</div></div>
    <div class="nb"><div class="t">R7 ERRATUM</div><div class="h">dead-01：等级不可见</div><div class="d">顶部 10 是 CS，不是等级；R8 已修正</div></div>
  </div>

  <div class="dimband">
    <div class="dmb"><b>可执行</b><span>说清先做什么、为什么、何时停</span></div>
    <div class="dmb"><b>针对性强</b><span>抓住经济、人数、技能、装备、目标</span></div>
    <div class="dmb"><b>证据一致</b><span>数字/状态/英雄与输入一致，区分事实与推测</span></div>
    <div class="dmb"><b>像人说话</b><span>短句、有优先级、不堆术语</span></div>
  </div>

  <div class="qr-card">
    <div class="qr-box" id="qr"></div>
    <div class="qr-copy">
      <div class="k">OPEN SOURCE · READ THE FULL REPORT</div>
      <h3>样本扩展 · 报告与数据全开放</h3>
      <p>HUD 20 例、决策 10 情境 / 150 裁判票、英雄 7 例逐条结果；<br>固定 schema、unsafe 边界、R7 更正与完整脚本都在仓库。</p>
      <div class="url">github.com/YuanCao1996/dsh-game-jinbao</div>
      <div class="path">docs/benchmarks/round8-sample-expansion-2026-12-26/</div>
      <div class="pills"><span class="pill">HUD 20 例</span><span class="pill">决策 10 情境</span><span class="pill">英雄 7 例</span><span class="pill">3 裁判</span><span class="pill">MIT</span></div>
    </div>
  </div>

  <div class="foot"><span>2026-12-26 评估配置 · 8 Flash + 2 GPT-Luna · 10 个模型 Logo · 状态/强化/装备沿用 R7 · 决策未人工校准</span><span><b>金宝 · 游戏教练</b> / JINBAO.AI</span></div>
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
poster = f'<!doctype html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n<title>把 pilot 变成样本 · Round 08 · 海报</title>\n<style>{css}</style>\n</head>\n<body>\n{body}\n</body>\n</html>\n'
open(os.path.join(ROOT, "poster", "poster.html"), "w", encoding="utf-8").write(poster)

# ---------------- BANNER ----------------
bcss = css_of(os.path.join(R7, "poster", "banner.html"))
bcss += """
.logos{display:flex;gap:5px;margin-top:7px;align-items:center}
.logo{display:inline-flex;align-items:center;justify-content:center;border-radius:6px;flex:0 0 auto}
.logo img{width:64%;height:64%;object-fit:contain;display:block}
"""
logos = "".join(logo(k, 24) for k in HU["ranking"])
banner_body = f"""
<div class="banner">
  <div class="top"><div class="brand"><i></i>金宝 · JINBAO.AI</div><div>GAME UNDERSTANDING BENCHMARK · ROUND 08 · 2026.12.26</div></div>
  <div class="main">
    <div class="left">
      <div class="eye">游戏理解能力评测 · 样本扩展 · 对外发布版</div>
      <h1>把 pilot，<em>变成样本。</em></h1>
      <p><b>HUD 3 → 20 例</b> · 400 次 · <b>决策 4 → 10 情境</b> × 3 LLM 裁判 · <b>英雄 5 → 7 例 / 49 称号</b><br>固定 schema；R7 dead-01 等级更正；2026-12-26 状态 2 帧标签更正；状态 148 帧 / 强化 10×2 / 装备 5 例沿用 R7。</p>
    </div>
    <div class="right">
      <div class="k">HUD · 20 CASES · TOP FIELD SCORE</div>
      <div class="big">98.8<small>%</small></div>
      <div class="who">GPT-6 Luna <span>HUD 第 1 · 38/40 全对 · DS-base/DS-fast 96.9%</span></div>
      <div class="d">决策 GPT-6 3.97（断言 18/30，未校准）；英雄 Kimi 100%；裁判 unsafe 一致率仅 62%</div>
      <div class="logos">{logos}</div>
    </div>
  </div>
  <div class="bottom">
    <div class="chips"><span class="chip">HUD 20 例</span><span class="chip">决策 10 情境</span><span class="chip">英雄 7 例</span><span class="chip">3 裁判</span><span class="chip">固定 schema</span><span class="chip">MIT</span></div>
    <div class="url">github.com/YuanCao1996/dsh-game-jinbao</div>
  </div>
</div>
"""
banner = f'<!doctype html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n<title>把 pilot 变成样本 · Round 08 · Banner</title>\n<style>{bcss}</style>\n</head>\n<body>\n{banner_body}\n</body>\n</html>\n'
open(os.path.join(ROOT, "poster", "banner.html"), "w", encoding="utf-8").write(banner)
shutil.copy2(os.path.join(R7, "poster", "qrcode-generator.js"), os.path.join(ROOT, "poster", "qrcode-generator.js"))
print("wrote R8 poster/banner")
