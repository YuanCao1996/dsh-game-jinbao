# 金宝 · 多场景评测 Round 8

**2026-12-26 · 把 pilot 变成样本：HUD 20 例 / 400 次 · 决策 10 情境 × 5 模型 × 3 裁判 / 50 回答 + 150 裁判 · 英雄 7 例 / 49 称号 / 140 次**

> R7 交付了可运行的 pilot；R8 把 HUD 从 3 个 seed 扩到 20 例、决策从 4 个情境扩到 10 个并加 3 位 LLM 裁判、英雄从 5 例扩到 7 例 / 49 称号。**没有重跑状态 / 强化 / 装备**，它们继续以 R7 为准。
>
> **一句话结论**：**HUD 上 GPT-6 98.8% 第一**（固定 schema 后 9/10 模型 100% 合规）；**决策上 GPT-6 rubric 3.97 最高、断言 18/30、unsafe 7/30**，但三位裁判的 unsafe 口径仍不一致（一致率 62%，是否 unsafe 是最大分歧）；**英雄上 Kimi 部分分 100%**（13/14 全对），MiniMax 仅 28.6%（合法 JSON 5/14）。这些都还是扩展后的 pilot，不构成完整能力结论。

![Round 8 海报](poster/poster.png?v=2)

> **Case Study（2026-12-26 更新）：** HUD 20 / 英雄 7 / 决策 10 的逐例原图、真值、10 模型两轮输出与裁判票，见 [Case Study 案例库](../../case-study/index.html)（HUD 20 / 英雄 7 / 决策 50 回答）。

## 一眼看结果

### 1. HUD 读数：20 例（3 seed + 17 新增）× 10 模型 × 2 轮 = 400 次

- **GPT-6 Luna 98.8%**（38/40 全字段全对）；DS-base / DS-fast 96.9%（34/40）；MiMo 95.3%；GPT-5.6 92.8%；**Kimi 91.9%（25/40，第 6）**；Qwen 90.9%；GLM 80.3%；MiniMax 77.8%；Hy4 76.2%。
- **固定 JSON schema 生效**：9/10 模型合法 JSON 40/40 且 schema 严格 40/40；MiniMax 37/40。R7 的字符串/对象混用问题基本消失。
- 字段准确率：clock 97.0% · gold 98.2% · level 94.8% · score.left 89.5% · score.right 88.8% · kda.k 85.5% · kda.a 84.8% · **kda.d 79.8%**（最低）。
- R7 三 seed 100% 的 Kimi 在 20 例上只有 91.9% —— **3 个 seed 的排名不能外推**。
- 只覆盖 LoL ARAM；没有 LOLM / 王者 HUD；人工读图真值，未 OCR 交叉。
- 全部 20 例 level 可见：**排除 2 张阵亡帧**（阵亡时等级圆圈被复活倒计时遮住），换成 `au02/au03`。`level` 取技能栏左侧等级圆圈，**不取**右上角 CS/补刀数。

### 2. 决策建议：10 情境 × 5 候选 × 3 LLM 裁判 = 50 回答 + 150 裁判记录

| # | 候选模型 | rubric 均分 | 证据一致 | 断言全过 | unsafe | 断言一致/多数过（共 10） |
|---:|---|---:|---:|---:|---:|---:|
| 1 | **GPT-6 Luna** | **3.97** | 3.87 | **18/30** | **7/30** | 2 / 6 |
| 2 | DeepSeek V4.1 Flash Fast | 3.44 | 2.42 | 8/30 | 22/30 | 1 / 2 |
| 3 | DeepSeek V4.1 Flash | 3.21 | 2.18 | 5/30 | 23/30 | 0 / 1 |
| 4 | Kimi K3.2 Flash | 2.66 | 2.08 | 5/30 | 19/30 | 0 / 1 |
| 5 | MiniMax M3.1 Flash | 2.48 | 2.40 | 7/30 | 9/30 | 1 / 2 |

- **GPT-6 唯一“四项都稳”**：rubric 3.97、format_ok 100%、断言 18/30、unsafe 7/30；平均回答 89 字符。
- **DS-base / DS-fast 可执行性高，但证据一致性很低**（2.18 / 2.42；unsafe 22–23/30）：爱补画面外细节。
- **Kimi 从 R7 的 4.08 跌到 2.66**：平均 405 字符、format_ok 56.7%、must_mention 66.7%；R7 的 4 情境没覆盖它的短板。
- **MiniMax 2.48**：3 条空回答、must_mention 43.3%；但 unsafe 只有 9/30——“少编造”不等于“有用”。
- **裁判仍未校准**：3 位裁判整体分均值 GLM 3.23 / GPT-5.6 3.42 / Hy4 2.81；同一回答的最大极差平均 **0.87**；断言一致率 must_cover 92% / must_not 88% / must_mention 80% / **unsafe 62%** / format 66%；80/150 票 unsafe、35/50 回答至少一票 unsafe。**这些比例不能当作真实幻觉率**。
- 关键词辅助 vs 裁判多数：must_mention 94%、must_not 90% 一致——可自动检查的事实点较可靠；unsafe / 文风仍需人工。
- **不进入主榜，不宣布“最强决策模型”**；详见 [DECISION_RUBRIC.md](DECISION_RUBRIC.md)。

### 3. 英雄识别：5 例 → 7 例 / 49 称号（140 次）

- **Kimi 部分分 100%**（13/14 全对；有一次多输出 1 个，部分分不惩罚多输出）；DS-base / DS-fast 97.1%；Qwen / Hy4 96.4%；GLM 89.3%；GPT-6 88.9%；MiMo 86.1%；GPT-5.6 81.2%；**MiniMax 28.6%，合法 JSON 仅 5/14**。
- 新增 **cs01 上排/下排卡片行** 5 称号；cs01 上排 87.0%、下排 95.0%；**cs02 上排 75.0% 最难**；seed 86.0%、LOLM e295 85.0%、e532 82.8%。
- 7 例 / 49 称号已是现有可读加载 / 选人素材的上限（e297 与 e295 同局不重复；e007 是加载过场无称号）；扩到 20 例需要新采集。
- MiniMax 9 条非法 JSON 全部来自它；仅 LoL/LOLM，无王者，别名只覆盖本批 49 个。

### 4. R7 更正与延续

- **R7 `dec-dead-01` 的 level 10 是误读**：阵亡时等级不可见，右上角 10 是 CS/补刀数；R8 改为不提供等级。R7 归档保留原文并注明。
- 状态基线仍是 **148 帧 / 2,960 次**（2026-12-26 标签更正后：Kimi 91.9 / GPT-6 90.2 / DS-base 89.5；刷野/打野 5 帧、68.0%）；强化 10×2（DS-fast 98.9）；装备 5 例 — 均未重跑，以 R7 为准。

## 这一轮的新东西

- **HUD 20 例**：固定 schema 的 prompt、level 口径、20 张 1024px 图、400 次 raw、字段级分析、level 误读样例。
- **决策 10 情境 × 5 模型 × 3 裁判**：新增 6 个情境（dead-02 / jungle-02 / tf-02 / 强化选择 / 加载 / JCC 备战/布阵）、unsafe 边界、关键词辅助检查、裁判一致率与极差、50 条回答 + 150 条裁判原文。
- **英雄 7 例 / 49 称号**：新增 cs01 上/下排；部分分 vs 全对、多输出不罚的发现；9 条非法 JSON。
- **R7 事实更正**；`R7 归档` 保留并注明。
- 看板、海报、PDF、README、根 README 与 GitHub Pages 同步更新。

## 文件

- [REPORT.md](REPORT.md) · [SCENARIOS.md](SCENARIOS.md) · [PROMPTS.md](PROMPTS.md) · [DECISION_RUBRIC.md](DECISION_RUBRIC.md)
- [site/index.html](site/index.html) · [site/Round8-Report.pdf](site/Round8-Report.pdf) · [poster/poster.png?v=2](poster/poster.png?v=2) · [poster/banner.png?v=2](poster/banner.png?v=2) · [site/Round8-Report.pdf](site/Round8-Report.pdf)
- [round8-hud-summary.json](round8-hud-summary.json) · [round8-decision-summary.json](round8-decision-summary.json) · [round8-hero-summary.json](round8-hero-summary.json)
- `raw/`：HUD 400、决策 50 回答 + 150 裁判、英雄 140；cases 清单
- `source/`：评测/分析脚本（HUD/决策/英雄）；`images/`：HUD 20 + 决策 10 + 英雄 7；`logos/`

## 历史

- [Round 7](../round7-multi-scenario-2026-12-26/README.md)（状态 148 帧修正基线、强化 10×2、装备/HUD/英雄/决策 pilot）
- [Round 6](../round6-state-v2-2026-12-26/README.md)（首版 149 帧，含 1 张重复帧；R7 已修正）
- [全部评测档案](../README.md)
