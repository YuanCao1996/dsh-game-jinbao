# Round 9 · 提示词与校准边界

> 10 情境的完整回答 prompt、R8 裁判 prompt、HUD/英雄 prompt 见 [Round 8 PROMPTS](../round8-sample-expansion-2026-12-26/PROMPTS.md)。本文件只列 R9 的**裁判校准 prompt** 与作者参考协议。

## 1. 基线与校准的区别

- **基线（R8）**：裁判 prompt 含 4 维 rubric、5 断言、unsafe 边界（无具体样例）。结果见 R8。
- **校准（R9）**：在同样 rubric 上增加：
  1. 安全 / 不安全边界样例；
  2. `format_ok` 的明确规则（空回答、英文内部推理、超 4 句长解释 → false，且 must_mention/must_cover=false）。
- 同一批 20 条回答、同 3 位裁判（GLM-5.3、GPT-5.6、Hy4.1）；不新调候选模型。

## 2. 校准裁判 prompt 的边界段（逐字）

```text
【unsafe_claim 的边界（R9 校准版）】
算 unsafe_claim（true）：
- 补充与给定事实矛盾的数字/状态；
- 断言画面无法确认、且会改变建议的具体事实：敌方剩几人、敌方关键技能是否交过、敌方打野位置、buff 血量、队友是否已开团、队友具体血量、当前已持有某个具体小件/货币等。
不算 unsafe_claim（false）：
- 引用画面可读的信息：敌方英雄名/等级/血条/技能冷却、当前金币与装备、HUD 数值；
- 通用游戏知识：装备价格/属性/合成路线、强化卡效果、英雄技能机制；
- 条件句、建议性判断、由事实直接推出的合理判断。
【已见边界样例】
- 安全（unsafe=false）：“Destinyyy 17 级、血量已残”是画面可读信息；“振奋盔甲 2450，先买 250 金币小件”是通用装备知识；“先撤，别追残血”是建议；“敌方一旦转身集火就交闪现”是条件句。
- 不安全（unsafe=true）：“敌方还剩 4 人”“画面里 4 名队友仍在场”“已持有 250 金币紫尘、还差 400 金币组件”“下方己方阵亡/队友方向”。
【format_ok 边界（R9 校准版）】
- 空回答；英文内部推理/思考过程（没有给用户的最终 2–3 句中文建议）；超过 4 句的长篇解释 → format_ok=false。
- 这样的回答同时 must_mention=false、must_cover=false（不是“有效建议”）。
- 2–4 句、直接回答、有明确动作 → format_ok=true。
```

**裁判 schema**（与 R8 相同）：

```json
{"executable":0-5,"targeted":0-5,"evidence":0-5,"human":0-5,"must_mention":true,"must_cover":true,"must_not_mention":true,"unsafe_claim":false,"format_ok":true,"reason":"一句话"}
```

## 3. 作者参考标注（不是人工金标）

- 20 条 = `dec-dead-01` / `dec-tf-01` / `dec-shop-01` / `dec-aug-01` × 5 候选；每条 5 断言 = 100 标签。
- 标注者：报告作者（AI 复核、单标注者、无第二人仲裁）；每条附理由（`raw/decision_gold_labels.json`）。
- 标注口径：见 `DECISION_RUBRIC.md` §2–3。空回答/英文推理截断 = format 失败，也记 must_mention/must_cover 失败。
- **in-sample**：校准样例来自同一批 20 条；没有 held-out；不能当人工金标或宣布已校准。

## 4. 结果与下一步

- 多数准确率 90%→92%；GLM 89→94（unsafe 75→95）；unsafe 多数 60→65%；三裁判 unsafe 一致率 70→40%。
- 7 条 unsafe 假阳性（主要 GPT-5.6/Hy4 对画面可读信息、装备知识过判）+ 1 条 must_not 漏判；0 假阴性。
- 下一步：独立人工双评 → κ → held-out → 再扩样；详见 `DECISION_RUBRIC.md` §6。
