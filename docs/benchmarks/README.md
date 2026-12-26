# 金宝 · 评测报告

金宝对「游戏理解」的可复现评测档案。所有评测都公开数据集、标签、prompt、原始输出与脚本；结论只适用于对应版本与数据集，不把“画面状态理解”冒充成完整的策略建议能力。

> 🌐 **全部轮次总览（R6→R9）**：<https://yuancao1996.github.io/dsh-game-jinbao/> · 🧩 **Case Study 案例库（328 个逐例）**：<https://yuancao1996.github.io/dsh-game-jinbao/case-study/> · **最新 Round 9 看板**：<https://yuancao1996.github.io/dsh-game-jinbao/benchmarks/round9-decision-calibration-2026-12-26/site/index.html>  
> 根域名现在是总览入口；R6–R9 每轮看板保留独立 URL，下面表格的“在线看板”均为各轮直达链接，不再指向根域名。

| 轮次 | 日期 | 主题 | 模型 | 入口 |
|---|---|---|---|---|
| **Round 9** | 2026-12-26 | **决策评审校准：20 条作者参考 / 100 标签；3 裁判基线 vs 校准（多数 90→92%，unsafe 60→65%，一致率 70→40%）；附 LoL SR 20 帧状态补充（4 模型 90%，对线/发育 50%，纯刷野 0）；非人工金标** | 3 个 LLM 裁判 + 8 Flash/GPT-Luna 前序 | [报告](round9-decision-calibration-2026-12-26/README.md) · [完整 REPORT](round9-decision-calibration-2026-12-26/REPORT.md) · [在线看板](https://yuancao1996.github.io/dsh-game-jinbao/benchmarks/round9-decision-calibration-2026-12-26/site/index.html) · [海报](round9-decision-calibration-2026-12-26/poster/poster.png?v=2) · [边界](round9-decision-calibration-2026-12-26/DECISION_RUBRIC.md) · [提示词](round9-decision-calibration-2026-12-26/PROMPTS.md) · [场景矩阵](round9-decision-calibration-2026-12-26/SCENARIOS.md) |
| **Round 8** | 2026-12-26 | **样本扩展：HUD 3→20 例（固定 schema）+ 决策 4→10 情境（3 LLM 裁判）+ 英雄 5→7 例；状态/强化/装备沿用 R7** | 8 个 Flash + GPT-6 / GPT-5.6 Luna（10 个） | [报告](round8-sample-expansion-2026-12-26/README.md) · [完整 REPORT](round8-sample-expansion-2026-12-26/REPORT.md) · [在线看板](https://yuancao1996.github.io/dsh-game-jinbao/benchmarks/round8-sample-expansion-2026-12-26/site/index.html) · [海报](round8-sample-expansion-2026-12-26/poster/poster.png?v=2) · [提示词](round8-sample-expansion-2026-12-26/PROMPTS.md) · [场景矩阵](round8-sample-expansion-2026-12-26/SCENARIOS.md) · [决策 rubric + 校准](round8-sample-expansion-2026-12-26/DECISION_RUBRIC.md) |
| **Round 7** | 2026-12-26 | **多场景扩展：强化符文 10 模型 × 2 轮 + 装备/HUD/英雄 pilot + 决策 4 情境 pilot；修正状态基线为 148 帧** | 8 个 Flash + GPT-6 / GPT-5.6 Luna（10 个） | [报告](round7-multi-scenario-2026-12-26/README.md) · [完整 REPORT](round7-multi-scenario-2026-12-26/REPORT.md) · [在线看板](https://yuancao1996.github.io/dsh-game-jinbao/benchmarks/round7-multi-scenario-2026-12-26/site/index.html) · [海报](round7-multi-scenario-2026-12-26/poster/poster.png?v=2) · [提示词](round7-multi-scenario-2026-12-26/PROMPTS.md) · [场景矩阵](round7-multi-scenario-2026-12-26/SCENARIOS.md) · [决策 rubric + pilot](round7-multi-scenario-2026-12-26/DECISION_RUBRIC.md) |
| Round 6（首版） | 2026-12-26 | 状态理解 v2（首版 149 帧含 1 张重复帧；R7 已修正为 148 帧；2026-12-26 2 帧复活出门标签更正后重算） | 8 个 Flash + GPT-6 / GPT-5.6 Luna（10 个） | [报告](round6-state-v2-2026-12-26/README.md) · [完整 REPORT](round6-state-v2-2026-12-26/REPORT.md) · [在线看板](https://yuancao1996.github.io/dsh-game-jinbao/benchmarks/round6-state-v2-2026-12-26/site/index.html) · [海报](round6-state-v2-2026-12-26/poster/poster.png?v=2) · [提示词](round6-state-v2-2026-12-26/PROMPTS.md) · [场景矩阵](round6-state-v2-2026-12-26/SCENARIOS.md) |
| Round 5 | 2026-12-25 | 补充实验：Prompt checklist × ROI 裁剪 A/B | Kimi / Qwen3.8 / GLM-5.3 / MiMo / GPT-6 Luna（5 个） | [报告](round5-roi-prompt-2026-12-25/README.md) · [完整 REPORT](round5-roi-prompt-2026-12-25/REPORT.md) · [ROI 裁剪图](round5-roi-prompt-2026-12-25/sheet_roi.jpg) |
| Round 4 | 2026-12-25 | 游戏理解能力（画面状态理解）· Flash + GPT-Luna | 8 个 Flash + GPT-6 / GPT-5.6 Luna（10 个） | [报告](round4-flash-luna-2026-12-25/README.md) · [完整 REPORT](round4-flash-luna-2026-12-25/REPORT.md) · [海报](round4-flash-luna-2026-12-25/poster/poster.png?v=2) |
| Round 3 | 2026-12-20 | 四游戏五端细粒度状态识别（147 帧，含金铲铲 App） | qwen3.7 / qwen3.8 / DS-base / DS-fast / Gemini decision | 上一轮内部报告；R3 摘要见 [Round 4 的 raw/r3-reference-summary.json](round4-flash-luna-2026-12-25/raw/r3-reference-summary.json) |
| Round 2 | 2026-12-20 | 四游戏 31 帧隐私补丁复测 | 同上 | 历史内部报告 |
| Round 1 | 2026-12-19 | LoL 34 帧首轮 + 阵亡/加载提示词探针 | 同上 | 历史内部报告 |

## Round 9 一句话

**R8 裁判 unsafe 一致率 62% → R9 给 20 条回答做 100 个作者参考标签（AI 单标注、in-sample、4 情境；非独立人工金标），3 裁判基线 vs 校准：多数 acc 90→92%、GLM 89→94%、unsafe 60→65%；但三裁判 unsafe 一致率 70→40%、分差 0.79→0.91；7 条 unsafe 假阳性 + 1 must_not 漏判；0 假阴性。不重排模型名次；附 LoL SR 20 帧状态补充（纯刷野 0，不并入 R6 148 帧）。**

## Round 8 一句话（归档）

**HUD 3→20 例：GPT-6 98.8% 第一（固定 schema 后 9/10 模型 100% 合规）；Kimi 91.9%（R7 三 seed 100% 未复现）；kda.d 79.8% 最弱。决策 4→10 情境 / 5 候选 / 3 LLM 裁判：GPT-6 3.97、断言 18/30、unsafe 7/30；DS-base/DS-fast 证据一致 2.18/2.42、unsafe 22–23/30；unsafe 一致率仅 62%、分差 0.87 — 未人工校准、不进主榜。英雄 5→7 例 / 49 称号：Kimi 100%、MiniMax 28.6%（合法 5/14）。R7 dead-01 等级误读（top CS 10）已更正。**

## Round 7 一句话（归档）

**强化符文 10 模型 × 2 轮：DS-fast 98.9% / DS-base 98.5% / Qwen 96.8%；Kimi 90.0%（20/236 非法 JSON），MiniMax 63.7%。装备 5 例 pilot 4 模型 100%、hover 60/60；HUD 3 例 seed Kimi 100%；英雄 5 例 / 39 称号 Kimi 100%、MiniMax 33.0%；决策 4 情境 pilot：Kimi rubric 4.08 但断言 4/8、GPT-6 4.00 断言 7/8（2 个 LLM 裁判、未人工校准）。状态修正基线（2026-12-26 2 帧标签更正后）：Kimi 91.9% / GPT-6 90.2% / DS-base 89.5%（148 帧、2,960 次）；刷野/打野 5 帧、68.0%（小样本）。**

## Round 6 一句话（首版归档）

**首版 149 帧含 1 张重复选人帧（lol_cs05 = lol_cs02）；R7 已移除并重算为 148 帧 / 2,960 次，主口径见 Round 7。** 2026-12-26 21:35 再更正 2 帧标签：`lolm_e315`、`lolm_e434` 为复活出门，由 `jungle` 改回 `laning`（final jungle 5 帧、laning 15 帧）；R6 归档与 R7 均按更正后标签重算。R6 修正后：Kimi K3.2 Flash 91.3% 第一（宏平均 90.6%）；GPT-6 Luna 89.6% 与 DeepSeek V4.1 Flash 89.6% 并列第 2；GPT-5.6 Luna 84.2% 第 9。刷野/打野 5 帧 pooled 68.0%（Qwen 100% 最高；LOLM 蓝 buff e610 20/20）；视觉升级后共同 141 帧 9/10 模型提升、平均 +4.8pt；LoL PC 当前为 ARAM 样本，无经典野区。强化符文 118 例 × 5 模型 pilot：Qwen 96.6% 部分分最高；Kimi 8 例非法 JSON。

## Round 4 一句话（历史）

**Kimi K3.2 Flash 91.2% / 宏平均 90.3% 第一；Qwen3.8 与 MiMo 87.4%；GLM-5.3 86.4% 且 p50 868ms；GPT-6 Luna 84.0% 第 5，GPT-5.6 Luna 78.2% 第 9。阵亡最高 57.1%、共享选秀最高 75%，仍是全模型硬伤。**

## Round 5 一句话（历史）

**Prompt checklist 把 5 模型 pooled 从 87.3% 拉到 88.2%（+0.95pt）、阵亡 22.9%→31.4%（+8.6pt），GPT-6 Luna +3.4pt、Kimi +1.7pt；但结算 −4.5pt、成本 +30–35%。ROI 裁剪 v1 在 35 帧硬状态子集上反而 −3.7pt（仅 Kimi/GLM 受益），不能替换全图；下一步改“全图 + ROI inset”并补结算规则。**

## 复现原则

- 标签、prompt、图片、评分口径固定；原始结果可追溯到每张图 × 每个模型 × 每一轮。
- 公开指标：总准确率、五端宏平均、分端/分状态、p50/p90/p95、每千张成本、置信度/ECE、两轮一致性。
- 不隐藏小样本格（刷野/打野 5 帧、共享选秀 4 帧、阵亡 7 帧、商店 5 帧）；不把同批失败帧上的提示词探针当成泛化准确率。
- 图片为 1024px 轻量模糊脱敏版（R6）；R4/R5 归档保留历史 512px 版本；不含玩家昵称、聊天、账号。
- 多场景：R9 做决策评审校准（20 条 AI 参考 / 100 标签、3 裁判基线 vs 校准；非人工金标）并附 LoL SR 20 帧状态补充（对线/发育 50%，野区团战 62.5%，纯刷野 0）；R8 的 HUD 20、决策 10 情境、英雄 7 例与 R7 的状态 148 帧 / 强化 10×2 / 装备 5 例继续有效。完整矩阵见 [Round 9 场景矩阵](round9-decision-calibration-2026-12-26/SCENARIOS.md)，不把 pilot 当结论。
