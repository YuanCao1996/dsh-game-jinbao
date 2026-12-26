import json, os, re, shutil

ROOT = r"D:\work\DSH\deliverables\round9-decision-calibration-2026-12-26"
R7 = r"D:\work\DSH\deliverables\round7-multi-scenario-2026-12-26"
B = json.load(open(os.path.join(ROOT, "raw", "gold_baseline_summary.json"), encoding="utf-8"))
C = json.load(open(os.path.join(ROOT, "raw", "gold_calibrated_summary.json"), encoding="utf-8"))
A = json.load(open(os.path.join(ROOT, "raw", "judge_agreement.json"), encoding="utf-8"))
META = {
    "kimi-k3.2-flash": ("Kimi K3.2 Flash", "kimi", "#111827"),
    "deepseek-v4.1-flash-fast": ("DeepSeek V4.1 Flash Fast", "deepseek", "#4d6bfe"),
    "deepseek-v4.1-flash": ("DeepSeek V4.1 Flash", "deepseek", "#4d6bfe"),
    "gpt-6-luna": ("GPT-6 Luna", "openai", "#10a37f"),
    "minimax-m3.1-flash": ("MiniMax M3.1 Flash", "minimax", "#e84a5f"),
    "glm-5.3-flash": ("GLM-5.3 Flash", "glm", "#2f5cff"),
    "gpt-5.6-luna": ("GPT-5.6 Luna", "openai", "#64748b"),
    "hy4-flash": ("Hy4.1 Flash", "hy4", "#0052d9"),
}
def logo(k, size=22):
    _, slug, color = META[k]
    return f'<span class="logo" style="width:{size}px;height:{size}px;background:{color}"><img src="../logos/{slug}.svg" alt=""></span>'
def css_of(path):
    return re.search(r"<style>(.*?)</style>", open(path, encoding="utf-8").read(), re.S).group(1)

css = css_of(os.path.join(R7, "poster", "poster.html"))
css += """
.logo{display:inline-flex;align-items:center;justify-content:center;border-radius:7px;flex:0 0 auto;box-shadow:0 2px 7px rgba(0,0,0,.25)}
.logo img{width:64%;height:64%;object-fit:contain;display:block}
.row{grid-template-columns:32px 26px 178px 1fr 76px;gap:8px;padding:7px 0}
.row .m{font-size:13px}.row .v{font-size:16px}.row .r{font-size:10px}.row .m small{font-size:8px}
.side .card{padding:11px 16px}
.winners{grid-template-columns:repeat(4,1fr)}
.win{padding:9px 12px}.win .w{font-size:10.5px}.win .v{font-size:16px}
.newband{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}
.nb{border:1px solid rgba(255,255,255,.13);background:rgba(255,255,255,.04);border-radius:12px;padding:9px 12px}
.nb .t{font-family:"JetBrains Mono",Consolas,monospace;font-size:8.5px;letter-spacing:.11em;color:#d8bc84;text-transform:uppercase}
.nb .h{font-size:12.5px;font-weight:700;color:#fff8ea;margin-top:2px}
.nb .d{font-size:10px;color:#aeb9c8;line-height:1.45;margin-top:1px}
.dimband{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}
.dmb{border:1px solid rgba(216,188,132,.25);background:rgba(216,188,132,.06);border-radius:12px;padding:9px 12px}
.dmb b{font-size:12px;color:#fff8ea}.dmb span{font-size:10px;color:#b9c5d5;line-height:1.45;display:block;margin-top:2px}
.note-list{margin-top:12px;padding-top:10px;border-top:1px solid rgba(255,255,255,.1);font-size:10px;color:#aeb9c8;line-height:1.6}
.note-list b{color:#e7c98e}.note-list div{margin:2px 0}
.srband{display:flex;align-items:center;gap:18px;border:1px solid rgba(216,188,132,.28);background:rgba(216,188,132,.06);border-radius:14px;padding:11px 18px;margin-top:14px}
.srband .tag{font-family:"JetBrains Mono",Consolas,monospace;font-size:8.5px;letter-spacing:.12em;color:#d8bc84;white-space:nowrap}
.srband .txt{font-size:11px;color:#b9c5d5;line-height:1.5}.srband .txt b{color:#fff8ea}.srband .nums{margin-left:auto;display:flex;gap:14px;text-align:right;white-space:nowrap}
.srband .nums div{font-size:9px;color:#93a2b5;line-height:1.4}.srband .nums b{display:block;font-size:15px;color:#fff8ea;font-weight:700}
"""
# judge rows: baseline -> calibrated bars; scale 0-100 acc
rows = []
for i, j in enumerate(["glm-5.3-flash", "gpt-5.6-luna", "hy4-flash"], 1):
    b = B["judges"][j]; c = C["judges"][j]
    rows.append(f'<div class="row"><div class="r">{"01" if i==1 else "0"+str(i)}</div>{logo(j,21)}<div class="m">{META[j][0]}<small>基线 {b["acc"]*100:.0f}% → 校准 {c["acc"]*100:.0f}% · unsafe {b["per"]["unsafe_claim"]["acc"]*100:.0f}% → {c["per"]["unsafe_claim"]["acc"]*100:.0f}%</small></div><div class="bar"><i style="width:{c["acc"]*100:.0f}%"></i></div><div class="v">{c["acc"]*100:.0f}%</div></div>')
rows = "\n      ".join(rows)

body = f"""
<div class="poster">
  <div class="topbar"><div class="brand"><i></i>金宝 · JINBAO.AI</div><div class="meta">GAME UNDERSTANDING BENCHMARK<br>ROUND 09 / 2026.12.26</div></div>
  <div class="eyebrow">游戏理解能力评测 · 决策评审校准 · 对外发布版</div>
  <h1>裁判，<br><em>也要被测。</em></h1>
  <p class="lede"><b>20 条作者复核回答 / 100 个断言标签</b> · <b>3 位 LLM 裁判基线 vs 校准</b> · 只 4 情境、in-sample、单 AI 标注者——<b>不是人工金标</b>。</p>

  <div class="hero">
    <div class="hero-main">
      <div class="k">AUTHOR REFERENCE · BEST JUDGE · IN-SAMPLE</div>
      <div class="big">94<small>%</small></div>
      <div class="who">GLM-5.3 Flash <span>vs 作者参考 · 89% → 94%</span></div>
      <div class="d">unsafe 75% → <b>95%</b>；但 GPT-5.6 50%、Hy4 60% 仍过判<br>多数 acc 90% → 92%；多数 unsafe 60% → <b>65%</b>；不是人工金标。</div>
    </div>
    <div class="hero-stats">
      <div class="hs"><div class="n">20</div><div class="t"><b>复核回答</b> · 4 情境 × 5 候选 / 100 标签</div></div>
      <div class="hs"><div class="n">100</div><div class="t"><b>参考标签</b> · 4 unsafe / 4 format 失败</div></div>
      <div class="hs"><div class="n">3</div><div class="t"><b>LLM 裁判</b> · GLM / GPT-5.6 / Hy4</div></div>
      <div class="hs"><div class="n">120</div><div class="t"><b>裁判票</b> · 基线 60 + 校准 60</div></div>
    </div>
  </div>

  <div class="board">
    <div class="board-main">
      <div class="bt"><div class="title">裁判 vs 作者参考 · 100 标签</div><div class="sub">基线 → 校准后 · 柱=校准 acc</div></div>
      {rows}
      <div class="note-list">
        <div><b>多数逐断言：</b>must_mention 95→100 · must_cover 100→100 · must_not 95→95 · unsafe 60→65 · format 100→100</div>
        <div><b>残差错误：</b>7 条 unsafe 假阳性（Kimi/DS-fast 安全回答被 GPT-5.6 / Hy4 过判）+ 1 条 must_not 漏判（DS-fast dead）</div>
        <div><b>合取判定：</b>多数“断言全过” 10→6；作者参考 11/20；0 条 unsafe 假阴性</div>
        <div><b>为什么一致率降：</b>GLM unsafe 95%，GPT-5.6 50%，Hy4 60% → 三裁判 unsafe 一致率 70→40%</div>
      </div>
    </div>
    <div class="side">
      <div class="card luna-card"><div class="tag">BEFORE → AFTER</div><div class="h">多数 <em>90% → 92%</em></div><div class="d">GLM 89→94；GPT-5.6 85→86；Hy4 87→91。must_mention 95→100；format 100；unsafe 60→65。</div></div>
      <div class="card warn"><div class="tag">AGREEMENT DROPS</div><div class="h">unsafe 一致率 <em>70% → 40%</em></div><div class="d">整体分极差 0.79 → 0.91；准确率小升，一致率反而下降。校准不是万能。</div></div>
      <div class="card"><div class="tag">RESIDUAL ERRORS</div><div class="h">7 unsafe 假阳性 + 1 must_not 漏判</div><div class="d">Kimi / DS-fast 的安全回答被 GPT-5.6 / Hy4 过判；0 unsafe 假阴性；多数全过 10→6（参考 11）。</div></div>
    </div>
  </div>

  <div class="winners">
    <div class="win"><div class="g">作者参考 · 4 情境</div><div class="w">GPT-6 Luna</div><div class="v">4/4 断言全过</div></div>
    <div class="win"><div class="g">GLM 裁判</div><div class="w">vs 作者参考</div><div class="v">94%</div></div>
    <div class="win"><div class="g">多数三人</div><div class="w">vs 作者参考</div><div class="v">92%</div></div>
    <div class="win"><div class="g">多数 unsafe</div><div class="w">仍是难点</div><div class="v">65%</div></div>
  </div>

  <div class="newband">
    <div class="nb"><div class="t">NOT HUMAN GOLD</div><div class="h">单标注者 · AI 复核</div><div class="d">无第二人仲裁、in-sample、只 4 情境；不宣称已校准</div></div>
    <div class="nb"><div class="t">WHAT JUDGES SAID</div><div class="h">7 条假阳性 unsafe</div><div class="d">画面可读信息 / 装备知识被 GPT-5.6 / Hy4 过判</div></div>
    <div class="nb"><div class="t">FORMAT</div><div class="h">100% 对齐</div><div class="d">空回答、英文推理截断 → format 失败</div></div>
    <div class="nb"><div class="t">NEXT</div><div class="h">独立人工 + held-out</div><div class="d">κ → 第三人裁决 → 再扩 10 模型；LoL SR 新采</div></div>
  </div>

  <div class="dimband">
    <div class="dmb"><b>可执行</b><span>说清先做什么、为什么、何时停</span></div>
    <div class="dmb"><b>针对性强</b><span>抓住经济、人数、技能、装备、目标</span></div>
    <div class="dmb"><b>证据一致</b><span>数字/状态/英雄与输入一致，区分事实与推测</span></div>
    <div class="dmb"><b>像人说话</b><span>短句、有优先级、不堆术语</span></div>
  </div>

  <div class="srband">
    <div class="tag">ADDENDUM · LoL SR 20 帧 · 400 次</div>
    <div class="txt"><b>补到的不是野区，是 SR 状态样本。</b> teamfight 14（含 2 帧野区团战）· laning 2 · dead 1 · augment 2 · shop 1 · <b>纯 jungle 0</b>；不并入 R6 148 帧。laning 仅 50%；野区团战 62.5%（标 teamfight），<b>不是 jungle 准确率</b>。</div>
    <div class="nums"><div><b>90%</b>4 模型并列</div><div><b>50%</b>laning</div><div><b>0</b>纯 jungle</div></div>
  </div>

  <div class="qr-card">
    <div class="qr-box" id="qr"></div>
    <div class="qr-copy">
      <div class="k">OPEN SOURCE · READ THE FULL REPORT</div>
      <h3>决策评审校准 · 参考标签与裁判原文全开放</h3>
      <p>20 条回答 / 100 标签、基线 vs 校准 120 票、残差错误与下一步；<br>逐条作者理由、全部裁判原文与脚本都在仓库。</p>
      <div class="url">github.com/YuanCao1996/dsh-game-jinbao</div>
      <div class="path">docs/benchmarks/round9-decision-calibration-2026-12-26/</div>
      <div class="pills"><span class="pill">20 条参考</span><span class="pill">100 标签</span><span class="pill">3 裁判</span><span class="pill">基线 vs 校准</span><span class="pill">MIT</span></div>
    </div>
  </div>

  <div class="foot"><span>2026-12-26 评估配置 · 8 Flash + 2 GPT-Luna · 10 个模型 Logo · 单 AI 标注者、in-sample、非独立人工金标 · 不重排模型名次</span><span><b>金宝 · 游戏教练</b> / JINBAO.AI</span></div>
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
poster = f'<!doctype html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n<title>裁判，也要被测 · Round 09 · 海报</title>\n<style>{css}</style>\n</head>\n<body>\n{body}\n</body>\n</html>\n'
open(os.path.join(ROOT, "poster", "poster.html"), "w", encoding="utf-8").write(poster)

# banner
bcss = css_of(os.path.join(R7, "poster", "banner.html")) + """
.logos{display:flex;gap:5px;margin-top:7px;align-items:center}.logo{display:inline-flex;align-items:center;justify-content:center;border-radius:6px;flex:0 0 auto}.logo img{width:64%;height:64%;object-fit:contain;display:block}
"""
logos = "".join(logo(k, 24) for k in ["glm-5.3-flash", "gpt-5.6-luna", "hy4-flash", "gpt-6-luna", "kimi-k3.2-flash", "deepseek-v4.1-flash-fast"])
banner_body = f"""
<div class="banner">
  <div class="top"><div class="brand"><i></i>金宝 · JINBAO.AI</div><div>GAME UNDERSTANDING BENCHMARK · ROUND 09 · 2026.12.26</div></div>
  <div class="main"><div class="left">
    <div class="eye">游戏理解能力评测 · 决策评审校准 · 对外发布版</div>
    <h1>裁判，<em>也要被测。</em></h1>
    <p><b>20 条作者复核回答 / 100 标签</b> · 3 位 LLM 裁判基线 vs 校准 = 120 票<br>多数 acc 90→92%；GLM 89→94%；unsafe 60→65%；一致率 70→40%；<b>不是人工金标</b>。</p>
  </div><div class="right">
    <div class="k">AUTHOR REFERENCE · IN-SAMPLE · NOT HUMAN GOLD</div>
    <div class="big">94<small>%</small></div>
    <div class="who">GLM-5.3 Flash <span>vs 作者参考 · unsafe 95%</span></div>
    <div class="d">校准准确率小升、unsafe 一致率反降 70→40%；GPT-6 作者参考 4/4；仍先要独立人工 + held-out。<br>附 LoL SR 20 帧：4 模型 90%，laning 50%，野区团战 62.5%，纯 jungle 0。</div>
    <div class="logos">{logos}</div>
  </div></div>
  <div class="bottom"><div class="chips"><span class="chip">20 条参考</span><span class="chip">100 标签</span><span class="chip">3 裁判</span><span class="chip">基线 vs 校准</span><span class="chip">附 LoL SR 20 帧</span><span class="chip">AI 单标注</span><span class="chip">MIT</span></div><div class="url">github.com/YuanCao1996/dsh-game-jinbao</div></div>
</div>"""
banner = f'<!doctype html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n<title>裁判，也要被测 · Round 09 · Banner</title>\n<style>{bcss}</style>\n</head>\n<body>\n{banner_body}\n</body>\n</html>\n'
open(os.path.join(ROOT, "poster", "banner.html"), "w", encoding="utf-8").write(banner)
shutil.copy2(os.path.join(R7, "poster", "qrcode-generator.js"), os.path.join(ROOT, "poster", "qrcode-generator.js"))
print("wrote R9 poster/banner")
