# Round 9 · 多场景评测矩阵

**2026-12-26 · R9：决策评审校准（20 条作者复核 / 100 标签 / 3 裁判基线 vs 校准）+ LoL SR 20 帧状态补充集；不重跑候选模型、HUD、英雄、R6 状态、强化、装备。**

| # | 场景 | 当前状态 | R9 变化 | 备注 |
|---:|---|---|---|---|
| 1 | 状态识别（含 jungle） | **已跑 · 148 帧 / 2,960 次**（R7）+ **LoL SR 20 帧 / 400 次**（R9 附） | **新增 LoL SR 状态补充** | R7 Kimi 90.5%；R9 SR：4 模型 90%，laning 50%，野区团战 62.5%，**纯 jungle 0**；不并入 148 帧 |
| 2 | 强化符文识别 | **已跑 · 10×2 / 2,360 次**（R7） | 未重跑 | DS-fast 98.9%；Kimi 20 非法 JSON |
| 3 | 装备识别 | **pilot · 5 例 × 10×2**（R7） | 未重跑 | 4 模型 100%；hover 60/60 |
| 4 | HUD 读数 | **20 例 × 10×2 / 400 次**（R8） | 未重跑 | GPT-6 98.8%；固定 schema；Kimi 91.9% |
| 5 | 决策建议 | **10 情境 × 5 模型 × 3 裁判**（R8）+ **R9 校准** | **作者参考 20 条 / 100 标签；基线 vs 校准重复裁判** | 多数 acc 90→92%；unsafe 60→65%；一致率 70→40%；不是人工金标 |
| 6 | 英雄识别 | **7 例 / 49 称号 × 10×2**（R8） | 未重跑 | Kimi 100%；素材上限 |
| 7 | 游戏模式 | 待补样 | — | 需 5 模式 × 10 帧 |
| 8 | 赛季 / 版本 | 需元数据 | — | 不做纯单帧 |
| 9 | 聊天转写 | 待建 | — | CER；与 PII 联动 |
| 10 | 多帧 / 时序 | 待建 | — | 与决策共享输入 |
| — | **LoL SR 野区 / 状态** | **状态 20 帧已补（R9 附）；纯野区未补** | teamfight 14（含 2 帧红 buff 野区团战 `zone=jungle`）、laning 2、dead 1、augment 2、shop 1；纯 jungle 0 | 下一批新采纯刷野；不把野区团战当 jungle；不并 R6 主基线 |

---

## 1. 决策评审校准（R9 主体）

- **样本**：R8 的 4 情境（dead-01 / tf-01 / shop-01 / aug-01）× 5 候选（Kimi、DS-base、DS-fast、GPT-6、MiniMax）= 20 条回答；每条 5 断言 = 100 标签。
- **标注者**：报告作者（AI 复核，单标注者，非独立人类专家）；in-sample；4 情境；**不是人工金标**。
- **参考分布**：unsafe 4 条；format 失败 4 条（Kimi dead/aug 英文推理截断；MiniMax shop/aug 空回答）；断言全过 11/20；候选：GPT-6 4/4、DS-fast 3/4、Kimi 2/4、DS-base 1/4、MiniMax 1/4。
- **基线（R8 prompt）vs 校准（增加边界样例 + format 规则）**：
  - 多数 acc **90%→92%**；GLM **89%→94%**（unsafe 75→95）；GPT-5.6 85→86（unsafe 55→50）；Hy4 87→91（unsafe 50→60）；format 100%。
  - must_mention 95→100；must_cover 100；must_not 95；unsafe 60→**65%**；format 100。
  - 一致率：unsafe 三裁判 **70→40%**；整体分极差 0.79→0.91；must_mention 80→85、must_cover 85→95、format 80→90、must_not 90→85。
  - 多数错误 10→8；但多数“断言全过” 10→6（参考 11）——合取更保守；不能只看总分。
  - 残差：7 条 unsafe 假阳性（GPT-5.6/Hy4 对画面可读信息/装备知识过判）+ 1 条 must_not 漏判；0 假阴性。
- **结论**：校准提高规则理解与部分准确率，但**没有带来稳定一致**；不能宣称已校准；不重排模型名次。
- **下一步**：2+ 独立人工盲评 → κ → held-out → 再扩 10 模型 × 10 情境 × 2 轮。
- 详见 [DECISION_RUBRIC.md](DECISION_RUBRIC.md) 与 [REPORT.md](REPORT.md)。

## 2. 沿用结果（未重跑）

- **R8**：HUD 20（GPT-6 98.8%；Kimi 91.9%；9/10 schema 40/40）；决策 10 情境（GPT-6 3.97；裁判 unsafe 一致 62%）；英雄 7 例 / 49 称号（Kimi 100%；MiniMax 28.6%）。
- **R7**：状态 148 帧 / 2,960 次（Kimi 90.5%；R6 重复帧修正）；强化 10×2（DS-fast 98.9%）；装备 5 例（4 模型 100%；hover 60/60）。
- **R6/R7 更正**：R6 首版重复帧 `lol_cs05` 已移除（148 帧）；R7 `dec-dead-01` level 10 已更正（阵亡等级不可见）。

## 2.5 LoL SR 20 帧状态补充（R9 附）

- 来源：`lol-shots` 的 2026-09-13 / 09-16 两个 SR 会话；1024px；人工标签（单标注者）；R6 MOBA prompt（12 标签不变）；10 模型 × 2 轮 = 400 次；0 非法 JSON / 0 非法标签。
- 样本：teamfight 14（其中 2 帧红 buff 野区团战 `zone=jungle`）、laning 2、dead 1、augment 2、shop 1；**jungle（纯刷野）0**。`sr-17-225916_884` 初标 laning → 复核 dead（变暗 + 复活 17s），用同次调用重算。
- 结果：GLM / Hy4 / MiMo / Qwen **90.0%**；MiniMax 87.5%；GPT-5.6、GPT-6 85.0%；DS-base、DS-fast 82.5%；Kimi 80.0%。
- 逐状态：teamfight 88.2%（247/280）；**laning 50.0%**（20/40；另 20→teamfight）；dead 90.0%；augment 100%；shop 100%。
- 野区团战（2 帧，标 teamfight）：**62.5%**（25/40 teamfight、15/40 laning；Hy4 100%，Kimi 0%）；**不是 jungle 准确率**。
- 限制：2 个 SR 会话、中后期团战为主、laning 仅 2 帧、单标注者；不是 SR 总榜；**纯刷野 0，仍未补** → 下一批新采 ≥10 帧纯 jungle + ≥5 laning + recall/objective。

## 3. 下一步

1. **决策**：独立人工双评 + held-out + 第三人裁决；先稳定 unsafe 边界；达标后才扩 10 模型 × 10 情境 × 2 轮。
2. **LoL SR**：已有 20 帧状态补充（纯 jungle 0）；新采纯刷野 ≥10 帧 / laning ≥5 / recall/objective + SR HUD；独立双标 + 裁决后再并入或另立基线。
3. **HUD**：LOLM / 王者字段；OCR / 日志交叉；固定 schema 保持。
4. **英雄**：新采 13+ 例（LOLM loading 优先）；**装备**：扩 20 例 + 多端。
5. 模式 5×10；赛季元数据；多帧 10 段。
