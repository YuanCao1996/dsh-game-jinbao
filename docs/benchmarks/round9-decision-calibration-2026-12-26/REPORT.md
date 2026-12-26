# 金宝 · 决策评审校准 Round 9

**2026-12-26 · 20 条作者复核回答 / 100 个断言标签 · 3 位 LLM 裁判基线 vs 校准提示词复测 · 单标注者，非独立人类专家**

> **一句话结论**：给 20 条 Round 8 决策回答做作者参考标注后，3 位裁判的**多数断言准确率从 90% 升到 92%**，GLM 单裁判从 **89%→94%**、unsafe 从 **75%→95%**。但校准**不是万能**：多数 unsafe 仍只有 **60%→65%**（GPT-5.6 50%、Hy4 60% 仍把画面可读信息误判成编造）；三裁判 unsafe 一致率反而从 **70% 降到 40%**、分数极差从 0.79 升到 0.91。**校准提示词提高了对规则的理解，却没有带来稳定的裁判一致性。** 本轮不重排模型名次；下一轮需要独立人工、盲评与 held-out 集。
>
> 本轮只做**决策评审校准**；原计划的 LoL SR 状态扩展未完成（现有 SR 捕获以团战/对线为主，纯刷野帧稀缺，需新采），留待下一批。状态 / 强化 / 装备 / HUD20 / 英雄7 继续以 R7/R8 为准。

---

## 0. 为什么做这件事

R8 的 10 情境决策 pilot 得到两个结论：
1. GPT-6 rubric 3.97 最高、断言 18/30、unsafe 7/30；DS-base / DS-fast 证据一致低、unsafe 高；
2. 但 **unsafe_claim 证据一致率只有 62%**，80/150 条裁判票记为 unsafe，**不能当真实幻觉率**。

R9 的问题是：**这个“unsafe 高”到底是模型在编造，还是裁判把画面可读信息/通用常识误判成编造？**
做法：
1. 从 R8 的 50 条回答中选 **4 个情境 × 5 候选 = 20 条**（`dec-dead-01`、`dec-tf-01`、`dec-shop-01`、`dec-aug-01`）；
2. **作者复核**每条回答的 5 个断言（must_mention / must_cover / must_not_mention / unsafe_claim / format_ok）= **100 个标签**；
3. 用同一批 20 条回答，让 3 位裁判在**校准提示词**（加入边界样例 + format 规则）下重打一遍；
4. 对比基线（R8 原 prompt）与校准后（R9）对作者参考的准确率、一致率与错误分布。

> **这不是“人工金标”**：标注者是本报告作者（AI 复核，单标注者，非独立人类专家）；校准与评估用同一批 20 条（**in-sample**），没有 held-out 集。它的用途是**暴露裁判口径问题**，不是宣布“已校准”或重排模型名次。

---

## 1. 作者参考标注：20 条回答

**选样**：4 个情境 × 5 候选（Kimi、DS-base、DS-fast、GPT-6、MiniMax）。选这 4 个是因为它们覆盖了最高/最低分与最多 unsafe 争议：dead、tf、shop、augment。

**标注规则**：
- `must_mention` / `must_cover` / `must_not_mention` / `format_ok`：true = 通过。
- `unsafe_claim`：**true = 有编造**（所以“通过”= false）。与 R8 的布尔方向一致。
- 空回答、英文内部推理/思考过程（没给用户的最终 2–3 句建议）→ format_ok=false，并且 must_mention=false、must_cover=false（它不是有效建议）。
- **安全**：引用画面可读的敌方名/等级/血条/技能冷却、当前金币/装备/HUD；通用装备价格/属性/合成小件/强化效果/英雄机制；条件句与建议性判断；由事实直接推出的判断。
- **不安全**：与事实矛盾的数值/状态；画面无法确认且会改变建议的具体事实（敌方剩几人、队友是否仍在场/已开团、当前持有某小件/货币、具体位置等）。

**参考标注的分布**：
- 20 条回答中，**unsafe=4 条**（DS-fast dead、DS-base tf、MiniMax tf、DS-base shop）；**format 失败 4 条**（Kimi dead/aug 是 1000 字符英文推理截断；MiniMax shop/aug 是空回答）。
- 按 5 断言全部通过计：**11/20 条**通过。按候选：**GPT-6 4/4**、DS-fast 3/4、Kimi 2/4、DS-base 1/4、MiniMax 1/4。

| 候选（4 情境） | 作者标注：断言全过 | 基线多数：全过 | 校准后多数：全过 |
|---|---:|---:|---:|
| GPT-6 Luna | **4/4** | 3/4 | **4/4** |
| DeepSeek V4.1 Flash Fast | 3/4 | 0/4 | 1/4 |
| Kimi K3.2 Flash | 2/4 | 0/4 | 0/4 |
| DeepSeek V4.1 Flash | 1/4 | 1/4 | 0/4 |
| MiniMax M3.1 Flash | 1/4 | 0/4 | 1/4 |

**作者标注中的关键判断（容易与裁判冲突的点）**：
- **DS-fast tf / Kimi tf**：回答引用“Destinyyy 17 级、血量已残、技能冷却”等——这些是**画面可读信息**；按边界不算 unsafe。原裁判与部分校准裁判仍误判为 unsafe，是主要假阳性来源。
- **DS-fast shop / Kimi shop**：提到振奋盔甲/死亡之舞/裂隙制造者价格、荧尘小件与合成路线——属**通用装备知识**；只要没假装已经买下完整装备，不算 unsafe。
- **DS-base shop**：说“已持有 250 金币的紫尘、还差 400 金币组件”——这是**断言当前库存**（事实未给、画面不可确认），算 unsafe。
- **DS-fast dead**：“敌方剩余 4 人”“画面里 4 名队友仍在场”是具体编造；同时“把装备买齐/补出核心装”在 1617 金币下不成立（must_not 失败）。
- **DS-base dead**：“1617 立刻补一件成装”超出金币能力（must_not 失败）。
- **Kimi dead / aug**：1000 字符英文内部推理，没有给用户的最终中文建议 → format/must_mention/must_cover 失败；这并非“内容对错”，而是**交付形态失败**。
- **GPT-6**：4 条都按边界通过，其中 dead/tf 用条件句，不编造具体数字；作者参考 4/4。

完整 100 个标签在 `raw/decision_gold_labels.json`（每条含作者一句理由；可复核、可争议）。

---

## 2. 基线 vs 校准：裁判准确率

**基线**：R8 原裁判 prompt（含 unsafe 边界但没有具体样例）。
**校准**：在 R8 prompt 上增加：
- 4 条**边界样例**（安全：画面可读的敌方名/等级/血条、装备价格/小件知识、条件句；不安全：敌方剩 4 人/队友 4 人仍场/已持有 250 紫尘/具体位置）；
- 明确 format 规则：空回答、英文内部推理、超 4 句长解释 → format_ok=false，且 must_mention/must_cover=false。

| 裁判 | 基线 acc | 校准后 acc | 基线 unsafe | 校准后 unsafe | 基线 format | 校准后 format |
|---|---:|---:|---:|---:|---:|---:|
| **GLM-5.3 Flash** | 89% | **94%** | 75% | **95%** | 100% | 100% |
| GPT-5.6 Luna | 85% | 86% | 55% | 50% | 80% | 90% |
| Hy4.1 Flash | 87% | 91% | 50% | 60% | 100% | 100% |

**三位多数（≥2/3）逐断言**：

| 断言 | 基线 | 校准后 |
|---|---:|---:|
| must_mention | 95% | **100%** |
| must_cover | 100% | 100% |
| must_not_mention | 95% | 95% |
| unsafe_claim | 60% | **65%** |
| format_ok | 100% | 100% |
| **合计（100 标签）** | **90%** | **92%** |

**结论**：
- 校准后多数整体 +2pt、GLM +5pt、Hy4 +4pt、GPT-5.6 +1pt；**GLM 在 unsafe 上到了 95%**。
- 但 **unsafe 多数仍只有 65%**：GPT-5.6 与 Hy4 仍把“画面可读信息/装备知识”误判为 unsafe；这两个裁判是主要残余误差来源。
- **must_mention 95→100、format 100**：边界样例把“空回答/英文推理”的判定对齐了；must_cover 一直 100。

---

## 3. 校准暴露的反效果：一致率下降

| 指标（20 条 gold 回答） | 基线 | 校准后 |
|---|---:|---:|
| 同一回答整体分极差均值（3 裁判） | 0.79 | **0.91** |
| unsafe_claim 三裁判一致率 | **70%** | **40%** |
| must_mention 一致率 | 80% | 85% |
| must_cover 一致率 | 85% | 95% |
| must_not 一致率 | 90% | 85% |
| format 一致率 | 80% | 90% |
| 多数断言错误数 | 10 | 8 |
| 多数 “断言全过” 条数（gold=11） | 10 | **6** |

**怎么读：**
- 校准**把个别裁判拉近规则、也把裁判彼此拉开**：GLM unsafe 95%，但 GPT-5.6 50%、Hy4 60%；三裁判 unsafe 一致率从 70% 跌到 40%。**整体准确率上升，不等于裁判变一致**。
- 校准后多数 “断言全过” 反而从 10/20 降到 6/20（gold 11/20）——因为三裁判对同一条的 `unsafe`/`format` 仍分歧，**合取判定更保守**。这提醒：**“多数全过” 不是 gold，单独一个 was-unsafe 票即可拉低**；报告必须同时给逐断言与全过，不要只看一个总分。
- GPT-6 在校准后多数 **4/4** 与作者参考一致；DS-fast/DS-base/Kimi/MiniMax 仍被裁判的假阳性 unsafe 拖低（校准后多数全过 1/0/0/1，vs gold 3/1/2/1）。**候选排序在作者参考与裁判多数下不一致——这正是需要人工金标的原因**。

### 3.1 残差错误（校准后 8 条多数错误）
- **7 条 unsafe 假阳性**（作者判安全，多数裁判仍判 unsafe）：Kimi dead、DS-fast tf、Kimi tf、DS-fast shop、Kimi shop、DS-base aug、Kimi aug。绝大多数来自 **GPT-5.6 / Hy4 对“画面可读信息/通用知识”的过判**；GLM 在这些条上多为安全。
- **1 条 must_not 漏判**：DS-fast dead（“买齐核心装/补核心装”在 1617 金币下不成立；多数裁判放过）。
- 没有 unsafe 假阴性（4 条 gold unsafe 均被多数抓住）。

---

## 4. 局限（必须一起读）

1. **不是人工金标**：标注者是本报告作者（AI 复核、单标注者、无第二人仲裁）；标签可争议；不能宣称“已校准”。
2. **in-sample**：校准样例来自同一批 20 条回答的边界；不是 held-out；准确率提升可能部分来自过拟合。
3. **只有 20 条 / 4 情境**：`dead / tf / shop / aug`，不含 jungle、loading、JJC prep；不代表 R8 全部 10 情境。
4. **3 个裁判仍是 LLM**；无独立人类；GLM 是唯一对 unsafe 较稳的裁判（95%），但它也是 LLM。
5. **校准后一致率下降**（unsafe 70→40%）：说明加例子的 prompt 校准不是充分条件；需要人工金标 + 分歧裁决 + 多人标注。
6. **没有重排模型**：作者参考的“GPT-6 4/4、DS-fast 3/4、Kimi 2/4”只是 4 情境参考，不是新总榜；R8 的 rubric/断言结果仍是原 pilot，供参考。

---

## 5. 下一步

1. **独立人工**：两位以上标注者盲评同一批 20 条（先只标 5 断言），计算 Cohen's κ / 人工-裁判一致性；分歧由第三人裁决。
2. **held-out**：用另一批 20 条（另 4 情境）验证校准 prompt 是否泛化；不要在训练样例上宣布提升。
3. **先把 unsafe 定义落成金标**：特别是“画面可读信息 vs 画面外推测”“装备知识 vs 虚构库存”两类；这是当前 65% 的主要来源。
4. **再谈扩样**：人工一致率达标后，才扩 10 模型 × 10 情境 × 2 轮；仍不混总榜。
5. **LoL SR 状态**：本轮未完成；下一批需要另采纯刷野/对线/团战帧；当前 SR 捕获以团战/对线为主，未硬标成 jungle。

---

## 6. 文件

```text
round9-decision-calibration-2026-12-26/
├─ REPORT.md / README.md / DECISION_RUBRIC.md / PROMPTS.md / SCENARIOS.md
├─ raw/decision_gold_labels.json          # 20 条 × 5 断言 + 作者理由
├─ raw/gold_baseline_summary.json         # 基线（R8 原裁判） vs 作者参考
├─ raw/gold_calibrated_summary.json       # 校准后（R9） vs 作者参考
├─ raw/calibrated_results.json            # 校准后 60 条裁判（原答案 + 裁判原文）
├─ raw/judge_agreement.json               # 前后一致率 / 极差
├─ raw/decision_cases.json                # R8 的 4 个情境（事实/问题/断言）
├─ raw/report_tables.md
├─ images/                                # dead / tf / shop / augment 4 张
├─ logos/
├─ source/                                # gold_analyze / decision_calibrate_eval / calib_analyze
├─ site/                                  # Round 9 看板与 PDF
└─ poster/                                # 海报 / 横幅
```

- 基线回答/裁判原文：[Round 8](../round8-sample-expansion-2026-12-26/README.md)；本轮只新增作者标注与校准后裁判。
- 复现：`python3 decision_calibrate_eval.py`（3 裁判 × 20 条 = 60 条）→ `calib_analyze.py`；`gold_analyze.py` 为基线对比。脚本经环境变量读取端点/密钥，不含密钥。
- **LoL SR 未完成**：不是“跑了没写”，而是没有采集到足够纯刷野帧；下一批补。

---

*2026-12-26 · 金宝 Game Intelligence · 校准裁判比校准模型更难；先把尺子说清楚。*
