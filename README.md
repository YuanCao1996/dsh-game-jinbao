<div align="center">

<img src="tools/dsh-onboarding/welcome/advice.gif" alt="金宝在英雄联盟对局中给出实时建议" width="720">

# 金宝 · 游戏教练

**坐在你旁边一起打的那位老玩家 —— 不是又一个数据面板。**

读取游戏日志，在桌面悬浮窗里说人话：这一波该打谁、这件装备为什么先出、刚才那波输在哪。

[![License](https://img.shields.io/badge/license-MIT-1f6feb?style=flat-square)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows-0078d4?style=flat-square)](#-快速开始)
[![Node](https://img.shields.io/badge/node-%E2%89%A522-339933?style=flat-square)](https://nodejs.org)
[![Release](https://img.shields.io/badge/release-v0.2.17-c9863f?style=flat-square)](https://api.jinbaoai.top/downloads/jinbao/v0.2.17/jinbao-desktop-windows.zip)
[![Stars](https://img.shields.io/github/stars/YuanCao1996/dsh-game-jinbao?style=flat-square&color=e3b341)](https://github.com/YuanCao1996/dsh-game-jinbao/stargazers)

[下载](#-快速开始) · [**评测报告**](#-游戏理解评测-round-7多场景扩展) · [**在线看板**](https://yuancao1996.github.io/dsh-game-jinbao/) · [它长什么样](#-它长什么样) · [怎么工作](#-它怎么工作) · [常见问题](#-常见问题)

<sub>中文 | <a href="#english">English</a></sub>

<a href="docs/benchmarks/round7-multi-scenario-2026-12-26/README.md">
<img src="docs/benchmarks/round7-multi-scenario-2026-12-26/poster/banner.png" alt="游戏理解评测 Round 7：多场景扩展——强化符文 10 模型 × 2 轮、装备与 HUD pilot、决策 rubric" width="100%">
</a>

</div>

---

## 🧪 游戏理解评测 · Round 7（多场景扩展）

<a href="docs/benchmarks/round7-multi-scenario-2026-12-26/README.md"><img src="docs/benchmarks/round7-multi-scenario-2026-12-26/poster/poster.png" width="330" align="right" alt="游戏理解评测 Round 7 海报"></a>

**状态识别之后，把“读画面”拆成可验证的多场景任务。** 本轮把 **强化符文识别** 从 5 模型 × 1 轮扩到 **10 模型 × 2 轮（2,360 次）**；新增 **装备识别 5 例**、**HUD 读数 3 例**、**英雄识别 5 例 / 39 称号** 三个 pilot；交付 **决策建议 4 维 rubric + 10 情境** 并先跑 **4 情境 pilot（未人工校准）**；同时修正 R6 首版发现的 1 张重复选人帧，状态基线收敛为 **148 帧 / 2,960 次**。

**强化符文 · 10 模型 × 2 轮（118 例）**

| # | 模型 | 部分分 | 3/3 全对 | 合法 JSON |
|---:|---|---:|---:|---:|
| 1 | <img src="docs/benchmarks/round7-multi-scenario-2026-12-26/logos/deepseek.svg" width="16"> **DeepSeek V4.1 Flash Fast** | **98.9%** | 230/236 | 235/236 |
| 2 | <img src="docs/benchmarks/round7-multi-scenario-2026-12-26/logos/deepseek.svg" width="16"> DeepSeek V4.1 Flash | 98.5% | 225/236 | 236/236 |
| 3 | <img src="docs/benchmarks/round7-multi-scenario-2026-12-26/logos/qwen.svg" width="16"> Qwen3.8 Flash | 96.8% | 215/236 | 236/236 |
| 4 | <img src="docs/benchmarks/round7-multi-scenario-2026-12-26/logos/xiaomi.svg" width="16"> MiMo V2.6 Flash | 92.8% | 193/236 | 236/236 |
| 5 | <img src="docs/benchmarks/round7-multi-scenario-2026-12-26/logos/kimi.svg" width="16"> Kimi K3.2 Flash | 90.0% | 205/236 | **216/236** |
| 6 | <img src="docs/benchmarks/round7-multi-scenario-2026-12-26/logos/openai.svg" width="16"> GPT-6 Luna | 84.6% | 156/236 | 232/236 |
| 7 | <img src="docs/benchmarks/round7-multi-scenario-2026-12-26/logos/openai.svg" width="16"> GPT-5.6 Luna | 80.7% | 126/236 | 236/236 |
| 8 | <img src="docs/benchmarks/round7-multi-scenario-2026-12-26/logos/hy4.svg" width="16"> Hy4.1 Flash | 79.5% | 148/236 | 236/236 |
| 9 | <img src="docs/benchmarks/round7-multi-scenario-2026-12-26/logos/glm.svg" width="16"> GLM-5.3 Flash | 79.1% | 130/236 | 232/236 |
| 10 | <img src="docs/benchmarks/round7-multi-scenario-2026-12-26/logos/minimax.svg" width="16"> MiniMax M3.1 Flash | 63.7% | 77/236 | 230/236 |

**一句话结论**：强化符文上 **DS-fast 98.9% / DS-base 98.5% 断层领先**，状态榜第一的 Kimi 只排第 5，且有 **20/236 非法 JSON**（全轮 35/2,360）；装备 pilot **4 个模型 100%**、hover 60/60；HUD seed **Kimi 100%**；英雄 pilot **Kimi 100%**（MiniMax 33.0%）；决策 pilot **Kimi rubric 4.08 最高、但断言仅 4/8；GPT-6 4.00、断言 7/8**（2 个 LLM 裁判、未人工校准）。状态修正基线：**Kimi 90.5% → GPT-6 88.8% → DS-base 88.2%**。

**新场景 pilot（都是小样本，不能外推）**

| 场景 | 样本 / 调用 | 第一名 | 关键发现 |
|---|---:|---|---|
| 装备识别 | 5 例 × 10 × 2 = 100 | DS-fast / Kimi / MiMo / Qwen 100% | hover 60/60；rec3 才区分 |
| HUD 读数 | 3 例 × 10 × 2 = 60 | Kimi 100% | clock 100%；prompt 未固定 schema |
| 英雄识别 | 5 例 / 39 称号 × 10 × 2 = 100 | **Kimi 100%** | MiniMax 33.0%（合法 JSON 5/10）；cs02 上排 78% 最难 |
| 决策建议 | 4 情境 × 4 模型 × 2 LLM 裁判 | Kimi rubric 4.08 / GPT-6 断言 7/8 | Kimi 断言 4/8；DS-base 证据 2.81；裁判断言口径差异大；未人工校准 |

**更正**：R6 首版 149 帧含 1 张重复选人帧（`lol_cs05` = `lol_cs02`）；R7 已移除并重算为 **148 帧 / 2,960 次**。R6 首版图表保留为历史归档（[R6 归档](docs/benchmarks/round6-state-v2-2026-12-26/README.md)）；主口径以 Round 7 为准。

[🌐 在线交互看板（多场景 · 模型 Logo · 提示词 · rubric）](https://yuancao1996.github.io/dsh-game-jinbao/) · [📄 完整报告](docs/benchmarks/round7-multi-scenario-2026-12-26/REPORT.md) · [🧭 场景矩阵](docs/benchmarks/round7-multi-scenario-2026-12-26/SCENARIOS.md) · [💬 提示词](docs/benchmarks/round7-multi-scenario-2026-12-26/PROMPTS.md) · [🧪 决策 rubric + pilot](docs/benchmarks/round7-multi-scenario-2026-12-26/DECISION_RUBRIC.md) · [🖼 海报](docs/benchmarks/round7-multi-scenario-2026-12-26/poster/poster.png) · [📕 PDF](docs/benchmarks/round7-multi-scenario-2026-12-26/site/Round7-Report.pdf) · [全部评测档案](docs/benchmarks/README.md) · [仓库内看板](docs/benchmarks/round7-multi-scenario-2026-12-26/site/index.html)

**前序**：Round 6（状态理解 v2，首版 149 帧；已由 R7 修正）→ [归档](docs/benchmarks/round6-state-v2-2026-12-26/README.md) · Round 5（Prompt checklist × ROI）→ [报告](docs/benchmarks/round5-roi-prompt-2026-12-25/README.md) · Round 4（147 帧 / 13 状态）→ [归档](docs/benchmarks/round4-flash-luna-2026-12-25/README.md)。

<sub>范围：状态识别（148 帧修正基线）+ 强化符文全量 + 装备/HUD/英雄 pilot + 决策 4 情境 pilot；模式/赛季/多帧仍待补样。装备 5 例、HUD 3 例、英雄 5 例均为小样本 pilot；决策仅 4/10 情境、2 个 LLM 裁判、未人工校准；均不构成完整能力结论。</sub>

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
- 想看游戏理解评测（Round 7：强化符文 10×2、装备/HUD pilot、决策 rubric；状态 148 帧修正基线）：[评测报告](docs/benchmarks/round7-multi-scenario-2026-12-26/README.md) · [在线看板](https://yuancao1996.github.io/dsh-game-jinbao/) · [仓库内看板](docs/benchmarks/round7-multi-scenario-2026-12-26/site/index.html)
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
- **Game-understanding benchmark (Round 7)**: [report](docs/benchmarks/round7-multi-scenario-2026-12-26/README.md) · [live dashboard](https://yuancao1996.github.io/dsh-game-jinbao/) · [in-repo dashboard](docs/benchmarks/round7-multi-scenario-2026-12-26/site/index.html) — augment 10 models × 2 rounds, equipment/HUD pilots, decision rubric; state baseline corrected to 148 frames / 2,960 calls

<sub>Built on the DSH agent runtime. Documentation is in Chinese for now — issues in English are welcome.</sub>
