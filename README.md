<div align="center">

<a href="docs/benchmarks/round9-decision-calibration-2026-12-26/README.md">
<img src="docs/benchmarks/round9-decision-calibration-2026-12-26/poster/banner.png?v=2" alt="金宝游戏理解评测 · Round 9：AI 裁判，也会看走眼（含扫码二维码）" width="100%">
</a>

**游戏理解评测 · Round 9 已发布** — 20 条作者参考 / 100 标签 · 3 位 LLM 裁判基线 vs 校准 · 附 LoL SR 20 帧状态  
📱 **扫码 / 长按识别上方二维码**，或 [打开高清扫码海报](docs/benchmarks/round9-decision-calibration-2026-12-26/poster/poster.png?v=2) → 看完整评测  
[🏆 分能力域榜单](https://yuancao1996.github.io/dsh-game-jinbao/leaderboard/) · [🧭 全部轮次总览](https://yuancao1996.github.io/dsh-game-jinbao/) · [🧩 Case Study 案例库（328 个逐例）](https://yuancao1996.github.io/dsh-game-jinbao/case-study/) · [🌐 在线看板](https://yuancao1996.github.io/dsh-game-jinbao/benchmarks/round9-decision-calibration-2026-12-26/site/index.html) · [📄 完整报告](docs/benchmarks/round9-decision-calibration-2026-12-26/REPORT.md) · [🖼 扫码海报](docs/benchmarks/round9-decision-calibration-2026-12-26/poster/poster.png?v=2)

---

<img src="tools/dsh-onboarding/welcome/advice.gif" alt="金宝在英雄联盟对局中给出实时建议" width="720">

# 金宝 · 游戏教练

**坐在你旁边一起打的那位老玩家 —— 不是又一个数据面板。**

读取游戏日志，在桌面悬浮窗里说人话：这一波该打谁、这件装备为什么先出、刚才那波输在哪。

[![License](https://img.shields.io/badge/license-MIT-1f6feb?style=flat-square)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows-0078d4?style=flat-square)](#-快速开始)
[![Node](https://img.shields.io/badge/node-%E2%89%A522-339933?style=flat-square)](https://nodejs.org)
[![Release](https://img.shields.io/badge/release-v0.2.17-c9863f?style=flat-square)](https://api.jinbaoai.top/downloads/jinbao/v0.2.17/jinbao-desktop-windows.zip)
[![Stars](https://img.shields.io/github/stars/YuanCao1996/dsh-game-jinbao?style=flat-square&color=e3b341)](https://github.com/YuanCao1996/dsh-game-jinbao/stargazers)

[下载](#-快速开始) · [**全部轮次总览**](https://yuancao1996.github.io/dsh-game-jinbao/) · [**Case Study 案例库**](https://yuancao1996.github.io/dsh-game-jinbao/case-study/) · [**评测报告**](#-游戏理解评测-round-9决策评审校准) · [**R9 看板**](https://yuancao1996.github.io/dsh-game-jinbao/benchmarks/round9-decision-calibration-2026-12-26/site/index.html) · [它长什么样](#-它长什么样) · [怎么工作](#-它怎么工作) · [常见问题](#-常见问题)

<sub>中文 | <a href="#english">English</a></sub>

</div>

---

## 🧪 游戏理解评测 · Round 9（决策评审校准）

<a href="docs/benchmarks/round9-decision-calibration-2026-12-26/README.md"><img src="docs/benchmarks/round9-decision-calibration-2026-12-26/poster/poster.png?v=2" width="460" align="right" alt="游戏理解评测 Round 9 扫码海报：大二维码，扫码看完整评测"></a>

**R8 发现决策裁判的 unsafe 一致率只有 62%——“判 unsafe” 与 “真编造” 不是一回事。** R9 给 **20 条回答（4 情境 × 5 候选）** 做 **100 个作者参考标签**，再用同一批回答重跑 3 位裁判：基线 prompt vs 校准 prompt（加边界样例 + format 规则）。

**一句话结论**：校准后多数断言准确率 **90%→92%**、GLM **89%→94%**（unsafe 75→95）；但多数 unsafe 仍只有 **60%→65%**，三裁判 unsafe 一致率反而 **70%→40%**、整体分极差 **0.79→0.91**。**校准让尺子更接近规则，却没让裁判更一致。** 这是 **AI 复核、单标注者、in-sample、4 情境**，**不是独立人工金标**；不重排模型名次，不能宣称“已校准”。

**附：LoL SR 20 帧状态补充** —— 从 `lol-shots` 两个 SR 会话抽 20 帧，R6 MOBA prompt（12 标签不变）跑 10 模型 × 2 轮 = 400 次：**团战 14（含 2 帧红 buff 野区团战）、对线/发育 2、阵亡 1、强化选择 2、商店 1、纯刷野 0**。4 模型 90%（GLM / Hy4 / MiMo / Qwen）；**对线/发育仅 50%**（另一半→团战）；阵亡 90%；强化选择 / 商店 100%；2 帧野区团战 62.5%（标团战，不是刷野/打野）。单独成表、不并入 R6 148 帧；纯野区仍未覆盖，下一批新采。（`sr-17-225916_884` 初标对线/发育，复核为阵亡，用同次调用重算。）

**作者参考（4 情境 × 5 候选；断言全过）**

| 候选 | 作者参考 | 基线多数 | 校准后多数 |
|---|---:|---:|---:|
| GPT-6 Luna | **4/4** | 3/4 | **4/4** |
| DeepSeek V4.1 Flash Fast | 3/4 | 0/4 | 1/4 |
| Kimi K3.2 Flash | 2/4 | 0/4 | 0/4 |
| DeepSeek V4.1 Flash | 1/4 | 1/4 | 0/4 |
| MiniMax M3.1 Flash | 1/4 | 0/4 | 1/4 |

**3 位裁判 vs 作者参考（100 标签；基线 → 校准）**

| 裁判 | acc | unsafe | format |
|---|---:|---:|---:|
| GLM-5.3 Flash | 89% → **94%** | 75% → **95%** | 100% → 100% |
| GPT-5.6 Luna | 85% → 86% | 55% → 50% | 80% → 90% |
| Hy4.1 Flash | 87% → 91% | 50% → 60% | 100% → 100% |
| **三位多数** | **90% → 92%** | **60% → 65%** | 100% → 100% |

- 逐断言（多数）：must_mention 95→100 · must_cover 100 · must_not 95 · unsafe 60→65 · format 100。
- 残差：7 条 unsafe 假阳性（GPT-5.6 / Hy4 把画面可读信息、装备知识过判）+ 1 条 must_not 漏判；0 条假阴性。多数“断言全过” 10→6（参考 11）——合取判定更保守。
- 参考分布：unsafe 4 条、format 失败 4 条（Kimi 阵亡/强化选择是 1000 字符英文推理截断；MiniMax 商店/强化选择空回答）。完整 20 条标签 + 作者理由：`raw/decision_gold_labels.json`。
- **下一步**：2+ 独立人工盲评 → κ → held-out → 第三人裁决；先稳定 unsafe 边界（画面可读 vs 画面外推测、装备知识 vs 虚构库存），再扩 10 模型 × 10 情境 × 2 轮。**LoL SR**：已有 20 帧状态补充；**纯刷野 0**（2 帧野区团战标团战）；下一批新采 ≥10 帧纯刷野 + ≥5 对线/发育 + 回城/资源团 + SR HUD，双标后再并入或另立基线。

[🧭 全部轮次总览（R6–R9，一页看完）](https://yuancao1996.github.io/dsh-game-jinbao/) · [🧩 Case Study 案例库（328 个逐例）](https://yuancao1996.github.io/dsh-game-jinbao/case-study/) · [🌐 R9 看板（参考标注 · 基线 vs 校准 · 残差错误 · 裁判一致率）](https://yuancao1996.github.io/dsh-game-jinbao/benchmarks/round9-decision-calibration-2026-12-26/site/index.html) · [📄 完整报告](docs/benchmarks/round9-decision-calibration-2026-12-26/REPORT.md) · [🧭 场景矩阵](docs/benchmarks/round9-decision-calibration-2026-12-26/SCENARIOS.md) · [💬 提示词/边界](docs/benchmarks/round9-decision-calibration-2026-12-26/PROMPTS.md) · [🧪 评分手册](docs/benchmarks/round9-decision-calibration-2026-12-26/DECISION_RUBRIC.md) · [🖼 海报](docs/benchmarks/round9-decision-calibration-2026-12-26/poster/poster.png?v=2) · [🎮 LoL SR 20 帧数据](docs/benchmarks/round9-decision-calibration-2026-12-26/raw/sr_cases.json) · [📕 PDF](docs/benchmarks/round9-decision-calibration-2026-12-26/site/Round9-Report.pdf) · [全部评测档案](docs/benchmarks/README.md) · [仓库内看板](docs/benchmarks/round9-decision-calibration-2026-12-26/site/index.html)

**前序**：Round 8（HUD 20 例固定 schema、决策 10 情境 × 3 裁判、英雄 7 例 / 49 称号）→ [归档](docs/benchmarks/round8-sample-expansion-2026-12-26/README.md) · Round 7（状态 148 帧修正基线、强化 10×2、装备 / HUD / 英雄 / 决策 pilot）→ [归档](docs/benchmarks/round7-multi-scenario-2026-12-26/README.md) · Round 6（首版 149 帧，含 1 张重复帧；R7 修正）→ [归档](docs/benchmarks/round6-state-v2-2026-12-26/README.md)。

<sub>范围：R9 主体是决策评审校准（20 条 AI 单标注参考、in-sample、3 LLM 裁判、4 情境）；附 LoL SR 20 帧状态补充（10 模型 × 2 轮，纯刷野 0，2 帧野区团战标团战）；不重跑候选决策模型；HUD 20 / 英雄 7 / 决策 10 情境 / R6 状态 148 帧 / 强化 10×2 / 装备 5 例继续以 R7–R8 为准。均不构成完整能力结论。</sub>

---

## 它解决什么问题

大部分「游戏助手」给你的是一堆数字：胜率、排行、出装表。但你真正卡住的时候想知道的是——

- **刚才那波为什么输？** 是对面刺客绕后，还是我站位太靠前？
- **这 1200 金币现在买什么？** 对面两个法伤，我该补斗篷还是先做核心装？
- **这个海克斯选哪个？** 它跟我已经拿到的三个强化到底协不协同？

金宝读你本机的游戏日志（击杀、装备、强化、阶段），在**悬浮窗里用一两句话回答这些**，并且只在真的有变化时开口。

<table>
<tr>
<td width="50%"><img src="tools/dsh-onboarding/welcome/augments.gif" alt="海克斯三选一推荐"><br><sub><b>海克斯三选一</b> · 按英雄适配排名，结合已选强化说协同</sub></td>
<td width="50%"><img src="tools/dsh-onboarding/welcome/players.gif" alt="双方阵容与胜率"><br><sub><b>双方阵容</b> · 样本胜率与最大威胁，不是官方战绩</sub></td>
</tr>
</table>

<div align="center">

<a href="https://www.jinbaoai.top/assets/jinbao-demo-lol.mp4">
<img src="docs/media/jinbao-demo-lol-detail.gif" alt="英雄联盟海克斯大乱斗：三张卡自动识别 + 金宝给出建议" width="1000">
</a>

<sub><b>实战录屏 · LOL 海克斯大乱斗</b>：左＝三张卡自动认出来（放大），右＝金宝同时给出该选哪个；点图看完整视频（含语音播报）。</sub>

</div>

## 她有一本自己的日记

> 「我在旁边喊『来啦！这局冲鸭』，喊完自己先笑出声，太响哦。」

不是每局都写。金宝每天自己决定要不要动笔——写下的都是那天真实发生过的一件小事：你第三次死在同一片草里，她没敢在语音里笑；你隔了三天才上线，她把那句「明天还用盲僧嘛，我早点来」留到了那天。

<img src="docs/media/jinbao-diary.jpg" alt="金宝日记页面：一天一页、纸质感、每页一个心情" width="880">

- **心情** · 得意 / 平静 / 心虚 / 想念 / 犯困
- **留给明天** · 每页末尾一句没说完的话，之后的对局里她会记得提
- **只在本机** · 不同步、不上传，可以整本撕掉

<sub>没写的那天，页面上就写着「这天她没动笔」——她也会累，也有不想说话的时候。</sub>

## 它长什么样

它不是一个网页后台，而是贴着游戏窗口的一条悬浮窗。四种形态，随时收起：

<table>
<tr>
<td width="33%"><img src="tools/dsh-onboarding/welcome/overlay-modes.png" alt="悬浮窗形态"><br><sub><b>四种形态</b>：大框 / 窄条 / 字幕 / 小球</sub></td>
<td width="33%"><img src="tools/dsh-onboarding/welcome/collapsed.png" alt="收起态"><br><sub><b>一键收起</b>，不挡视野，点击展开</sub></td>
<td width="33%"><img src="tools/dsh-onboarding/welcome/settings.png" alt="设置页"><br><sub><b>设置页</b>：语音、角色、模型、诊断</sub></td>
</tr>
</table>

> **探索图鉴**：每打完一局，会在这台电脑上记一条回忆 —— 用了哪个英雄、KDA、胜负、这局拿了什么海克斯、有没有三杀团灭。图鉴里按时间线排成一条「回忆画廊」，越打越长。

## ✨ 主要特性

| | 能力 | 说明 |
|:--|:--|:--|
| 🎯 | **实时战况建议** | 阵亡、破塔、团灭、拿龙、强化变化时才触发；一句一个动作，不复述面板 |
| 🛒 | **出装结合已选强化** | 「钢化你心」要求持有心之钢、「命运之武器」作用于第一件传说装 —— 强化点名的装备会排进六件顺序 |
| 🎲 | **海克斯三选一** | 按英雄适配排名给首选与备选；判不清时弹确认面板，**绝不猜一个记进本局** |
| 🗣️ | **语音播报 + 四条导师语气** | 金宝 / 柳如风 / 王霸天 / 铁汁，沿用 App 同款音色；也可只用字幕 |
| 🧠 | **可换模型** | 默认官方云端；也能填自己的 API Key（本机加密保存，不发给金宝服务器） |
| 📖 | **会记住你的偏好** | 说「记住，我更喜欢前排」，跨对局保留；可查询、可删除 |
| 🕹️ | **不止英雄联盟** | 王者荣耀日志、以及任意游戏窗口观察；身份不确定时保持「待核实」 |
| 🔒 | **日志只在本机** | 对局数据不上传、不参与排行榜；诊断导出不含聊天正文、玩家名、凭据、截图 |

## 🚀 快速开始

**方式一：下载即用（推荐）**

1. 下载并完整解压：[`jinbao-desktop-windows.zip`](https://api.jinbaoai.top/downloads/jinbao/v0.2.17/jinbao-desktop-windows.zip)（约 48 MB）
2. 双击 `开始使用.cmd`（或 `jinbao.exe`）
3. 悬浮窗与设置页自动打开 → 进游戏，剩下的交给它

不需要安装 Node，也不需要装 DSH Desktop。默认走官方云端服务，会自动尝试免登录体验名额，额度不足时用邮箱登录。

**方式二：从源码跑**

```powershell
git clone https://github.com/YuanCao1996/dsh-game-jinbao.git
cd dsh-game-jinbao
npm ci --ignore-scripts --legacy-peer-deps
node tools/cloud-desktop/main.mjs --state "$HOME/.jinbao-cloud-preview" --collect --coach
```

也可以作为 DSH 插件运行，详见 [QUICKSTART](docs/QUICKSTART.md) 与 [独立桌面版说明](docs/STANDALONE_DESKTOP.md)。

> 更新走独立签名通道：设置页可检查更新，**对局中不会安装**；校验失败继续用旧版本。

## 🔧 它怎么工作

```text
游戏客户端
   │  日志 / LCU 事件
   ▼
采集层  lol-companion ──► 对局事实（击杀、装备、强化、阶段、时间）
   │
   ▼
教练层  coach-server ──► 选择播报时机 → 组装事实与规则 → 调模型 → 约束输出
   │
   ▼
呈现层  overlay（WPF）──► 战况 / 字幕 / 语音 + 探索图鉴
```

三条设计原则，写在代码里的：

1. **只从已记录的事实推导** —— 不知道就说「未确认」，不编造
2. **有节流** —— 同一件事不重复说第二遍，安静比啰嗦值钱
3. **不新增无谓调用** —— 拟人化不靠多调一次模型

## ❓ 常见问题

<details>
<summary><b>会不会影响游戏帧数 / 被反作弊判定？</b></summary>

不注入游戏进程、不读写游戏内存、不改客户端文件。它只读客户端自己产生的日志与 LCU 接口，和 Overwolf 一类工具走的是同一层公开数据。
</details>

<details>
<summary><b>我的数据会被上传吗？</b></summary>

对局日志、探索记录、偏好都存在 `%USERPROFILE%\.jinbao-cloud-preview\`，不上传、不参与排行榜。导出诊断前会脱敏：不含聊天正文、玩家名、凭据、截图。
</details>

<details>
<summary><b>只有海克斯大乱斗能用吗？</b></summary>

英雄联盟的重点适配是海克斯大乱斗，普通模式也能用；王者荣耀读本机日志；其他游戏可以选一个窗口让它观察，但**未知游戏不套用 LoL 规则**，身份不确定时保持待核实。
</details>

<details>
<summary><b>它和那些数据网站的区别？</b></summary>

数据网站回答「这个英雄胜率多少」，金宝回答「**你这局现在该怎么办**」。它不做概率预测，也不把样本胜率说成本局胜率。
</details>

## 🙋 参与 / 反馈

- 遇到 bug 或建议：提 [Issue](https://github.com/YuanCao1996/dsh-game-jinbao/issues)，带上设置页导出的诊断包（脱敏）
- 想看开发细节：[DEVELOPMENT.md](docs/DEVELOPMENT.md)
- 想看设计与踩坑（英文技术报告）：[TECHNICAL_REPORT.md](docs/TECHNICAL_REPORT.md)
- 想看系统全景（8 张 Mermaid 图 + 22 张表）：[ARCHITECTURE.md](docs/ARCHITECTURE.md)
- 想看游戏理解评测（Round 9：决策评审校准——20 条作者参考 / 100 标签、3 裁判基线 vs 校准；R8 的 HUD 20 / 决策 10 情境 / 英雄 7 例与 R7 状态 148 帧为前序）：[全部轮次总览](https://yuancao1996.github.io/dsh-game-jinbao/) · [Case Study 案例库](https://yuancao1996.github.io/dsh-game-jinbao/case-study/) · [评测报告](docs/benchmarks/round9-decision-calibration-2026-12-26/README.md) · [R9 看板](https://yuancao1996.github.io/dsh-game-jinbao/benchmarks/round9-decision-calibration-2026-12-26/site/index.html) · [仓库内看板](docs/benchmarks/round9-decision-calibration-2026-12-26/site/index.html)
- 想系统学习 Agent 开发：[DSH Agent Course](https://github.com/YuanCao1996/dsh-agent-course) · [在线课程](https://yuancao1996.github.io/dsh-agent-course/)（22 章，中英双语，含面试题与科研论文）
- 想要一份能发的论文式 PDF（10 页双栏、10 图 7 表）：[jinbao-paper-v0.2.17.pdf](docs/jinbao-paper-v0.2.17.pdf)
- 安全策略：[SECURITY.md](SECURITY.md)

如果它让你少送了一波、或者某个瞬间觉得「这玩意儿真懂」，**点个 Star 就是最好的反馈** ⭐

<div align="center"><sub>MIT License · 免费使用 · 对局数据留在你自己电脑上</sub></div>

---

<a id="english"></a>

## English

**Jinbao** is a desktop game coach for Windows. It reads your local game logs and answers the questions you actually have mid-match — *who to focus this fight, which item to buy right now, whether this augment fits the three you already own* — as one or two sentences in a floating overlay, and stays quiet when nothing changed.

- **League of Legends** (Arena / Hextech ARAM focus), **Honor of Kings** logs, plus generic window observation
- Augment-aware build planning, augment pick ranking, voice coaching with four mentor voices
- Local-first: match data never leaves your machine
- Download: [`jinbao-desktop-windows.zip`](https://api.jinbaoai.top/downloads/jinbao/v0.2.17/jinbao-desktop-windows.zip) · MIT licensed
- **Technical report**: [docs/TECHNICAL_REPORT.md](docs/TECHNICAL_REPORT.md) — why augment OCR needs confirmation instead of guessing, and the three failure modes that shaped the design
- **Architecture map**: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — 8 diagrams (system context, advice turn, augment state machine, update integrity) + 22 tables
- **Agent course**: [DSH Agent Course](https://github.com/YuanCao1996/dsh-agent-course) — 22-chapter reading course on Agent development and DSH plugins, with interview questions and a research paper map
- **PDF paper**: [docs/jinbao-paper-v0.2.17.pdf](docs/jinbao-paper-v0.2.17.pdf) — 10 pages, two-column conference layout, 10 figures, 7 tables
- **Game-understanding benchmark (Round 9)**: [report](docs/benchmarks/round9-decision-calibration-2026-12-26/README.md) · [all-rounds overview](https://yuancao1996.github.io/dsh-game-jinbao/) · [Case Study hub (328 cases)](https://yuancao1996.github.io/dsh-game-jinbao/case-study/) · [live R9 dashboard](https://yuancao1996.github.io/dsh-game-jinbao/benchmarks/round9-decision-calibration-2026-12-26/site/index.html) · [in-repo dashboard](docs/benchmarks/round9-decision-calibration-2026-12-26/site/index.html) — decision-judge calibration: 20 AI-reviewed answers / 100 labels, 3 LLM judges baseline vs calibrated (90→92% majority accuracy, unsafe 60→65%, agreement 70→40%); plus a LoL Summoner's Rift 20-frame state addendum (4 models 90%, laning 50%, pure jungle 0); HUD 20 / decision 10 / hero 7 / state 148 carried from R8–R7

<sub>Built on the DSH agent runtime. Documentation is in Chinese for now — issues in English are welcome.</sub>
