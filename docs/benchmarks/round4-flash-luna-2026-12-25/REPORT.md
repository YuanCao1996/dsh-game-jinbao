# 游戏理解能力评估 · OpenCode Go 全部 Flash 模型 + GPT-Luna（Round 4）

2026-12-25 21:31–21:58 CST。**沿用 Round-3 的四游戏五端细粒度画面状态理解评测系统**：147 帧、5 个端、13 种状态、2 轮、每模型 294 次计分调用。本轮把模型从 4 个扩到 **10 个**：OpenCode Go 当前目录里的全部 8 个 flash 模型 + GPT-Luna 两个型号（`gpt-6-luna`、`gpt-5.6-luna`）。

前一轮报告：（R3，147 帧、4 个 chat 模型 + Gemini decision；本轮 R3 参考摘要见 `raw/r3-reference-summary.json`）。

> 本文的“游戏理解”指**画面状态理解**：仅凭一张脱敏游戏截图判断当前最主要、可交互或可感知的游戏状态（lobby / ready / champ_select / loading / laning / teamfight / shop / dead / augment / carousel / preparation / combat / ended）。它与 Round-3 的 147 帧、标签、prompt、评分口径完全一致；不包含策略建议、英雄/强化识别、HUD 读数等其它任务。若要把“理解”扩到策略建议/主观 rubric，建议另开一轮，不要用本轮状态准确率替代。

## 0. 先看结论

- **第一不是 GPT-Luna，而是 Kimi K3.2 Flash**：**91.2%**（268/294）、五端宏平均 **90.3%**；比上一轮第一 Qwen3.8 Flash（87.4%）高 **3.8pt**。LOLM **100%**、王者 **96.7%** 都显著领先，但 LoL 仅 79.4%、JCC 88.1%。
- **GPT-Luna 没有展示出“通用游戏理解”优势**：`gpt-6-luna` 84.0%（总榜第 5、宏平均第 7），`gpt-5.6-luna` 78.2%（第 9）；8 个 flash 模型平均 84.0%，两个 Luna 平均 81.1%。GPT-6 仅在 loading（87.5%）、teamfight（100%）、dead（42.9%）相对稳，但 laning（67.7%）、preparation（55.6%）、carousel（0%）明显拖后腿。
- **最佳“速度-成本-质量”平衡是 GLM-5.3 Flash**：86.4%、宏平均 86.1%；p50 **868ms**、p90 1446ms、p95 **1616ms**（准确率 ≥86% 的第一梯队里最快），每千张 **$0.1914**；champ_select 100%、laning 100%，但 dead 0%、carousel 25%、combat 75%。
- **MiMo-V2.6 Flash 是质量型 runner-up**：87.4% 与 Qwen3.8 并列第二；LOLM 97.6%、JCC 95.2%、loading 100%、combat 100%；但 dead 0%、carousel 25%，p50 2300ms、p90 3199ms、p95 3709ms。
- **Qwen3.8 Flash 在 Go 上保持 R3 水平**：87.4%、宏平均 88.1%（与 R3 DashScope 的 87.4%/88.1% 基本一致）；combat 100%、JCC 95.2%；但 dead 14.3%、carousel 37.5%；Go 侧 p50 2273ms、每千张 $0.1723（R3 DashScope 为 778ms / $0.1308）。
- **DeepSeek 两档不再是第一梯队**：DS-base 83.3%、DS-fast 83.7%（R3 为 86.4% / 84.0%）；DS-fast 仍最快（p50 735ms）但最贵（$0.3859/千张），combat 仅 56.2%、carousel 0%。
- **三个老硬伤依旧成立**：dead、carousel、preparation/combat 边界；本轮仅 Kimi 在 dead >50%（57.1%）、carousel 75%；多数模型 carousel 0–37.5%。**不能靠任何单模型裸判 dead/carousel。**
- **置信度仍不能直接当放行条件**：GPT-5.6 有 61 次 ≥0.9 的错答（ECE 0.193），Hy4 有 69 次（ECE 0.225）；GLM 校准最好（ECE 0.030，仅 8 次高置信错误），Kimi 次之（ECE 0.048）。
- **全量 2940 次计分调用无 HTTP 错误、无无效 JSON、无空内容**；14 次调用经重试后成功（DS-base 9 次、MiniMax 5 次），最终全部有效。

### 总榜（按总准确率；2 轮合并）

| # | 模型 | 类型 | 准确率（/294） | 五端宏平均* | LoL 34 | LOLM 42 | 王者 30 | JCC PC 21 | JCC App 20 | p50 | p90 | p95 | 每千张** |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | **kimi-k3.2-flash** | Flash | **91.2%**（268） | **90.3%** | 79.4% | **100.0%** | **96.7%** | 88.1% | **87.5%** | 1859ms | 2674ms | 2864ms | $0.3449 |
| 2 | qwen3.8-flash | Flash | 87.4%（257） | 88.1% | 83.8% | 83.3% | 93.3% | **95.2%** | 85.0% | 2273ms | 3017ms | 3497ms | $0.1723 |
| 3 | mimo-v2.6-flash | Flash | 87.4%（257） | 86.8% | 77.9% | 97.6% | 83.3% | **95.2%** | 80.0% | 2300ms | 3199ms | 3709ms | $0.1600 |
| 4 | glm-5.3-flash | Flash | 86.4%（254） | 86.1% | 79.4% | 90.5% | 90.0% | 85.7% | 85.0% | **868ms** | 1446ms | **1616ms** | $0.1914 |
| 5 | gpt-6-luna | GPT-Luna | 84.0%（247） | 83.0% | 76.5% | 90.5% | 90.0% | 85.7% | 72.5% | 1121ms | 1464ms | 1672ms | $0.1374 |
| 6 | deepseek-v4.1-flash-fast | Flash | 83.7%（246） | 83.3% | 75.0% | 86.9% | 93.3% | 78.6% | 82.5% | 735ms | 936ms | 1062ms | $0.3859 |
| 7 | deepseek-v4.1-flash | Flash | 83.3%（245） | 83.1% | 77.9% | 83.3% | 93.3% | 78.6% | 82.5% | 1309ms | 1554ms | 1678ms | $0.1930 |
| 8 | minimax-m3.1-flash | Flash | 79.6%（234） | 79.0% | 73.5% | 86.9% | 76.7% | 88.1% | 70.0% | 2571ms | 4376ms | 5706ms | $0.3350 |
| 9 | gpt-5.6-luna | GPT-Luna | 78.2%（230） | 77.5% | 79.4% | 78.6% | 83.3% | 76.2% | 70.0% | 1163ms | 1442ms | 1623ms | $0.2808 |
| 10 | hy4-flash | Flash | 73.1%（215） | 73.7% | **85.3%** | 66.7% | 63.3% | 83.3% | 70.0% | 2450ms | 3531ms | 3982ms | **$0.0849** |

\* 五端等权宏平均（LoL / LOLM / 王者 / JCC PC / JCC App 各自准确率再平均）。  
\** 每千张 = 2 轮 × 2 次调用；按 OpenCode Go 2026-12-25 列表价与 token 用量估算；DeepSeek 工作日高峰倍率在当前时段（21:30 CST）不适用。  
每模型 294 次计分调用 + 1 次预热（不计分）；p50/p90/p95 是 10 个模型并发、模型内串行负载下的墙钟值，不是单路基线。**p50**=中位数（一半调用快于它）；**p90**=90% 调用快于它；**p95**=95% 调用快于它。

**按宏平均排名**：Kimi 90.3 > Qwen3.8 88.1 > MiMo 86.8 > GLM 86.1 > DS-fast 83.3 > DS-base 83.1 > GPT-6 83.0 > MiniMax 79.0 > GPT-5.6 77.5 > Hy4 73.7。  
**按端第一**：LoL → Hy4 85.3%；LOLM → Kimi 100%；王者 → Kimi 96.7%；JCC PC → MiMo / Qwen 95.2%；JCC App → Kimi 87.5%。

---

## 1. 数据集、协议与可复现性

- **数据**：Round-3 的 147 帧、5 端：LoL 34 / LOLM 42 / 王者 30 / JCC PC 21 / JCC App 20；13 种状态：lobby 12、ready 11、champ_select 15、loading 8、laning 17、teamfight 20、shop 5、dead 7、augment 20、carousel 4、preparation 9、combat 8、ended 11。
- **标签**：直接沿用 Round-3 **2026-12-21 人工复核后的最终标签**（已修正 `lolm_e410`、`wz_f130`、`jcc_s10/s28/s41`）。本轮没有重新做标签审计；边界帧的旧争议仍在（见 §6）。
- **prompt**：完全沿用 Round-3 的 MOBA / JCC / JCCA 三套 prompt + system prompt，标签定义、优先级、隐私说明均未改。512px 宽脱敏 JPEG（实际 55 张 512×288、92 张 512×230）；单图；temperature=0（Kimi 例外，见 §7）；`max_tokens=512`（R3 为 120，见 §7 的协议差异）。
- **执行**：10 个模型并发、模型内串行；每模型先 1 次 warmup（不计分），再 2 轮 ×147 帧；shuffle 种子与 R3 相同（`7000 + pass`）。总记录 2950 = 2940 计分 + 10 warmup。
- **评分**：预测 JSON 的 `state` 与标签精确匹配；允许 Round-3 的别名归一化；不按 confidence 加权。无部分分（状态是单标签）。
- **结果**：2940/2940 计分调用 HTTP 200、合法 JSON、非空内容；无 `finish_reason=length`。14 次调用经重试后成功（DS-base 9 次、MiniMax 5 次），最终全部有效。
- **与 R3 的差异（重要）**：
  1. R4 全部走 OpenCode Go；Qwen3.8 由 R3 的 DashScope 改为 Go；`qwen3.7-flash` 在 Go 不存在，本轮未跑（R3 参考值 85.7%）。
  2. R4 `max_tokens=512`（R3=120），以容纳可能产生 reasoning 的模型；prompt/标签/图片未变。
  3. Kimi 只能用 `temperature=0.6`（Go 拒绝 0），其它模型 0；Kimi 结果有随机性，但两轮一致 142/147。
  4. 推理开关按模型能力分别设置（§7）；不是所有模型都完全关闭了推理。
  5. R4 没有 Gemini decision 对照（R3 为 choice 单题，83.0%）。
  因此 **R3 表仅作历史参照**，同模型 R4 与 R3 的差值不能直接当作模型退化。

---

## 2. 状态 × 模型（两轮合并，按调用次数）

| 状态（图/调用） | Kimi | Qwen3.8 | MiMo | GLM | GPT-6 Luna | DS-fast | DS-base | MiniMax | GPT-5.6 Luna | Hy4 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| lobby 12/24 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 87.5% | 100.0% | 100.0% |
| ready 11/22 | 100.0% | 100.0% | 100.0% | 95.5% | 100.0% | 100.0% | 100.0% | 90.9% | 100.0% | 100.0% |
| champ_select 15/30 | 73.3% | 70.0% | 80.0% | **100.0%** | 73.3% | 60.0% | 63.3% | 80.0% | 50.0% | 26.7% |
| loading 8/16 | 87.5% | 62.5% | **100.0%** | 62.5% | 87.5% | 68.8% | 50.0% | 75.0% | 87.5% | 62.5% |
| laning 17/34 | **100.0%** | **100.0%** | 85.3% | **100.0%** | 67.7% | **100.0%** | **100.0%** | 82.3% | 64.7% | 82.3% |
| teamfight 20/40 | **100.0%** | 97.5% | **100.0%** | 90.0% | **100.0%** | 80.0% | 85.0% | 92.5% | **100.0%** | **100.0%** |
| shop 5/10 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| dead 7/14 | **57.1%** | 14.3% | 0.0% | 0.0% | 42.9% | 50.0% | 42.9% | 7.1% | 35.7% | 0.0% |
| augment 20/40 | 100.0% | 100.0% | 100.0% | 95.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| carousel 4/8 | **75.0%** | 37.5% | 25.0% | 25.0% | 0.0% | 0.0% | 0.0% | 12.5% | 0.0% | 0.0% |
| preparation 9/18 | 77.8% | 83.3% | 77.8% | 88.9% | 55.6% | **94.4%** | 88.9% | 61.1% | 27.8% | 38.9% |
| combat 8/16 | 75.0% | **100.0%** | **100.0%** | 75.0% | 93.8% | 56.2% | 62.5% | 93.8% | 93.8% | **100.0%** |
| ended 11/22 | **100.0%** | 95.5% | 90.9% | 95.5% | 95.5% | **100.0%** | **100.0%** | 63.6% | 81.8% | 45.5% |

**读表要点**

- **稳定区**：lobby / ready / shop / augment 基本全对；teamfight 多数 ≥92.5%（除 DS 两档与 GLM）。
- **dead 仍是头号硬伤**：Kimi 57.1%（8/14）最好；DS-fast 50%、GPT-6/DS-base 42.9%、GPT-5.6 35.7%；Qwen 仅 14.3%，GLM/MiMo/Hy4 为 0%。14 次调用只有 7 张图，**单帧波动大**，不要用这一项做稳定排名。
- **carousel 只有 Kimi 明显可用（75%）**；Qwen 37.5%、MiMo/GLM 25%、MiniMax 12.5%，其余全 0%。4 帧样本小，但“圆形选秀台被看成 combat/preparation”是跨模型一致错误。
- **preparation/combat 边界分裂**：DS-fast 94.4% 最好；GPT-6 55.6%、GPT-5.6 27.8%、Hy4 38.9%——它们把备战误判成 combat。反过来，Qwen/MiMo/Hy4 的 combat 100%，但 Kimi/GLM/DS 只有 56–75%。
- **LOL 的 champ_select** 是 Kimi 失分重灾区（73.3%），GLM 是唯一 100%；LOLM 全部 42 帧 Kimi 84/84 全对（含 ARAM 选人），Qwen LOLM 为 83.3%。
- **loading**：MiMo 100% 最好；Qwen/GLM/DS-base 50–62.5%；Kimi/GPT 两档 87.5%。

---

## 3. 按端与按端选型

| 端 | 第一 | 第二 | 第三 | 观察 |
|---|---|---|---|---|
| LoL 34 帧 | **Hy4 85.3%** | Qwen3.8 83.8% | Kimi / GLM 79.4% | Hy4 是 LoL 专精但其它端崩；GPT-6 76.5%、GPT-5.6 79.4% |
| LOLM 42 帧 | **Kimi 100%** | MiMo 97.6% | GLM / GPT-6 90.5% | Kimi 84/84 全对；Qwen/DS 仅 83.3% |
| 王者 30 帧 | **Kimi 96.7%** | Qwen / DS 两档 93.3% | GLM / GPT-6 90.0% | Hy4 63.3% 明显不适配 |
| JCC PC 21 帧 | **MiMo / Qwen 95.2%** | Kimi 88.1% | GLM / GPT-6 85.7% | DS 两档 78.6%；DS-fast combat 弱 |
| JCC App 20 帧 | **Kimi 87.5%** | GLM / Qwen 85.0% | DS 两档 82.5% | GPT-6 72.5%、GPT-5.6 70%；Hy4/MiniMax 70% |

**结论**：没有一个模型在所有端都第一；**Kimi 是唯一拿到 3 个端第一（LOLM/王者/JCCA）的模型**，但 LoL 只排中游（79.4%）。如果产品只跑某一端，按端选比看总榜更值钱。

---

## 4. GPT-Luna 专题：为什么不是“更强”

| 指标 | gpt-6-luna | gpt-5.6-luna | 参照：Kimi | 参照：Qwen3.8 |
|---|---:|---:|---:|---:|
| 总准确率 | 84.0% | 78.2% | **91.2%** | 87.4% |
| 五端宏平均 | 83.0% | 77.5% | **90.3%** | 88.1% |
| 五端排名 | 第 5 | 第 9 | 第 1 | 第 2 |
| 宏平均排名 | 第 7 | 第 9 | 第 1 | 第 2 |
| p50 / p90 / p95 | 1121 / 1464 / 1672ms | 1163 / 1442 / 1623ms | 1859 / 2674 / 2864ms | 2273 / 3017 / 3497ms |
| 每千张 | $0.1374 | $0.2808 | $0.3449 | $0.1723 |
| dead | 42.9% | 35.7% | **57.1%** | 14.3% |
| carousel | 0.0% | 0.0% | **75.0%** | 37.5% |
| laning | 67.7% | 64.7% | 100.0% | 100.0% |
| preparation | 55.6% | 27.8% | 77.8% | 83.3% |
| 高置信错答（≥0.9） | 31 | 61 | 19 | 33 |
| ECE5 | 0.127 | 0.193 | 0.048 | 0.084 |

- **GPT-6 Luna 优于 GPT-5.6 Luna**：总准确 +5.8pt、宏平均 +5.5pt、价格更低（$0.1374 vs $0.2808）、高置信错答更少（31 vs 61）。如果只选一个 Luna，应选 **gpt-6-luna**；GPT-5.6 本轮不推荐。
- GPT-6 的强项：loading 87.5%、teamfight 100%、dead 42.9%（flash 中游偏上）、augment/lobby/ready/shop 100%；强项集中在“画面事件明确”的状态。
- GPT-6 的短板：**laning 只有 67.7%**（11 次把 laning 判成 teamfight）、**preparation 55.6%**（8 次判 combat）、**carousel 0%**（8 次全判 combat）、JCC App 72.5%。它像“事件识别器”而不是稳定的对局阶段理解器。
- 与 flash 比：GPT-6 比 Kimi 低 7.2pt、比 Qwen/MiMo 低 3.4pt；与 GLM 相比慢 253ms、便宜 $0.054/千张但低 2.4pt。**没有证据支持为了“游戏理解”用 GPT-Luna 替代最好的 flash 模型**；它可作为独立对照/评审模型，或用于 loading/teamfight 的辅助信号。
- `gpt-6-luna-decision` 仍返回 **HTTP 403 RegionError: This model is not available in your country**，未纳入；`glm-5.3-fast` 为纯文本模型（且不是 flash），`kimi-k3.1-pro-fast` 不是 flash，均未纳入。`qwen3.7-flash` 在 OpenCode Go 无此 ID。

---

## 5. 各模型画像与推荐

- **Kimi K3.2 Flash（首选质量）**：91.2% / 90.3%；LOLM 100%、王者 96.7%、JCCA 87.5%。失分：LOL 79.4%、champ_select 73.3%、carousel 75%、dead 57.1%。p50 1.86s、$0.3449/千张（flash 中第二贵）。适合“质量优先、可接受 2s 延迟”的场景；建议与 GLM 按端/场景混合。
- **GLM-5.3 Flash（首选速度/成本平衡）**：86.4% / 86.1%；p50 868ms、p95 1616ms；$0.1914/千张；champ_select 100%、laning 100%、preparation 88.9%；但 dead 0%、carousel 25%、combat 75%。如果产品需要低延迟在线判断，这是最均衡的 flash；不适合独立承担 dead/carousel。
- **MiMo-V2.6 Flash（质量型 runner-up）**：87.4% / 86.8%；LOLM 97.6%、JCC 95.2%、loading 100%、combat 100%；dead 0%、carousel 25%、champ_select 80%；p50 2.3s、$0.16/千张。适合 LOLM/JCC 场景；对 dead 无能力。
- **Qwen3.8 Flash（稳健基线）**：87.4% / 88.1%，与 R3 DashScope 基本一致；combat 100%、JCC 95.2%、teamfight 97.5%；dead 14.3%、loading 62.5%、carousel 37.5%。切到 OpenCode Go 后 p50 从 R3 的 778ms 升至 2273ms，$0.1308→$0.1723/千张；**质量没变，延迟/成本变差**。
- **GPT-6 Luna（对照）**：84.0% / 83.0%；p50 1121ms、$0.1374；事件明确的状态强，阶段边界弱。适合作为独立评审/辅助，不是主选。
- **DeepSeek V4.1 Flash / Fast**：83.3% / 83.7%；DS-fast 最快 735ms 但最贵 $0.3859、combat 56.2%、carousel 0%；DS-base 更慢（1309ms）且 loading 50%。本轮不再推荐承担状态理解主模型；如已在线上，需用规则/其他模型补 dead/carousel/combat。
- **MiniMax M3.1 Flash**：79.6%；274/294 次仍带 reasoning_content、平均输出 94.9 tokens、p95 5706ms、两轮一致率 117/147 最低；不推荐低延迟在线。
- **GPT-5.6 Luna**：78.2%；preparation 27.8%、laning 64.7%、carousel 0%；高置信错答 61、ECE 0.193；不推荐。
- **Hy4 Flash**：73.1%；最便宜（$0.0849/千张）、LoL 第一（85.3%），但王者 63.3%、LOLM 66.7%、champ_select 26.7%、dead 0%、carousel 0%、ECE 0.225；只适合 LoL 专项/极低成本试验，不能作为通用模型。

---

## 6. 难样本与典型错法

**跨 10 模型 × 2 轮 = 20 次/图；最难的 16 张：**

| 图 | 端 | 标注 | 10 模型 20 次中 | 主要预测 |
|---|---|---|---:|---|
| `jcca_carousel_03` | App | carousel | 0/20 | combat×14、preparation×6 |
| `wz_f130` | 王者 | dead | 0/20 | laning×9、ended×8、shop×3 |
| `wz_f129` | 王者 | dead | 2/20 | teamfight×12、laning×6、dead×2 |
| `lol_dd02` | LoL | dead | 3/20 | laning×7、shop×5、dead×3、teamfight×3 |
| `jcca_carousel_01` | App | carousel | 4/20 | combat×15、carousel×4 |
| `jcca_carousel_02` | App | carousel | 4/20 | combat×15、carousel×4 |
| `jcca_prep_02` | App | preparation | 4/20 | combat×14、preparation×4 |
| `lol_cs02` | LoL | champ_select | 4/20 | loading×12、champ_select×4、lobby×4 |
| `lol_dd03` | LoL | dead | 4/20 | teamfight×9、laning×7、dead×4 |
| `jcc_s14` | JCC PC | carousel | 6/20 | combat×10、carousel×6、preparation×4 |
| `lol_dd01` | LoL | dead | 7/20 | laning×13、dead×7 |
| `lolm_e410` | LOLM | dead | 7/20 | laning×12、dead×7、teamfight×1 |
| `lol_ld01` | LoL | loading | 8/20 | unknown×9、loading×8、laning×3 |
| `lol_cs03` | LoL | champ_select | 9/20 | champ_select×9、loading×8、ready×2 |
| `jcc_s28` | JCC PC | preparation | 10/20 | preparation×10、combat×10 |
| `lol_cs01` | LoL | champ_select | 10/20 | champ_select×10、loading×10 |

**典型混淆（按模型）**

- **Kimi**：champ_select→loading 8 次（LOL ARAM 选人）、preparation↔combat 8 次、dead→laning 4 次、carousel→combat 2 次；LOL 是主要失分端（27/34）。
- **Qwen3.8**：dead→laning 7 次、champ_select→ready 6 次、carousel→combat 4 次、loading→champ_select 4 次、preparation→combat 3 次、dead→teamfight 3 次。
- **MiMo**：dead→laning 7 次、carousel→combat 6 次、champ_select→loading 6 次、laning→teamfight 5 次、dead→shop 4 次、preparation→combat 4 次。
- **GLM**：dead→laning 8 次、loading→champ_select 6 次、carousel→combat 4 次、combat→preparation 4 次、teamfight→laning 4 次。
- **GPT-6 Luna**：laning→teamfight 11 次、carousel→combat 8 次、champ_select→loading 8 次、preparation→combat 8 次、dead→laning/teamfight 8 次。
- **GPT-5.6 Luna**：preparation→combat 13 次、laning→teamfight 12 次、carousel→combat 8 次、champ_select→loading 8 次、champ_select→augment 6 次。
- **Hy4**：champ_select→ready 20 次（几乎把 LOLM/王者选人当 ready）、preparation→combat 11 次、carousel→combat 8 次、dead→laning 8 次。
- **DS-fast**：teamfight→laning 8 次、champ_select→lobby 8 次、combat→preparation 7 次、dead→laning 7 次；DS-base 类似但更偏 teamfight→laning。
- **MiniMax**：dead→laning 7 次、laning→teamfight 6 次、carousel→combat 5 次、preparation→combat 5 次、dead→teamfight 5 次；两轮一致率最低（117/147）。

**关于标签**：本轮沿用 R3 已人工复核的标签；没有重新审计。`jcca_carousel_03`（0/20）、`wz_f130`（0/20）等与 R3 的已知边界帧一致，属于真实难点，但 20 次里全错也提示应做人工抽检/规则兜底，而不是继续堆模型。

### 6.1 之前做过什么：提示词优化 vs 图片区域裁剪

**提示词优化：做过，而且有效；但 R4 没有继续加。**

- R1 在同一批 4 张 dead 帧上做单轮探针：加入“先检查返回于 N 秒 / 复活倒计时；即使有击杀/推塔/团灭横幅也选 dead”后，qwen3.8 5/8→4/4、DS-base 6/8→4/4、DS-fast 6/8→4/4；qwen3.7 仍 2/8→1/4。loading 单帧加入“暗色/蓝色原画、无完整 HUD、无英雄卡/强化/商店/倒计时”后，四个 chat 模型从全错变为全对（1/1）。
- R2 在 5 张 dead 帧（LoL dd01–dd04 + 王者）上做单轮对照：原提示 5 模型共 6/20，加入清单后 17/20（LoL 15/16、王者 2/4）；分模型 q3.7 1/5→4/5、q3.8 2/5→3/5、DS-base 1/5→5/5、DS-fast 2/5→5/5。
- R3 把“dead/shop 优先”“JCC 先备战/战斗/选秀”等判定顺序写进常规 prompt，并加入三端各自的标签定义与 App 特征。**R4 原样沿用 R3 prompt，没有再叠加 dead 清单**；因此本轮 dead 仍低（最高 Kimi 57.1%）并不等于“提示词无效”，而是 R4 刻意保持与 R3 可比、未引入新提示。
- 这些探针都是同一批失败帧上的探索性实验（n=4/5/1，无留出集），只能说明方向，不能当作泛化准确率；正式上线应把清单 + 规则/OCR 一起做，并在独立集上复核。

**图片区域按需裁剪：生产链路有，评测没有做。**

- 移动端 `QwenMmVisionClient` 已支持 `source_rects` / `slot_rois`，对局内按需裁小地图、KDA、TFT 状态、阵亡等区域；`MinimapAnalyzer` 也会从全帧构建 `source_rects`；后端 `/vision/analyze` 把 `crop_geometry` 带入提示。这是产品里的“按需 ROI”，不是本轮评测。
- **R1/R2/R3/R4 评测全部使用 512px 宽整帧脱敏图，没有做 ROI 裁剪对照，也没有“裁剪 vs 全图”的 A/B。** 因此本轮无法回答“裁剪能救回多少 dead / carousel / ARAM 选人”；同样，R3/R4 的 dead 低分不能归因于裁剪缺失。
- 下一轮最值得补的对照：**全图 vs 区域裁剪 × 常规提示 vs dead/选秀清单**（同一批帧、同一模型、2 轮；ROI 至少覆盖：死亡倒计时/回放区、选秀圆台、商店/备战面板、ARAM 选人英雄卡）。预期 dead 与 carousel 的提升空间最大。

---

## 7. 置信度、稳定性、速度与成本

### 7.1 置信度与两轮一致性

| 模型 | 平均 conf | 错答平均 conf | ≥0.9 且错 | ECE5 | 两轮一致/147 | 两轮全对 | 一错一对 | 两轮全错 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Kimi | 0.958 | 0.877 | 19 | 0.048 | 142 | 133 | 2 | 12 |
| Qwen3.8 | 0.951 | 0.936 | 33 | 0.084 | 137 | 124 | 9 | 14 |
| MiMo | 0.925 | 0.894 | 22 | 0.051 | 145 | 128 | 1 | 18 |
| GLM | 0.837 | 0.736 | **8** | **0.030** | 143 | 126 | 2 | 19 |
| GPT-6 Luna | 0.967 | 0.922 | 31 | 0.127 | 142 | 121 | 5 | 21 |
| DS-fast | 0.892 | 0.785 | 8 | 0.079 | 139 | 120 | 6 | 21 |
| DS-base | 0.889 | 0.794 | 9 | 0.060 | 136 | 118 | 9 | 20 |
| MiniMax | 0.906 | 0.828 | 25 | 0.110 | **117** | 106 | 22 | 19 |
| GPT-5.6 Luna | 0.976 | 0.954 | **61** | 0.193 | 137 | 111 | 8 | 28 |
| Hy4 | 0.943 | 0.925 | **69** | **0.225** | 146 | 107 | 1 | **39** |

- **GLM 最诚实**：平均 conf 只有 0.837，错答 0.736，8 次高置信错误，ECE 0.030；代价是置信低时可能被误判为“不确定”，但校准最好。
- **Kimi/MiMo** 置信较高且错误置信较低（0.877/0.894），校准可接受。
- **GPT-5.6 与 Hy4 最危险**：错答平均 0.954/0.925，≥0.9 错答 61/69 次；Hy4 还“稳定地错”（146/147 两轮一致，39 帧两轮全错）。
- **MiniMax 最不稳定**：两轮一致 117/147、22 帧一错一对。
- 和 R3 一样：**不要把 confidence 当自动放行阈值**；应结合规则/多帧/多模型/低置信升级。

### 7.2 速度与成本（并发负载下）

| 模型 | p50 | p90 | p95 | mean | max | 每千张（2轮） | 单次正确成本 | 平均 in/out tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Kimi | 1859ms | 2674ms | 2864ms | 1932ms | 6480ms | $0.3449 | $0.000189 | 487.8 / 21.8 |
| Qwen3.8 | 2273ms | 3017ms | 3497ms | 2418ms | 6762ms | $0.1723 | $0.000099 | 529.6 / 14.3 |
| MiMo | 2300ms | 3199ms | 3709ms | 2535ms | 15438ms | $0.1600 | $0.000092 | 544.6 / 13.5 |
| GLM | 868ms | 1446ms | 1616ms | 967ms | 2558ms | $0.1914 | $0.000111 | 595.5 / 12.8 |
| GPT-6 Luna | 1121ms | 1464ms | 1672ms | 1201ms | 3479ms | $0.1374 | $0.000082 | 609.4 / 15.5 |
| DS-fast | 735ms | 936ms | 1062ms | 790ms | 5845ms | $0.3859 | $0.000231 | 592.0 / 12.8 |
| DS-base | 1309ms | 1554ms | 1678ms | 1339ms | 2167ms | $0.1930 | $0.000116 | 592.0 / 12.8 |
| MiniMax | 2571ms | 4376ms | 5706ms | 2838ms | 14534ms | $0.3350 | $0.000210 | 737.0 / 94.9 |
| GPT-5.6 Luna | 1163ms | 1442ms | 1623ms | 1215ms | 2429ms | $0.2808 | $0.000179 | 609.4 / 15.4 |
| Hy4 | 2450ms | 3531ms | 3982ms | 2601ms | 6407ms | $0.0849 | $0.000058 | 551.1 / 13.8 |

- **成本口径**：OpenCode Go 列表价 × token 用量；每千张=2 轮调用；不含缓存折扣。DeepSeek 工作日高峰倍率当前时段未触发。
- **分位口径**：p50 = 中位数（一半调用快于该值）；p90 = 90% 调用快于该值；p95 = 95% 调用快于该值。三者均基于 HTTP 200 调用，是 10 模型并发、模型内串行负载下的墙钟值，不是单请求隔离延迟。**p90 比 p95 更贴近“日常尾部”，p95 更接近极端长尾**；本报告两者都保留。
- **最便宜**：Hy4 $0.0849；其次 GPT-6 $0.1374、MiMo $0.1600、Qwen $0.1723、GLM $0.1914。**最贵**：DS-fast $0.3859、Kimi $0.3449、MiniMax $0.3350。
- **性价比（每正确成本）**：Hy4 $0.000058（但准确率仅 73.1%）；GPT-6 $0.000082；MiMo $0.000092；Qwen $0.000099；GLM $0.000111；Kimi $0.000189。
- **延迟**：准确率 ≥86% 的第一梯队里 GLM 最快（868/1616ms）；绝对最快是 DS-fast（735ms）但准确率 83.7%、成本最高；Kimi 1.86s；Qwen/MiMo 2.3s；MiniMax p95 5.7s（reasoning 未关干净）且有 15.4s 长尾。

### 7.3 推理开关配置（本轮实际请求）

| 模型 | temperature | 推理控制 | 说明 |
|---|---:|---|---|
| DeepSeek 两档、GLM、Qwen3.8、MiMo | 0.0 | `thinking: {"type":"disabled"}`；MiMo 另加 `reasoning_effort:"none"` | 关闭思考；MiMo 若只关 thinking 会偶发 8–15s 隐藏推理 |
| Hy4、GPT-6 Luna、GPT-5.6 Luna | 0.0 | `reasoning_effort:"none"` | GPT 不接受 `thinking` 字段；Hy4 只接受 `none/high`，默认 high 会耗尽 512 tokens 无正文 |
| Kimi K3.2 Flash | **0.6** | `reasoning_effort:"none"` | 只允许 0.6（0 会 400）；无 thinking 开关；两轮一致 142/147 |
| MiniMax M3.1 Flash | 0.0 | `thinking: {"type":"disabled"}` | 仍 274/294 次返回 reasoning_content，p95 5.7s；未完全关掉 |

所有模型 `max_tokens=512`、`stream=false`、单图 512px 宽 JPEG。`gpt-6-luna-decision` 403 RegionError；`glm-5.3-fast` 纯文本；`kimi-k3.1-pro-fast` 非 flash。

---

## 8. 对产品的建议

**与 R3 同模型对照（仅参考；R4 协议不同）**：

| 模型 | R3（DashScope/Go，max_tokens 120） | R4（Go，max_tokens 512） | Δ |
|---|---:|---:|---:|
| qwen3.8-flash | 87.4% / 88.1% | 87.4% / 88.1% | 0.0 / +0.05pt（基本不变） |
| deepseek-v4.1-flash | 86.4% / 86.5% | 83.3% / 83.1% | −3.1 / −3.4pt |
| deepseek-v4.1-flash-fast | 84.0% / 83.7% | 83.7% / 83.3% | −0.3 / −0.4pt |
| qwen3.7-flash | 85.7% / 85.7% | 未跑（Go 无此模型） | — |

1. **不要再用“单一 VLM 总分第一”直接决定线上模型**：按端/按场景选。Kimi 是总榜第一，但 LoL 只排中游；GLM 是最佳低延迟均衡；MiMo 在 LOLM/JCC 强；Qwen 在 combat/JCC 强。
2. **主推候选**：
   - 质量优先：**Kimi K3.2 Flash**（91.2%/90.3%）；或 Kimi + GLM 路由（Kimi 处理 LOLM/王者/JCCA，GLM 处理低延迟场景）。
   - 延迟/成本优先：**GLM-5.3 Flash**（86.4%，p50 868ms，$0.1914/千张）；GPT-6 也可作低成本对照，但准确率 84.0% 且阶段边界弱。
   - LOLM/JCC 专项：**MiMo**（LOLM 97.6%、JCC 95.2%）或 **Kimi**（LOLM 100%）；JCC 也可继续 Qwen（95.2%）。
   - Qwen3.8 作为既有基线保留；Go 侧延迟/成本变差，但质量未掉。
3. **dead/carousel/preparation 不要裸判**：所有模型 dead 最高 57.1%、carousel 最高 75%、preparation 最低 27.8%。必须加确定性规则/OCR（复活倒计时、死亡回放、灰屏；选秀圆台/“轮到你了”；商店/备战 UI），或专用 gate/多帧投票。
4. **LOL 选人（ARAM）与 loading**：champ_select 的 LOLM/王者样本多数模型不错，但 LoL ARAM 选人仍差（Kimi 73.3%、Qwen 70%、GPT-6 73.3%）；loading 只有 MiMo 100%。这两类值得单独规则或专用模型。
5. **confidence 只作信号**：尤其 GPT-5.6/Hy4 的高置信错答；上线监控应看分状态错误率、两轮一致率、错题分布，而不是平均置信。
6. **不要把 GPT-Luna 当成升级替代**：GPT-6 84.0%（第 5）低于 Kimi/Qwen/MiMo/GLM；GPT-5.6 78.2%（第 9）且有 61 次高置信错误。它更适合当独立评审/对照，或 loading/teamfight 的补充信号。
7. **建议的下一步**：对 dead/carousel/ARAM 选人做专项规则/数据补采；对 Kimi 的 LOL 79.4% 做错误归因；如需“策略建议/游戏理解”更完整评估，另建 rubric + 人工/裁判双评，不要用本轮状态准确率替代。

---

## 9. 交付物与复现

目录：`deliverables/flash-luna-game-understanding-eval-2026-12-25/`

| 文件 | 说明 |
|---|---|
| `REPORT.md` | 本报告 |
| `site/index.html` | 对外发布版静态看板：总榜、状态热力、Pareto 效率图、GPT-Luna 专题、难样本、**147 张逐图 × 10 模型 Case Study**（筛选/搜索/聚焦模型/翻页/放大/分享链接）；直接打开即可，无需服务器 |
| `site/Round4-Report.pdf` | 自动导出的 9 页打印版（含主报告图表；完整交互 Case Study 请用 HTML 版） |
| `round4-summary.json` | 全部汇总：总体、按端、按状态、置信度、成本、混淆、难图、R3 参考 |
| `round4-dataset-manifest.json` | R3 复核后的 147 帧 manifest（本轮实际使用） |
| `raw/round4_results.json` | 2950 条原始记录（含 warmup、每次请求的配置、耗时、tokens、原始 content、解析结果） |
| `raw/round4-eval.log` | 全量运行日志（warmup、进度、耗时） |
| `raw/model-catalog.json` | 2026-12-25 抓取的 OpenCode Go 42 模型目录（含 modalities/capabilities/pricing） |
| `raw/r3-reference-summary.json` | R3 参考 summary（仅对照） |
| `source/r4_models.py` / `r4_eval.py` / `r4_analyze.py` | 本轮模型配置、评测脚本、分析脚本 |
| `source/round3_eval.py` / `eval_models.py` | 沿用的 R3 prompt/解析代码 |
| `source/build_round4_site.py` / `site.css` / `site.js` | 看板与 Case Study 生成脚本、样式、交互 |
| `site/images/r3_*.jpg` | 147 张 512px 宽脱敏截图（55 张 512×288、92 张 512×230） |

复现命令（生产机）：

```bash
python3 /tmp/jev-eval/round4/r4_eval.py --passes 2 --threads 10 \
  --out /tmp/jev-eval/round4_flash_luna/results.json
python3 /tmp/jev-eval/round4/r4_analyze.py \
  --results /tmp/jev-eval/round4_flash_luna/results.json \
  --manifest /tmp/jev-eval/round4_flash_luna/manifest.json \
  --r3 /tmp/jev-eval/round3_summary.json \
  --out /tmp/jev-eval/round4_flash_luna/summary.json
```

---

## 10. 局限（必读）

- **状态理解 ≠ 完整游戏理解**：本轮只测单帧状态分类；不测策略建议质量、英雄/装备/强化识别、HUD 数值、长对话、工具使用。`gpt-6-luna` 等模型在策略建议/长上下文上可能有不同表现，不能由本轮直接推断。
- **样本量**：147 帧/294 次/模型；carousel 只有 4 帧（8 次）、dead 7 帧（14 次）、shop 5 帧（10 次）、loading 8 帧（16 次）；这些格的 1 次错误就是 12.5pt/7.1pt，**小格排名不要过度解读**。
- **单标签**：每帧只有一个主状态标签；`preparation`/`combat`、`champ_select`/`loading`、`laning`/`teamfight` 的边界本身有主观性；R3 标签只做过一次定向复核，本轮未重新审计。`jcca_prep_02`、`jcc_s25` 等边界帧仍是争议样本。
- **协议差异**：R4 `max_tokens=512`（R3=120）；Kimi temperature=0.6；Qwen3.8 由 DashScope 换 Go；推理控制按模型不同。R4 与 R3 的同模型差值不能当作模型退化；R4 内部 10 模型之间的比较是同一协议下的。
- **成本是列表价估算**：按 OpenCode Go 2026-12-25 价格与 token 用量计算；不含缓存/折扣/失败重试的额外成本；DeepSeek 高峰倍率当前未触发。实际账单可能不同。
- **延迟是并发负载下的墙钟值**：10 个模型同时跑、模型内串行；不是单请求隔离延迟；适合相对比较，不适合 SLA 承诺。个别 p95 受 provider 长尾影响（MiMo max 15.4s、MiniMax 14.5s）。
- **模型版本/可用性会变**：OpenCode Go 目录与模型行为可能更新；`gpt-6-luna-decision` 当前 403；`qwen3.7-flash` 不存在；`glm-5.3-fast` 文本模型。结论基于 2026-12-25 21:31–21:58 这一时段。
- **隐私**：图片为 R3 的 512px 宽脱敏版；评估只读取已有脱敏图，不抓取新用户数据；`raw/round4_results.json` 含模型原始输出文本，无图片内新隐私。
