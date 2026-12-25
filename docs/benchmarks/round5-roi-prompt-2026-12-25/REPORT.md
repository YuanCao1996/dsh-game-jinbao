# Round 5 · 提示词清单 & ROI 裁剪 A/B（补充实验）

2026-12-25 23:37–23:55 CST。**这是 Round 4 之后的聚焦补充实验**：R4 发现 dead / carousel / preparation / champ_select 仍是硬伤，且此前从未做过 ROI 裁剪对照。本轮在 **同一批 147 帧、同一批 5 个代表模型、同样的 R4 请求配置** 上做两步 A/B：

1. **Prompt checklist（全量 147 帧）**：R4 baseline → R3 prompt + 状态判定清单。测“只改提示词”能救回多少。
2. **ROI crop + checklist（35 帧硬状态子集）**：full-frame + checklist → ROI 裁剪 + checklist。测“按状态裁剪放大”能否再救回一截。

> 这是探索性实验：checklist 是在看过 R4 错误后写的，仍在同一批 147 帧上验证，**没有留出集**；ROI 子集 35 帧、5 个模型、2 轮。所有数字只说明方向，不是泛化准确率。

## 0. 先看结论

- **提示词清单有效，但不是免费午餐**：5 模型 pooled 准确率 **87.3% → 88.2%（+0.95pt）**，宏平均 **86.9% → 87.9%（+1.04pt）**；**dead 22.9% → 31.4%（+8.6pt）**、loading +2.5、laning +2.4、combat +2.5、carousel +2.5。Kimi **+1.7pt**（91.2→92.9）、Qwen +1.0（87.4→88.4）、**GPT-6 Luna +3.4pt**（84.0→87.4）；但 GLM −1.0、MiMo −0.3，且 **ended 95.5% → 90.9%（−4.5pt）**。输入 tokens +27–35%，每千张成本约 **+30–35%**。
- **ROI 裁剪 v1 整体不成立**：35 帧子集上，full+checklist **64.9%**（227/350）→ ROI+checklist **61.1%**（214/350），**−3.7pt**；比 R4 baseline 62.0% 还低 0.9pt。仅 **Kimi 74.3→80.0（+5.7pt）**、**GLM 68.6→72.9（+4.3pt）** 受益；Qwen −8.6、MiMo −8.6、GPT-6 −11.4。**不能直接拿“局部裁剪”替换全图。**
- **ROI 不是没用，而是“怎么用”还没对**：单帧 wins 如 `jcc_s28` preparation 4→10、`lolm_e410` dead 3→6、`jcc_s41/s10` prep 9→10、`lolm_e276` champ_select 8→10；但 `lol_dd02` dead 4→0、`jcca_prep_03` 6→3、`lol_cs04` 6→3、`jcc_s14` 8→6。裁剪把整屏上下文/部分 HUD 去掉了，Qwen/MiMo/GPT-6 明显掉分；Kimi/GLM 更依赖局部 UI 线索。
- **下一步（R5.1）**：① 补 `ended` 规则（ended 被清单带去 loading/champ_select/lobby 的 7 次回归）；② ROI 改为 **“全图 + ROI 放大 inset”** 或 **只对 dead 计时器/计分板做 ROI**，而不是用局部图替换全图；③ 在留出帧/新帧上复核；④ prompt checklist 按模型启用（GPT-6/Kimi/Qwen 受益，GLM/MiMo 暂不启用）。
- **生产建议不变**：R4 baseline 仍是主线；prompt checklist 可先作为 A/B 候选；**ROI v1 不进入生产**。

## 1. 设计与执行

| 项 | 内容 |
|---|---|
| 数据 | R3 147 帧（沿用 R4 复核标签）；ROI 子集 35 帧 = dead 7 + carousel 4 + preparation 9 + champ_select 15 |
| 模型 | Kimi K3.2 Flash、Qwen3.8 Flash、GLM-5.3 Flash、MiMo V2.6 Flash、GPT-6 Luna（R4 前四 + GPT-6） |
| 请求配置 | 与 R4 完全相同（`max_tokens=512`、Kimi temp 0.6、其余 0；推理开关同 R4） |
| 轮次 | 2 轮；每模型 294 次（full）/ 70 次（ROI）；warmup 各 1 次不计分 |
| full_checklist | 147 帧 × 5 模型 × 2 轮 = **1,470 次计分**；R3 prompt + checklist |
| roi_checklist | 35 帧 × 5 模型 × 2 轮 = **350 次计分**；ROI 裁剪图 + 同一 checklist + ROI 说明 |
| 有效调用 | full 1,470 / 1,470；ROI 350 / 350；**0 无效 JSON、0 HTTP 错误** |
| 基线 | R4 同 5 模型、同帧、同协议结果（全量 1,470；ROI 子集 350） |

**A/B 口径**：R4 baseline → full+checklist 的差值 = **提示词效应**；full+checklist 子集 → ROI+checklist 的差值 = **裁剪效应（在已有 checklist 的前提下）**。本轮没有做“ROI + 原始 prompt”的单独对照。

## 2. Prompt checklist：全量结果

### 2.1 每模型

| 模型 | R4 准确率 | +checklist | Δ | 宏平均 R4 → +checklist | p50 R4 → +checklist | 每千张 R4 → +checklist |
|---|---:|---:|---:|---:|---:|---:|
| **Kimi K3.2 Flash** | 91.2% | **92.9%** | **+1.7** | 90.3 → 92.0 | 1859 → 1906ms | $0.3449 → $0.4502 |
| Qwen3.8 Flash | 87.4% | **88.4%** | **+1.0** | 88.1 → 88.8 | 2273 → 2321ms | $0.1723 → $0.2314 |
| GLM-5.3 Flash | 86.4% | 85.4% | −1.0 | 86.1 → 85.6 | 868 → 893ms | $0.1914 → $0.2502 |
| MiMo V2.6 Flash | 87.4% | 87.1% | −0.3 | 86.8 → 87.2 | 2300 → 2156ms | $0.1600 → $0.2168 |
| **GPT-6 Luna** | 84.0% | **87.4%** | **+3.4** | 83.0 → 86.1 | 1121 → 1126ms | $0.1374 → $0.1813 |
| **5 模型 pooled** | **87.3%**（1283/1470） | **88.2%**（1297/1470） | **+0.95** | 86.9 → 87.9 | — | +30–35% |

- **GPT-6 Luna 是最大受益者（+3.4pt）**：laning 67.6→85.3、loading 87.5→100、dead 42.9→50、carousel 0→25；说明 R4 的 GPT-6 有很多是“提示缺失”而不是“看不见”。
- **Kimi 继续第一（92.9%）**：dead 57.1→71.4、loading 87.5→100、combat 75→81.2；但 carousel 仍 75、preparation 仍 77.8。
- **GLM 是唯一明显回退（−1.0pt）**：ended 95.5→77.3、carousel 25→0、laning 100→97.1；checklist 对它不划算。
- **MiMo 基本持平（−0.3pt）**：prep 77.8→88.9，但 loading 100→75；dead 仍 0。

### 2.2 状态 pooled

| 状态 | 调用数 | R4 | +checklist | Δ |
|---|---:|---:|---:|---:|
| dead | 70 | 22.9% | **31.4%** | **+8.6pt** |
| loading | 80 | 80.0% | 82.5% | +2.5pt |
| laning | 170 | 90.6% | 92.9% | +2.4pt |
| combat | 80 | 88.8% | 91.2% | +2.5pt |
| carousel | 40 | 32.5% | 35.0% | +2.5pt |
| champ_select | 150 | 79.3% | 80.7% | +1.3pt |
| preparation | 90 | 76.7% | 77.8% | +1.1pt |
| augment | 200 | 99.0% | 99.5% | +0.5pt |
| lobby / ready / shop / teamfight | — | 100 / 99.1 / 100 / 97.5 | 100 / 99.1 / 100 / 97.5 | 0 |
| **ended** | 110 | **95.5%** | **90.9%** | **−4.5pt** |

**ended 回归是 checklist 的主要副作用**（7 次 R4 对→R5 错）：qwen `lolm_e239` ended→loading；GLM `lolm_e237`（两轮）、`lolm_e238`、`lolm_e718`、`wz_f165` ended→champ_select；GPT-6 `lolm_e238` ended→lobby。清单让模型把“结算/英雄展示/名次页”当成选人或加载。**R5.1 必须补一条 ended 规则**：结算/胜利失败/名次/数据面板/3D 英雄展示 → ended；不要因出现英雄阵容或缺少 HUD 判 champ_select/loading/lobby。

### 2.3 代价

- **输入 tokens +27–35%**（Kimi 488→663、Qwen 530→713、GLM 596→791、MiMo 545→747、GPT-6 609→829）；输出 tokens 基本不变（Qwen 14.3→18.8 除外）。
- **每千张成本 +30–35%**（见 2.1）；p50 延迟基本不变（+0–50ms）。
- 结论：**checklist 是“用钱买准确率”**；对 GPT-6 / Kimi / Qwen 划算，对 GLM / MiMo 不划算；需要按模型/按状态路由，而不是全局加。

## 3. ROI 裁剪：35 帧硬状态子集

### 3.1 裁剪定义

裁剪后统一 resize 到 **512px 宽**（小 UI 被放大）；按状态/端定义（归一化坐标 x1,y1,x2,y2）：

| 状态 | 端 | 裁剪区域 | 目的 |
|---|---|---|---|
| dead | LoL | (0.12, 0.56, 0.88, 1.00) | 底部中央复活倒计时 / HUD |
| dead | LOLM | (0.20, 0.00, 0.80, 0.34) | 顶部中央“查看死亡回放 27” |
| dead | 王者 | (0.18, 0.00, 0.82, 0.34) | 顶部复活倒计时 / 计分板表头 |
| carousel | JCC / JCCA | (0.08, 0.06, 0.92, 0.94) | 中央选秀台/圆环 |
| preparation | JCC / JCCA | (0.00, 0.42, 1.00, 1.00) | 棋盘 + 底部商店/经验/刷新 |
| champ_select | LoL / LOLM / 王者 | (0.00, 0.04, 1.00, 0.96) | 英雄卡/候选栏/英雄阵容 |

35 帧 = dead 7 + carousel 4 + preparation 9 + champ_select 15；完整裁剪清单见 `roi_manifest.json`，裁剪图见 `images_crop/`。

### 3.2 结果：整体不如全图 + checklist

| 条件（35 帧 × 5 模型 × 2 轮 = 350） | 正确 | 准确率 | 对比 |
|---|---:|---:|---:|
| R4 baseline（全图 + 原 prompt） | 217/350 | 62.0% | — |
| full + checklist | 227/350 | **64.9%** | +2.9 vs R4 |
| **ROI + checklist** | 214/350 | **61.1%** | **−3.7 vs full+checklist；−0.9 vs R4** |

**按模型（35 帧子集）**

| 模型 | R4 全图 | full+checklist | ROI+checklist | ROI vs full |
|---|---:|---:|---:|---:|
| **Kimi K3.2 Flash** | 71.4% | 74.3% | **80.0%** | **+5.7** |
| Qwen3.8 Flash | 58.6% | 64.3% | 55.7% | −8.6 |
| **GLM-5.3 Flash** | 68.6% | 68.6% | **72.9%** | **+4.3** |
| MiMo V2.6 Flash | 57.1% | 60.0% | 51.4% | −8.6 |
| GPT-6 Luna | 54.3% | 57.1% | 45.7% | −11.4 |

**按状态（pooled）**

| 状态 | n | R4 | full+checklist | ROI+checklist | ROI vs full |
|---|---:|---:|---:|---:|---:|
| dead | 70 | 22.9% | 31.4% | 28.6% | −2.9 |
| carousel | 40 | 32.5% | 35.0% | 30.0% | −5.0 |
| preparation | 90 | 76.7% | 77.8% | 76.7% | −1.1 |
| champ_select | 150 | 79.3% | 80.7% | 75.3% | −5.3 |

### 3.3 哪些图被 ROI 救了 / 被 ROI 害了（21 张变化）

**ROI 明显救回**

| 图 | 标注 | full 对 | ROI 对 | 变化 |
|---|---|---:|---:|---|
| `jcc_s28` | preparation | 4/10 | **10/10** | +6 |
| `lolm_e410` | dead | 3/10 | **6/10** | +3 |
| `jcc_s41` | preparation | 9/10 | **10/10** | +1 |
| `jcc_s10` | preparation | 9/10 | **10/10** | +1 |
| `lolm_e276` | champ_select | 8/10 | **10/10** | +2 |
| `lol_dd03` | dead | 2/10 | **4/10** | +2 |
| `jcca_carousel_03` | carousel | 0/10 | 2/10 | +2 |

**ROI 明显误伤**

| 图 | 标注 | full 对 | ROI 对 | 变化 |
|---|---|---:|---:|---|
| `lol_dd02` | dead | 4/10 | **0/10** | −4 |
| `jcca_prep_03` | preparation | 6/10 | 3/10 | −3 |
| `jcca_prep_01` | preparation | 8/10 | 5/10 | −3 |
| `lol_cs04` | champ_select | 6/10 | 3/10 | −3 |
| `lolm_e067` | champ_select | 8/10 | 6/10 | −2 |
| `jcca_carousel_01` | carousel | 4/10 | 2/10 | −2 |
| `jcc_s14` | carousel | 8/10 | 6/10 | −2 |
| `lolm_e064` | champ_select | 8/10 | 6/10 | −2 |
| `lolm_e278` | champ_select | 10/10 | 8/10 | −2 |
| `jcca_prep_02` | preparation | 4/10 | 2/10 | −2 |
| `lol_dd04` | dead | 6/10 | 4/10 | −2 |
| `wz_f129` | dead | 3/10 | 2/10 | −1 |

**解读**

- ROI 对 **Kimi / GLM** 有效：Kimi dead、prep、champ_select 都更稳；GLM prep 明显受益。它们对局部 UI 结构更敏感。
- ROI 对 **Qwen / MiMo / GPT-6** 明显有害：这三者依赖全图上下文（HUD、选人/加载边框、整屏色彩/布局）来判断；裁剪后 `champ_select` 被误判为 `loading/ended`，`dead` 被误判为 `laning/teamfight`，`preparation` 被误判为 `combat/carousel`。
- 典型失败：`lol_dd02` 的死亡回放/计分板在顶部，被裁掉；`lol_cs04` 裁后只剩英雄卡，丢了选人界面框架；`jcca_prep_03` 裁后棋盘/商店比例改变，被读成 combat。
- **结论**：ROI v1 的“局部图替换全图”策略不成立；**ROI 应作为全图的补充视图**（全图 + ROI inset / 双图），而不是替代。

## 4. 建议：R5.1 与生产

1. **Prompt checklist**：可进入 A/B 候选；按模型启用：**GPT-6 Luna（+3.4）> Kimi（+1.7）> Qwen（+1.0）**；GLM（−1.0）/ MiMo（−0.3）暂不启用。上线前先补 `ended` 规则并复测。
2. **补 ended 规则**：结算/胜利失败/名次/数据面板/3D 英雄展示 → ended；不要因英雄阵容/缺 HUD 判 champ_select/loading/lobby。目标把 ended 拉回 ≥95.5% 且不伤 dead。
3. **ROI v2**：先试 **全图 + ROI 放大 inset**（或两张图：全图 + ROI），ROI 只做 dead 计时器/计分板与 preparation 商店；不再用局部图替换全图。重点看 Kimi / GLM 的增益能否保留，同时不伤 Qwen/MiMo/GPT-6。
4. **留出验证**：checklist 是在 R4 错题上设计的，必须在**未参与设计的新帧**上复核；ROI 子集只有 35 帧，需扩样。
5. **生产**：继续 R4 baseline（Kimi 主选、GLM 低延迟）；ROI v1 不上线；checklist 只作为按模型 A/B 实验，注意 +30–35% 成本。
6. **成本控制**：checklist 输入 tokens +27–35%，每千张 +30–35%；对 GPT-6/Kimi 的增益是否值得，要按业务单价算；对 GLM/MiMo 不划算。

## 5. 文件

| 文件 | 说明 |
|---|---|
| `REPORT.md` | 本报告 |
| `round5-summary.json` | 汇总：全量/ROI 子集、每模型/每状态、ROI 案例变化 |
| `results_full_checklist.json` | 1,475 条（含 5 warmup）：147 帧 × 5 模型 × 2 轮 |
| `results_roi_checklist.json` | 355 条（含 5 warmup）：35 帧 × 5 模型 × 2 轮 |
| `roi_manifest.json` / `images_crop/` | 35 帧 ROI 裁剪清单与裁剪图 |
| `manifest.json` | 147 帧标签（R3 复核版） |
| `r5_eval.py` / `r5_analyze.py` / `make_crops.py` | 评测、分析、裁剪脚本 |
| `sheet_roi.jpg` | 35 张 ROI 裁剪缩略总览 |

## 6. 局限

- 同一批 147 帧既用于发现 R4 错题，也用于 R5 checklist 验证；**没有留出集**；checklist 有对这批错题过拟合的风险。
- 5 个代表模型（Kimi / Qwen / GLM / MiMo / GPT-6）；未覆盖 DS、MiniMax、Hy4、GPT-5.6。
- ROI 子集 35 帧、5 模型、2 轮；ROI 裁剪框是人工按状态/端定义的 v1；不同 crop 可能改变结论。
- 本轮只做“checklist 后再 ROI”的序贯比较；没有单独做“ROI + 原始 prompt”，因此无法完全分离“裁剪”与“裁剪×checklist 交互”的效应。
- 所有结果仍受 R3 标签口径与 512px 宽脱敏图限制；没有新标签审计。
- 延迟为并发负载下墙钟值，不是单路基线；成本为列表价估算。
