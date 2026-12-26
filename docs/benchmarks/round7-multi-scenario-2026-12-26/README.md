# 金宝 · 多场景评测 Round 7

**2026-12-26 · 状态基线 148 帧 / 2,960 次 · 强化符文 10×2 / 2,360 次 · 装备 5 例 · HUD 3 例 · 英雄 5 例 / 39 称号 · 决策 4 情境 pilot**

> 接续 R6 的下一步：**强化符文识别扩到 10 模型 × 2 轮**；新增 **装备识别**、**HUD 读数**、**英雄识别** 三个可客观判定的 pilot；交付 **决策建议 rubric + 4 情境 pilot**；并修正 R6 首版发现的 1 张重复帧（`lol_cs05` 与 `lol_cs02` 同源）。

![Round 7 海报](poster/poster.png?v=2)

> **R8 更正（2026-12-26）：** R7 决策 pilot 的 `dec-dead-01` 把顶部 CS 数字 10 误写成“等级 10”；阵亡时技能栏左侧等级圆圈被复活倒计时 12 占据，等级不可见。R8 已修正（阵亡情境不再提供等级）；R7 归档保留原文，主口径见 [Round 8 报告](../round8-sample-expansion-2026-12-26/REPORT.md)。其余 R7 结果不受影响。

> **Case Study 更新（2026-12-26 15:40）：** R7 的 **148 帧状态修正版逐图** 已重建，**强化 118 张原图** 已补入公开仓库；逐例看 [Case Study 案例库](../../case-study/index.html)（状态 148 / 强化 118 / 装备 5）。

## 一眼看结果

### 1. 强化符文识别（118 例 × 10 模型 × 2 轮 = 2,360 次）

| # | 模型 | 部分分 | 3/3 全对 | 合法 JSON | p50 |
|---:|---|---:|---:|---:|---:|
| 1 | **DeepSeek V4.1 Flash Fast** | **98.9%** | 230/236 (97.5%) | 235/236 | 1756ms |
| 2 | DeepSeek V4.1 Flash | 98.5% | 225/236 (95.3%) | 236/236 | 2498ms |
| 3 | Qwen3.8 Flash | 96.8% | 215/236 (91.1%) | 236/236 | 3356ms |
| 4 | MiMo V2.6 Flash | 92.8% | 193/236 (81.8%) | 236/236 | 3501ms |
| 5 | Kimi K3.2 Flash | 90.0% | 205/236 (86.9%) | **216/236** | 3414ms |
| 6 | GPT-6 Luna | 84.6% | 156/236 (66.1%) | 232/236 | 2274ms |
| 7 | GPT-5.6 Luna | 80.7% | 126/236 (53.4%) | 236/236 | 2210ms |
| 8 | Hy4.1 Flash | 79.5% | 148/236 (62.7%) | 236/236 | 3176ms |
| 9 | GLM-5.3 Flash | 79.1% | 130/236 (55.1%) | 232/236 | 1974ms |
| 10 | MiniMax M3.1 Flash | 63.7% | 77/236 (32.6%) | 230/236 | 3594ms |

**关键**：DS-fast / DS-base 在强化识别断层领先；状态榜第一的 Kimi 只排第 5，且有 **20/236 非法 JSON**（英文解释、截断、空字符串）。总共 35/2,360 条非法 JSON。Kimi exact 率 86.9% 高于 MiMo 81.8%，但部分分 90.0% 低于 MiMo 92.8% —— 全对率与部分分要同时看。

### 2. 装备识别 pilot（5 例 × 10 模型 × 2 轮 = 100 次）

- **4 个模型 100%**：DS-fast、Kimi、MiMo、Qwen（10/10 全对）；DS-base、GLM、GPT-6、GPT-5.6、Hy4 93.3%；MiniMax 90.0%。
- **hover 全部 60/60 正确**（读悬停提示的装备名 + 价格）；差异全在 rec3 三张装备卡：`sh01` 85%、`sh03` 93.3%。
- 只有 LoL 5 帧、2 种页面、人工读图真值 → **饱和且样本小**，不构成完整装备能力结论。

### 3. HUD / 场景读数 seed pilot（3 例 × 10 模型 × 2 轮 = 60 次）

- Kimi **100%**（6/6 全字段全对）；DS-base / DS-fast / GPT-5.6 95.8%（4/6）；Qwen / GPT-6 89.6%；GLM 83.3%；MiMo 79.2%；Hy4 77.1%；MiniMax 72.9%。
- 字段准确率：clock 100%、kda.k 93.3%、score.left / kda.a 88.3%、gold 86.7%、kda.d 85%、level 81.7%、score.right 80%。
- **暴露 prompt 缺陷**：原 prompt 只给字段名、没规定嵌套结构，模型输出 `"44 vs 43"` / `"0/6/22"` 与对象混用。R7 采用语义宽容解析并记录；下一轮必须固定 JSON schema。

### 4. 英雄识别 pilot（5 例 / 39 称号 × 10 模型 × 2 轮 = 100 次）

- **Kimi 100%**（10/10 全对）；DS-base / DS-fast / Hy4 / Qwen 96.0%（8/10）；GPT-6 93.6%；GLM 86.0%；MiMo 79.6%；GPT-5.6 77.4%；**MiniMax 33.0%，合法 JSON 仅 5/10**。
- 分例：cs02 上排 78.0%、下排 92.0%、seed 88.5%、LOLM e295 85.5%、e532 82.8%。
- LoL 选人全屏 1024px 字号过小，模型只能按立绘猜；改用 **卡片行裁切**（去掉玩家名）后称号可读。**5 例 pilot，不能外推完整英雄识别能力。**

### 5. 决策建议 pilot（4 情境 × 4 模型 × 2 LLM 裁判；未人工校准）

- **Kimi rubric 4.08 最高，但断言 4/8、unsafe 3/8；GPT-6 4.00，断言 7/8、0 unsafe；DS-base 3.80（证据 2.81、unsafe 5/8）；MiniMax 2.88。**
- 按情境：刷野/打野 4.11 > 团战 3.98 > 阵亡 3.62 > 商店 3.03。裁判整体分平均绝对差 0.41，但断言通过率 GLM 62.5% vs GPT-5.6 37.5%。
- **说得流畅 ≠ 证据可靠**；pilot 未人工校准、只 4/10 情境，不进入主榜。见 [DECISION_RUBRIC.md](DECISION_RUBRIC.md)。

### 6. 状态基线修正：148 帧 / 2,960 次

R6 首版含 1 张重复帧（`lol_cs05` = `lol_cs02`，同源同哈希）；R7 移除后重算。**2026-12-26 21:35 再更正 2 帧标签**：`lolm_e315`、`lolm_e434` 是复活出门，不是刷野，由 `jungle` 改回 `laning`（jungle 5 帧：王者 3、LOLM 2；laning 15 帧），预测未重跑、正确率与汇总重算。修正后：**Kimi 91.9%**（宏平均 91.1）> **GPT-6 Luna 90.2%**（89.6）> **DS-base 89.5%**（88.2）> DS-fast 89.2 > MiniMax 88.5 > GLM 88.2 > MiMo 88.2 > Qwen 87.5 > GPT-5.6 84.8 > Hy4 81.4。R6 归档（149 首版）已同步更正标签并重算；主口径以本报告为准。

## 这一轮的新东西

- **强化符文全量**：R6 的 5 模型 × 1 轮 pilot → 10 模型 × 2 轮；同时报告部分分、exact、合法 JSON、成本。
- **装备 pilot**：LoL 商店两类任务（推荐三件 / 悬停装备 + 价格）；5 张 1024px 截图在 [images/](images/)。
- **HUD seed pilot**：3 个 LoL 局内 seed；字段级评分；记录 prompt schema 缺陷。
- **英雄 pilot**：5 例 / 39 称号（seed + LOLM 2 例 + LoL 选人卡片裁切 2 行）；集合 + 称号/英雄别名。
- **决策 rubric + pilot**：4 维 + 断言 + 10 情境；先跑 4 情境 × 4 候选 × 2 个 LLM 裁判，发现 rubric 与断言不一致、裁判断言口径差异；未人工校准。
- **更正重复帧**：148 帧基线；R6 归档加更正说明。
- **模型 Logo**：沿用 R6 的 10 个模型 Logo；R7 看板/海报继续使用；来源见 R6 `logos/README.md`。

## 文件

- [REPORT.md](REPORT.md) · [SCENARIOS.md](SCENARIOS.md) · [PROMPTS.md](PROMPTS.md) · [DECISION_RUBRIC.md](DECISION_RUBRIC.md)
- [site/index.html](site/index.html) · [poster/poster.png?v=2](poster/poster.png?v=2) · [poster/banner.png?v=2](poster/banner.png?v=2)
- [round7-state-summary.json](round7-state-summary.json) · [round7-state-manifest.json](round7-state-manifest.json)
- [round7-augment-summary.json](round7-augment-summary.json) · [round7-equipment-summary.json](round7-equipment-summary.json) · [round7-hud-summary.json](round7-hud-summary.json) · [round7-hero-summary.json](round7-hero-summary.json) · [round7-decision-summary.json](round7-decision-summary.json)
- `raw/`：state 2,960、强化选择 2,370、equip 100、hud 60、hero 100、decision 16 回答 + 32 裁判；cases 清单
- `source/`：评测/分析脚本；`images/`：装备 5 + HUD 3 + 英雄 5 + 决策 4；`logos/`：Logo

## 历史

- Round 6（2026-12-26，149 帧首版）：[round6-state-v2-2026-12-26](https://github.com/YuanCao1996/dsh-game-jinbao/blob/main/docs/benchmarks/round6-state-v2-2026-12-26/README.md) —— 含 1 张重复帧，R7 已修正；归档保留。
- Round 5 / Round 4：[全部评测档案](https://github.com/YuanCao1996/dsh-game-jinbao/blob/main/docs/benchmarks/README.md)
