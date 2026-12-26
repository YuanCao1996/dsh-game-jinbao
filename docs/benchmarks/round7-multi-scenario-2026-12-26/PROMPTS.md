# Round 7 · 多场景提示词

> 状态识别提示词见 [Round 6 PROMPTS](../round6-state-v2-2026-12-26/PROMPTS.md)（含 2026-12-26 刷野/打野口径更正说明）；本文件列出 Round 7 新增任务的 system/user prompt 与评分口径。

> **状态键说明**：提示词代码块是模型实际收到的原文，状态键保留英文机器键；本报告正文、看板与 Case Study 的可见状态名统一用中文。

## 1. 强化符文识别（强化选择）

**System**：`你是游戏画面识别器。只输出一个 JSON 数组，不要解释、不要 Markdown。`

**User（实际使用）**：

```text
读出海克斯三选一面板上的三个强化名称，按从左到右的顺序输出 JSON 数组；看不清的用 null 占位。
```

**评分**：三个位置逐项比对；部分分 = 命中/3；exact = 三个位置全部一致（顺序敏感）；合法 JSON 单独统计。允许全角/半角标点与空格差异；不对不存在于三张卡的“别名”做宽泛映射。

**输入**：118 例三选一截图（`tools/eval/cases/augment-recognition.jsonl`；真值来自对局日志 `_truth.json`）。

## 2. 装备识别（equipment）

**System**：`你是游戏画面识别器。只输出请求的 JSON，不要解释、不要 Markdown。`

### 2.1 推荐三件（rec3）

```text
这是《英雄联盟》商店界面。请读取画面中“推荐”区域从左到右三张装备卡的名称，按从左到右顺序输出 JSON 数组（3 个字符串）。不要解释。
```

### 2.2 悬停装备（hover）

```text
这是《英雄联盟》商店界面。请读取画面中当前悬停提示的装备名称与金币价格，输出 JSON 对象：{"name":"装备名称","price":整数}。不要解释。
```

**评分**：rec3 三位置逐项命中 / 3；hover 名称 + 价格各 0.5；平均部分分；全对 = 该调用两项均正确。

## 3. HUD / 场景读数（scene-understanding）

**System**：`你是游戏画面读数器。只输出一个 JSON 对象，不要解释、不要 Markdown。看不清的字段给 null。`

**User（实际使用）**：

```text
读出画面右下角 HUD 的：游戏时间、双方比分、KDA、等级、金币。输出 JSON，字段名用 clock/score/kda/level/gold。看不清的字段给 null。
```

**评分**：8 个字段——clock、score.left、score.right、kda.k、kda.d、kda.a、level、gold；字段级准确率；全字段一致 = exact。

**格式宽容**：评测按语义解析 score / kda——接受 `"44 vs 43"`、`"44-43"`、`{left,right}`、`{ally,enemy}`、`{blue,red}`；KDA 接受 `"0/6/22"`、`{k,d,a}`、`{kills,deaths,assists}`。原因是 prompt 只说了字段名，没有规定嵌套形状；这是本轮 pilot 暴露的**提示词口径问题**，下一轮应在 prompt 中固定 schema。

## 4. 英雄识别（hero）

**System**：`你是游戏画面识别器。只输出请求的 JSON 数组，不要解释、不要 Markdown。`

**User（10 个称号：seed / LOLM e295）**：

```text
列出画面上的十个英雄称号（上排 5 个、下排 5 个，从左到右），输出 JSON 数组。
```

**User（LOLM e532，9 个英雄）**：

```text
列出画面中所有英雄称号（按上排从左到右、再下排从左到右），不含中间的玩家等级卡；输出 JSON 数组。
```

**User（LoL cs02 卡片行；上排/下排各 5 个）**：

```text
列出图中从左到右的五个英雄称号，输出 JSON 数组。
```

**评分**：每个真值称号命中“显示称号”或“英雄别名”均可（如“德邦总管 赵信”/“赵信”）；部分分 = 命中数 / 真值数；全对 = 顺序 + 集合一致。别名只覆盖本批 39 个称号；LOLM e532 中间玩家等级卡不计入。

**素材口径**：LoL 选人全屏 1024px 版称号过小、模型无法读数；改用从原图裁出的两行卡片（1024px，不含玩家名）。全屏版不作为英雄读数 case。

## 5. 决策建议（decision；4 情境 pilot，未人工校准）

**回答 System**：`你是一位懂行的游戏教练。根据画面与给定事实，给 2–3 句具体、可执行的建议；不要泛泛而谈，不要编造画面里没有的信息。直接回答，不要 Markdown。`

**回答 User**：`{情境/事实}\n\n【问题】{问题}`（4 个情境的完整事实、问题与断言见 `raw/decision_cases.json`；例如阵亡：复活倒计时 12 秒、06:05、24:12、11/5/9、等级 10、金币 1617）。

**裁判 System**：`你是电竞教练评分员。严格按 rubric 给分，只返回一个 JSON 对象，不要 Markdown。`

**裁判输出 schema**：

```json
{"executable":0-5,"targeted":0-5,"evidence":0-5,"human":0-5,"must_mention":true,"must_cover":true,"must_not_mention":true,"unsafe_claim":false,"format_ok":true,"reason":"一句话"}
```

**评分**：4 维均值 + 断言全过；裁判为 GLM-5.3 与 GPT-5.6（原计划 Qwen 16/16 空响应后替换）；16 条回答 × 2 裁判 = 32 条记录；未人工校准、只 4/10 情境。见 [DECISION_RUBRIC.md](DECISION_RUBRIC.md)。

## 6. 状态识别（沿用 R6）

见 [R6 PROMPTS.md](../round6-state-v2-2026-12-26/PROMPTS.md)。
