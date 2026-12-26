# 游戏理解能力评测 · Round 4（2026-12-25）

> **全部案例入口（2026-12-26）：** R4 的 147 张逐图 Case Study 仍保留在本页看板；所有轮次逐例见 [Case Study 案例库](../case-study/index.html)（R6 149 首版归档 + R7 148 修正版 + R8/R9）。

**模型网关 全部 8 个 Flash 模型 + GPT-Luna 两档**，沿用 Round 3 的四游戏五端细粒度画面状态理解评测：**147 帧、5 端、13 状态、2 轮、每模型 294 次、共 2,940 次计分调用**。0 无效 JSON、0 HTTP 错误。

> 🌐 **R4 在线交互看板（直达）**：<https://yuancao1996.github.io/dsh-game-jinbao/benchmarks/round4-flash-luna-2026-12-25/site/index.html> · **全部轮次总览**：<https://yuancao1996.github.io/dsh-game-jinbao/> · **GitHub**：<https://github.com/YuanCao1996/dsh-game-jinbao>

> **继续推进 · Round 5**：提示词清单 +0.95pt / dead +8.6pt，但 ended −4.5pt、成本 +30–35%；ROI 裁剪 v1 −3.7pt 不成立 → [Round 5 报告](../round5-roi-prompt-2026-12-25/README.md)

## 先看结论

| # | 模型 | 类型 | 总准确率 | 五端宏平均 | LoL | LOLM | 王者 | JCC PC | JCC App | p50 / p90 / p95 | 每千张 |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|
| 1 | **Kimi K3.2 Flash** | Flash | **91.2%** | **90.3%** | 79.4% | **100.0%** | **96.7%** | 88.1% | **87.5%** | 1859 / 2674 / 2864ms | $0.3449 |
| 2 | Qwen3.8 Flash | Flash | 87.4% | 88.1% | 83.8% | 83.3% | 93.3% | **95.2%** | 85.0% | 2273 / 3017 / 3497ms | $0.1723 |
| 3 | MiMo V2.6 Flash | Flash | 87.4% | 86.8% | 77.9% | 97.6% | 83.3% | **95.2%** | 80.0% | 2300 / 3199 / 3709ms | $0.1600 |
| 4 | GLM-5.3 Flash | Flash | 86.4% | 86.1% | 79.4% | 90.5% | 90.0% | 85.7% | 85.0% | **868 / 1446 / 1616ms** | $0.1914 |
| 5 | GPT-6 Luna | GPT-Luna | 84.0% | 83.0% | 76.5% | 90.5% | 90.0% | 85.7% | 72.5% | 1121 / 1464 / 1672ms | $0.1374 |
| 6 | DeepSeek V4.1 Flash Fast | Flash | 83.7% | 83.3% | 75.0% | 86.9% | 93.3% | 78.6% | 82.5% | 735 / 936 / 1062ms | $0.3859 |
| 7 | DeepSeek V4.1 Flash | Flash | 83.3% | 83.1% | 77.9% | 83.3% | 93.3% | 78.6% | 82.5% | 1309 / 1554 / 1678ms | $0.1930 |
| 8 | MiniMax M3.1 Flash | Flash | 79.6% | 79.0% | 73.5% | 86.9% | 76.7% | 88.1% | 70.0% | 2571 / 4376 / 5706ms | $0.3350 |
| 9 | GPT-5.6 Luna | GPT-Luna | 78.2% | 77.5% | 79.4% | 78.6% | 83.3% | 76.2% | 70.0% | 1163 / 1442 / 1623ms | $0.2808 |
| 10 | Hy4.1 Flash | Flash | 73.1% | 73.7% | **85.3%** | 66.7% | 63.3% | 83.3% | 70.0% | 2450 / 3531 / 3982ms | $0.0849 |

**要点**

- **Kimi K3.2 Flash 第一**：91.2% / 宏平均 90.3%，比 Qwen3.8 高 3.8pt；LOLM 84/84 全对、王者 96.7%、JCCA 87.5%；但 LoL 79.4%，不是每个端都第一。
- **GPT-Luna 没有成为答案**：GPT-6 Luna 84.0%（第 5、宏平均第 7），GPT-5.6 Luna 78.2%（第 9）；两个 Luna 平均 81.1%，低于 8 个 Flash 平均 84.0%。GPT-6 强在 loading/teamfight/dead，弱在 laning 67.7%、preparation 55.6%、carousel 0%。
- **GLM-5.3 Flash 是速度/成本最均衡**：86.4%、p50 868ms / p95 1616ms（准确率 ≥86% 的第一梯队里最快）、$0.1914/千张；但 dead 0%、carousel 25%、combat 75%。
- **Qwen3.8 Flash 质量没掉**：87.4% / 88.1%，与 R3 DashScope 基本一致；但切到 模型网关 后 p50 从 778ms 变为 2273ms，$0.1308→$0.1723/千张。
- **dead / carousel 仍是全模型硬伤**：dead 最高 Kimi 57.1%（多数 0–50%）；carousel 最高 Kimi 75%，多数 0–37.5%；不能靠任何单模型裸判。
- **此前工作**：R1/R2 做过 dead/loading 提示词清单探针（R2 dead 6/20→17/20），R3 把优先级写进常规 prompt；生产端已有按需 ROI 裁剪（minimap/KDA/TFT/阵亡），但 **R1–R4 评测均为 512px 宽全图，未做裁剪对照**。详见报告 §6.1。

## 文件与入口

| 文件 | 说明 |
|---|---|
| [REPORT.md](REPORT.md) | 完整报告：总榜、状态矩阵、按端选型、GPT-Luna 专题、错因、置信度、成本、R3 对照、局限 |
| [🌐 R4 在线看板](https://yuancao1996.github.io/dsh-game-jinbao/benchmarks/round4-flash-luna-2026-12-25/site/index.html) / [site/index.html](site/index.html) | 对外发布版交互看板：总榜、热力、Pareto 效率图、GPT-Luna 专题、难样本、**147 张逐图 × 10 模型 Case Study**（筛选/搜索/聚焦模型/翻页/放大/分享链接）；自包含，克隆后也可直接打开 |
| [site/Round4-Report.pdf](site/Round4-Report.pdf) | 9 页打印版（自动导出；交互 Case Study 用 HTML 版） |
| [poster/poster.png](poster/poster.png) | 宣发海报（2400×3600；底部含仓库二维码与链接） |
| [poster/banner.png](poster/banner.png) | README 顶部横幅 |
| [round4-summary.json](round4-summary.json) | 全部汇总指标（已含 p90） |
| [round4-dataset-manifest.json](round4-dataset-manifest.json) | 147 帧标签（沿用 R3 2026-12-21 复核版） |
| [raw/round4_results.json](raw/round4_results.json) | 2,950 条原始记录（含 10 次 warmup、请求配置、tokens、耗时、原始 content） |
| [raw/availability-probe.json](raw/availability-probe.json) / [raw/model-catalog.json](raw/model-catalog.json) | 模型可用性探测与 2026-12-25 目录 |
| [source/](source/) | 评测、分析、看板、海报生成脚本 |

## 评测范围与口径

- **“游戏理解”= 单帧画面状态理解**：仅凭一张 512px 宽脱敏截图判断当前主要状态（13 种）；不含策略建议、主观 rubric、英雄/强化识别、HUD 数值、长对话。
- **模型**：模型网关 当前 8 个 Flash（deepseek-v4.1-flash / deepseek-v4.1-flash-fast / glm-5.3-flash / hy4-flash / kimi-k3.2-flash / mimo-v2.6-flash / minimax-m3.1-flash / qwen3.8-flash）+ GPT-Luna 两档（gpt-6-luna / gpt-5.6-luna）。`gpt-6-luna-decision` 403 RegionError；`glm-5.3-fast` 纯文本；`kimi-k3.1-pro-fast` 非 flash；`qwen3.7-flash` 不在 Go 目录。
- **协议**：沿用 R3 prompt/标签/图片；`max_tokens=512`（R3=120）；Kimi 只能 `temperature=0.6`；推理开关按模型分别设置（见报告 §7.3）。R3 同模型差值仅参考，不能当作退化。
- **指标**：p50 中位数；p90 90% 调用快于它；p95 95% 调用快于它。延迟为 10 模型并发、模型内串行负载下的墙钟值，不是单路基线。
- **图片**：147 张 512px 宽脱敏图（55 张 512×288、92 张 512×230）；不含玩家昵称/聊天/账号信息。

## 复现

```bash
python3 r4_eval.py --passes 2 --threads 10 --out results.json
python3 r4_analyze.py --results results.json --manifest manifest.json --r3 r3-reference-summary.json --out summary.json
python3 source/build_round4_site.py
```

生产机原始路径与命令见 [REPORT.md §9](REPORT.md#9-交付物与复现)。

## 许可

本仓库为 MIT；评测报告、图表与海报随仓库发布，欢迎引用与转载（请注明来源：金宝 JINBAO.AI / dsh-game-jinbao）。
