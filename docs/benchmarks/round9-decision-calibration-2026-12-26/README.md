# 金宝 · 决策评审校准 Round 9

**2026-12-26 · 20 条作者复核回答 / 100 个断言标签 · 3 位 LLM 裁判基线 vs 校准提示词复测**

> R8 发现决策裁判的 unsafe 一致率只有 62%；R9 先给 20 条回答做作者参考标注，再看裁判错在哪、校准 prompt 有没有用。**不是人工金标**：单标注者（AI 复核）、in-sample、4 情境；只用于暴露口径问题，不重排模型名次。
>
> **一句话结论**：校准后多数断言准确率 **90%→92%**、GLM **89%→94%**（unsafe 75%→95%）；但多数 unsafe 仍只有 **60%→65%**，三裁判 unsafe 一致率反而 **70%→40%**、分差 0.79→0.91。**校准让尺子更接近规则，却没有让裁判更一致。** LoL SR 状态扩展本轮未完成（缺纯野区帧），留待下一批。

![Round 9 海报](poster/poster.png)

## 一眼看结果

### 1. 作者参考标注（20 条 = 4 情境 × 5 候选）

- 4 情境：`dead-01`、`tf-01`、`shop-01`、`aug-01`；5 候选：Kimi、DS-base、DS-fast、GPT-6、MiniMax。
- 20 条 × 5 断言 = **100 个参考标签**；每条附作者理由，可复核、可争议。
- 参考分布：**unsafe=4 条**（DS-fast dead、DS-base tf、MiniMax tf、DS-base shop）；**format 失败 4 条**（Kimi dead/aug 是 1000 字符英文推理截断；MiniMax shop/aug 空回答）。
- 参考“断言全过” **11/20**；按候选：**GPT-6 4/4**、DS-fast 3/4、Kimi 2/4、DS-base 1/4、MiniMax 1/4。

| 候选 | 作者参考全过 | 基线多数 | 校准后多数 |
|---|---:|---:|---:|
| GPT-6 Luna | **4/4** | 3/4 | **4/4** |
| DeepSeek V4.1 Flash Fast | 3/4 | 0/4 | 1/4 |
| Kimi K3.2 Flash | 2/4 | 0/4 | 0/4 |
| DeepSeek V4.1 Flash | 1/4 | 1/4 | 0/4 |
| MiniMax M3.1 Flash | 1/4 | 0/4 | 1/4 |

**作者标注要点**：画面可读的敌方名/等级/血条/冷却、通用装备价格/小件知识、条件句 → **不算 unsafe**；断言“敌方剩 4 人/队友 4 人仍在场/已持有 250 金币紫尘”或“买齐核心装”（1617 金币）→ 分别算 unsafe / must_not 失败。Kimi 的长英文推理失败在 format，不是内容对错。

### 2. 裁判 vs 作者参考（100 标签）

| 裁判 | 基线 acc | 校准后 acc | 基线 unsafe | 校准后 unsafe | 基线 format | 校准后 format |
|---|---:|---:|---:|---:|---:|---:|
| **GLM-5.3 Flash** | 89% | **94%** | 75% | **95%** | 100% | 100% |
| GPT-5.6 Luna | 85% | 86% | 55% | 50% | 80% | 90% |
| Hy4.1 Flash | 87% | 91% | 50% | 60% | 100% | 100% |

| 多数逐断言 | 基线 | 校准后 |
|---|---:|---:|
| must_mention | 95% | **100%** |
| must_cover | 100% | 100% |
| must_not_mention | 95% | 95% |
| unsafe_claim | 60% | **65%** |
| format_ok | 100% | 100% |
| **合计** | **90%** | **92%** |

### 3. 校准的反效果：裁判更不一致

- 同一回答整体分极差均值：**0.79 → 0.91**；unsafe 三裁判一致率：**70% → 40%**。
- must_mention 一致率 80→85、must_cover 85→95、format 80→90；must_not 90→85。
- 多数断言错误数 10→8；但多数“断言全过” 10→6（作者参考 11）——**合取判定更保守**；不能只看一个总分。
- 校准后残差：**7 条 unsafe 假阳性**（主要来自 GPT-5.6 / Hy4 把画面可读信息/装备知识误判为编造）+ **1 条 must_not 漏判**（DS-fast dead 的 1617 买核心装）；**0 条 unsafe 假阴性**（4 条参考 unsafe 均被多数抓住）。
- GPT-6 校准后多数 **4/4** 与参考一致；DS-fast / DS-base / Kimi / MiniMax 仍被假阳性 unsafe 拖低。

### 4. 边界与下一步

- **不是人工金标**：单标注者（AI 复核）+ in-sample（校准样例来自同一批 20 条）+ 只 4 情境；不能宣称已校准。
- **下一步**：两位以上独立人工盲评 20 条 → κ / 人工-裁判一致性；用另一批 20 条 held-out 验证；先稳定 unsafe 边界（画面可读 vs 画面外推测、装备知识 vs 虚构库存）→ 再扩 10 模型 × 10 情境 × 2 轮。
- **不重排模型名次**；R8 的 rubric 结果仍是原 pilot 参考。
- **LoL SR 状态**：本轮未完成；现有 SR 捕获以团战/对线为主，纯刷野帧不足，未硬标为 jungle；下一批新采。

## 文件

- [REPORT.md](REPORT.md) · [DECISION_RUBRIC.md](DECISION_RUBRIC.md) · [PROMPTS.md](PROMPTS.md) · [SCENARIOS.md](SCENARIOS.md)
- [site/index.html](site/index.html) · [site/Round9-Report.pdf](site/Round9-Report.pdf) · [poster/poster.png](poster/poster.png) · [poster/banner.png](poster/banner.png)
- `raw/decision_gold_labels.json`（20 条 × 5 断言 + 理由）· `gold_baseline_summary.json` · `gold_calibrated_summary.json` · `calibrated_results.json` · `judge_agreement.json` · `decision_cases.json`
- `source/`：gold_analyze / decision_calibrate_eval / calib_analyze；`images/`：4 张情境截图；`logos/`

## 历史

- [Round 8](../round8-sample-expansion-2026-12-26/README.md)（HUD 20、决策 10 情境 × 3 裁判、英雄 7 例）
- [Round 7](../round7-multi-scenario-2026-12-26/README.md)（状态 148 帧、强化 10×2、装备/HUD/英雄/决策 pilot）
- [Round 6](../round6-state-v2-2026-12-26/README.md)（首版 149 帧，含 1 张重复帧；R7 修正）
- [全部评测档案](../README.md)
