# Round 9 · 提示词与校准边界

> 10 情境的完整回答 prompt、R8 裁判 prompt、HUD/英雄 prompt 见 [Round 8 PROMPTS](../round8-sample-expansion-2026-12-26/PROMPTS.md)。本文件只列 R9 的**裁判校准 prompt** 与作者参考协议。

> **状态键说明**：提示词代码块是模型实际收到的原文，状态键保留英文（lobby / ready / …）；本报告正文、看板与 Case Study 的可见状态名统一用中文。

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

---

## 5. 附：LoL SR 20 帧状态补充集 prompt（R9.1）

复用 R6 的 MOBA 状态 prompt，**12 个标签不变**（含刷野/打野）；只把游戏名设为《英雄联盟》。system：

```text
你是游戏画面状态分类器。只输出一个 JSON 对象，不要解释、不要 Markdown。
```

user：

```text
这是《英雄联盟》的一张真实截图。请判断当前最主要、可交互或可感知的游戏状态。只输出 JSON：
{"state":"<label>","confidence":0.0}

可选 state：
- lobby：游戏大厅/主界面/组队房间/匹配排队等待（尚未匹配成功或进入选人）
- ready：已匹配到对局，等待点击确认/接受/准备就绪倒计时
- champ_select：英雄选择/禁用/备战选人界面（英雄卡、候选栏、禁用栏等）
- loading：对局加载画面或 VS 加载展示页，尚无完整对局 HUD
- laning：对局内非团战阶段（对线、清线、补刀、走位、游走、推塔等）
- jungle：打野/刷野：玩家在野区清理野怪或拿 buff（非对线补刀、非多人团战、非大型资源团）
- teamfight：对局内多人交战/团战/技能与伤害数字密集/连续击杀播报
- shop：游戏内装备商店或购买/装备面板打开（即使同时阵亡）
- dead：玩家已阵亡：画面变灰/阵亡提示/等待复活倒计时/查看死亡回放等
- augment：强化符文/海克斯/技能强化等选择面板打开（三选一或多选一）
- ended：对局结束/结算/赛后展示（胜利/失败、数据面板、第X名、3D英雄展示等）
- unknown：无法判断

判定优先级（同时出现时）：augment > shop > dead > ready > champ_select > loading > teamfight > jungle > laning；lobby/ended 只在明确出现时选。
注意：截图是脱敏缩略图，部分文字/头像/聊天可能被马赛克遮挡；请按可见 UI 结构判断，不要仅因遮挡或分辨率选择 unknown。
confidence 为 0 到 1 的小数。
```

**评分与边界**：
- exact match `ground_truth.state`；同时记录 valid JSON / valid label / confidence。
- 10 模型 × 2 轮 = 400 次；0 非法 JSON、0 非法标签。
- 20 帧标签：团战 14（含 2 帧红 buff 野区团战，`meta.zone=jungle`，state 仍是团战）、对线/发育 2、阵亡 1、强化选择 2、商店 1；**纯刷野 0**。
- 更正：`sr-17-225916_884` 初标对线/发育 → 复核阵亡（画面变暗 + 复活 17s），用同次 400 次调用重算。
- 不并入 R6 148 帧；不把 2 帧野区团战的 62.5% 当刷野/打野准确率。
