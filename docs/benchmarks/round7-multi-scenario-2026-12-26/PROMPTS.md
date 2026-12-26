# Round 7 · 多场景提示词

> 状态识别提示词见 [Round 6 PROMPTS](../round6-state-v2-2026-12-26/PROMPTS.md)；本文件列出 Round 7 新增任务的 system/user prompt 与评分口径。

## 1. 强化符文识别（augment）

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

## 4. 决策建议（rubric；未跑模型分）

见 [DECISION_RUBRIC.md](../DECISION_RUBRIC.md)。

## 5. 状态识别（沿用 R6）

见 [R6 PROMPTS.md](../round6-state-v2-2026-12-26/PROMPTS.md)。
