# 金宝 · 游戏理解评测 Round 6（状态理解 v2）

**2026-12-26 · 149 帧 · 5 个游戏端 · 14 种状态 · 10 个模型 · 2 轮 · 2,980 次计分调用**

> 本轮不是把 Round 4 的图换一批重发：图像从 512px 重度马赛克重制为 **1024px 高分辨率 + 轻量高斯模糊**；新增 **jungle（刷野/打野）** 并做了一轮标签审计；每个模型加入 **品牌 Logo**；公开完整 **提示词**；新增 **10 类场景可行性矩阵**，并跑通 **强化符文识别 118 例 × 5 模型** 的 pilot。
>
> 一句话结论：**Kimi K3.2 Flash 89.9% 仍第一；GPT-6 Luna 88.3% 与 DeepSeek V4.1 Flash 并列第 2；jungle 是新的短板，pooled 只有 48.6%。**

---

> **更正（2026-12-26 09:45）：** 首版 149 帧含 1 张重复帧 `lol_cs05`（与 `lol_cs02` 同源同哈希，均为 `shot-215504.jpg`）。Round 7 已移除重复帧并重算：**148 帧 / 2,960 次**，主口径见 [Round 7 报告](../round7-multi-scenario-2026-12-26/REPORT.md)。本页首版 149 帧的图表/数字保留为历史归档。

## 0. 一页结论

| 问题 | 答案 |
|---|---|
| 谁总准确率最高？ | **Kimi K3.2 Flash 89.9%**（268/298），五端宏平均 89.6% |
| 谁是第二？ | **GPT-6 Luna 88.3%** 与 **DeepSeek V4.1 Flash 88.3%** 并列；GPT-6 宏平均 88.1%，DS-base 87.3% |
| GPT-Luna 值得用吗？ | GPT-6 已进第一梯队（并列第 2），dead 100%、JCC 95.2%；GPT-5.6 第 9（82.9%），ECE 0.154、48 次高置信错答，不建议做主模型 |
| 新状态 jungle 怎么样？ | pooled **48.6%**（68/140）。Qwen3.8 最高 **71.4%**，MiniMax 64.3%，MiMo 最低 28.6%；LOLM 蓝 buff 帧 0/20 被多数模型判成 laning |
| 去马赛克/高清有用吗？ | 排除 4 张重标帧后的共同 141 帧：**9/10 模型提升**，平均 **+4.8pt**；GPT-6 +5.7pt、MiniMax +9.2pt、Hy4 +8.5pt；Qwen 持平。注意这是“图 + 提示词新增 jungle”的合并效果 |
| 哪些状态仍难？ | carousel 最高仅 Kimi 50%；jungle 48.6%；preparation 22.2%–88.9% 分裂；JCC App 整体偏弱 |
| 还能测什么？ | 见 §9 与 [SCENARIOS.md](SCENARIOS.md)：强化（已 pilot）、英雄/装备/HUD/模式（待补样本）、决策（rubric）、赛季/版本（需元数据） |
| 哪些没做？ | 无 LoL Summoner's Rift 野区样本；无决策建议裁判校准；无多帧/视频；未重训模型；未把 5 模型 augment pilot 外推成全模型排名 |

---

## 1. 这一轮改了什么

### 1.1 图像：1024px + 轻量模糊，不再重马赛克

- 145 张有原图的 R3 帧从 **1920×1080 / 3200×1440** 原图重新导出为 **1024px 宽**；旧 R4 展示图是 512px 宽、且对聊天、玩家列表、计分板等做了大块 `pixelate`。
- R6 只在原来涉及 PII 的区域做 **Gaussian blur（半径 11）**，不再使用块状马赛克；HUD、装备栏、英雄立绘、战场和商店细节保持清晰。英雄/聊天区的模糊边界按端定制，避免遮住状态判断所需 UI。
- 旧 R3 选人帧 `lol_cs03` / `lol_cs04` 的原图已丢失，只剩 512px 重马赛克版；R6 **移除这两张**，替换为 1 张高清 ARAM 选人帧 `lol_cs05`。
- 逐图 Case Study 里的图片、缩略图、放大图全部改为 1024px 版；R5 的旧 ROI crop 仍保留在 R5 归档中，不混入 R6。

### 1.2 模型 Logo：10 个模型不再只靠颜色区分

- 排行榜行、Case Study 的模型列、列表中的 10 个小图标、难样本、GPT-Luna 卡片、海报与 README 统一使用模型品牌标识。
- 使用公开品牌 SVG：Kimi、Qwen、DeepSeek、MiniMax、OpenAI、Xiaomi（MiMo）；GLM 与 Hy4 使用自绘字标（GLM / H4）。Logo 放在品牌色圆角徽章内，保持统一尺寸与对比度。
- 商标仅作模型识别/评测说明使用；品牌归属其各自权利人。Logo 文件在 `logos/`。

### 1.3 新增 jungle，并做了标签审计

- MOBA 标签加入 **`jungle`**：玩家在野区清理野怪或拿 buff（非对线补刀、非多人团战、非大型资源团）。
- 提示词优先级变为：`augment > shop > dead > ready > champ_select > loading > teamfight > jungle > laning`。
- 首轮（154 帧）跑完后做标签复核，发现并修正：
  - **剔除 5 张**：3 张 LoL 候选帧其实是团战/阵亡（`lol_jg01–03`），2 张王者河道帧语义不明确（`wz_f097` / `wz_f120`）；
  - **重标 4 张**：`wz_f124`、`wz_f148`、`lolm_e610`、`lolm_e544` 明确是红/蓝 buff 营地，从 `laning` 改为 `jungle`；
  - 最终 **149 帧**，其中 jungle **7 帧**：王者 3、LOLM 4。模型预测不变，按审计后标签重算正确性；首轮日志保留在 `raw/round6-eval.log`。
- **LoL PC 当前为 ARAM/海克斯大乱斗样本**（R3 notes 明确写 ARAM），没有经典 Summoner's Rift 野区；因此 LoL PC 的 jungle 标为 **N/A**，不硬造标签。要测 LoL SR 野区，需要另采 SR 对局。
- 各端覆盖与下一批缺口见 §4 与 `#coverage`。

### 1.4 提示词公开

- 看板新增 **Prompt transparency** 区块；`PROMPTS.md` 给出完整 system / MOBA / JCC / JCCA 提示词，以及 R5 checklist 与 ROI 前缀。
- R6 主表 **没有启用 R5 checklist**，只把 `jungle` 加进 MOBA prompt，以保持与 R4/R3 的可比性。R5 清单保留作后续 A/B 参考。
- 提示词中“部分文字/头像/聊天可能被马赛克遮挡”沿用 R3 措辞；R6 图像实际为轻量模糊。为保持提示词与 R4 的可比性未改这句话，特此说明。

### 1.5 多场景：先跑通“强化符文识别”pilot

- 新增 10 类场景矩阵：状态识别、强化符文、英雄、装备、游戏模式、HUD/场景读数、决策建议、聊天转写、赛季/版本、多帧/时序；逐项说明数据可得性、真值来源、评分方式与下一步。
- 已跑 **augment-recognition**：118 例 × 5 模型 × 1 轮；Qwen3.8 部分分 96.6% 最高，Kimi / MiMo 92.7%，GPT-6 84.5%，GLM 78.2%。Kimi 有 8/118 非法 JSON。
- 其余场景不拿“计划”冒充结果：见 §9 与 [SCENARIOS.md](SCENARIOS.md)。

### 1.6 品牌口径

- 公开报告、看板、海报、README、raw 与脚本中不再出现外部网关/平台品牌名；模型只以模型名与品牌 Logo 呈现。评估执行脚本通过环境变量读取端点与密钥，公开版本不含密钥。
- 历史 R4/R5 归档同步清理了公开文本中的外部平台名；旧数字不改，仅做品牌口径与链接整理。

---

## 2. 数据与标签审计

### 2.1 最终数据集

| 端 | 帧数 | 状态数 | 说明 |
|---|---:|---:|---|
| 英雄联盟 PC（LoL） | 33 | 7 | ARAM/海克斯大乱斗类；无经典野区；新增高清选人 `lol_cs05` |
| 英雄联盟手游（LOLM） | 44 | 10 | 新增 jungle 2 帧 + 重标 2 帧 |
| 王者荣耀（WZRY） | 31 | 9 | 新增 jungle 1 帧 + 重标 2 帧 |
| 金铲铲之战 PC（JCC） | 21 | 7 | 沿用 R3 帧与标签 |
| 金铲铲之战 App（JCCA） | 20 | 8 | 沿用 R3 帧与标签 |
| **合计** | **149** | **14** | 2 轮 × 10 模型 = **2,980** 次计分调用 |

- 帧数分布：`teamfight 20、augment 20、champ_select 14、laning 13、lobby 12、ready 11、ended 11、preparation 9、loading 8、combat 8、dead 7、jungle 7、shop 5、carousel 4`。
- 每帧 2 轮，随机顺序固定 seed；模型内串行，10 个模型并发。
- 标签审计只改动 **4 张** 的 label，并剔除 **5 张**；其余 140 张标签与 R4/R3 一致。

### 2.2 标签审计明细

| 帧 | 原标签 | 审计后 | 依据 |
|---|---|---|---|
| `wz_f124` | laning | jungle | 王者红 buff 营地，玩家在清野；20/20 预测 jungle |
| `wz_f148` | laning | jungle | 王者蓝 buff 营地；9/20 预测 jungle |
| `lolm_e610` | laning | jungle | LOLM 红 buff 营地；20/20 预测 jungle |
| `lolm_e544` | laning | jungle | LOLM 蓝 buff 营地；9/20 预测 jungle |
| `lol_jg01` | jungle | 剔除 | 实际是蓝 buff 区多人交战（teamfight） |
| `lol_jg02` | jungle | 剔除 | 实际是红区多人交战（teamfight） |
| `lol_jg03` | jungle | 剔除 | 实际是阵亡/复活倒计时（dead） |
| `wz_f097` | jungle | 剔除 | 河道/河道之灵，语义不明确；11/20 判 laning |
| `wz_f120` | jungle | 剔除 | 河道/草丛，语义不明确；19/20 判 laning |

**为什么不是“模型错”？** 首轮 jungle 的 11.25% 主要来自这 5 张错标/歧义帧，以及 4 张本应标 jungle 的 laning 帧。修正后 jungle 为 **48.6%**；这仍然不高，但至少标签与模型看到的画面一致。这个审计过程本身说明：**新状态的第一版标签必须回看**，不能只看模型分数。

### 2.3 隐私与图像

- 所有 149 张图均为 1024px 宽 JPEG；原图不公开。PII 区域（聊天、玩家昵称、玩家列表等）使用高斯模糊，不含账号、UID、手机号等。
- 原图来源：LoL 高光/overlay 截图、LOLM 2026-12-15 session、王者 2026-07-15 session、JCC PC 录屏帧、JCCA 采集帧；与 R3/R4 同源。
- 仍有 1 张旧 LoL 加载帧（`lol_ld01`）内容极暗，模型多判 unknown；它是真实难样本，保留。

---

## 3. 总榜

> 按总准确率排序；宏平均为五端等权平均。`p50 / p90 / p95` 为并发负载下墙钟（ms），`$/千张` 按 2 轮 × 2 次调用与列表价估算。  
> 原始逐条：`raw/round6_results.json`；汇总：`round6-summary.json`。

| # | 模型 | 总准确率 | 宏平均 | LoL | LOLM | 王者 | JCC PC | JCC App | p50 / p90 / p95 | $/千张 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|
| 1 | <img src="logos/kimi.svg" width="18" alt=""> **Kimi K3.2 Flash** | **89.9%** (268/298) | **89.6%** | 84.9% | **94.3%** | 88.7% | 92.9% | **87.5%** | 3509 / 5749 / 6272 | $0.4907 |
| 2 | <img src="logos/openai.svg" width="18" alt=""> **GPT-6 Luna** | **88.3%** (263/298) | 88.1% | 83.3% | 88.6% | 93.5% | **95.2%** | 80.0% | 2566 / 3556 / 3889 | $0.2341 |
| 3 | <img src="logos/deepseek.svg" width="18" alt=""> DeepSeek V4.1 Flash | 88.3% (263/298) | 87.3% | **93.9%** | 86.4% | **95.2%** | 76.2% | 85.0% | 2758 / 3908 / 4421 | $0.2381 |
| 4 | <img src="logos/deepseek.svg" width="18" alt=""> DeepSeek V4.1 Flash Fast | 87.9% (262/298) | 86.4% | 90.9% | 90.9% | 93.5% | 71.4% | 85.0% | 2214 / 3155 / 3492 | $0.4762 |
| 5 | <img src="logos/minimax.svg" width="18" alt=""> MiniMax M3.1 Flash | 87.2% (260/298) | 85.8% | 89.4% | 90.9% | 90.3% | 83.3% | 75.0% | 3361 / 5751 / 6845 | $0.4834 |
| 6 | <img src="logos/glm.svg" width="18" alt=""> GLM-5.3 Flash | 86.9% (259/298) | 86.2% | 87.9% | 90.9% | 83.9% | 88.1% | 80.0% | 2217 / 3299 / 3602 | $0.3482 |
| 7 | <img src="logos/qwen.svg" width="18" alt=""> Qwen3.8 Flash | 86.2% (257/298) | 85.5% | 83.3% | 89.8% | 88.7% | 90.5% | 75.0% | 3862 / 5884 / 6375 | $0.2908 |
| 8 | <img src="logos/xiaomi.svg" width="18" alt=""> MiMo V2.6 Flash | 86.2% (257/298) | 85.4% | 86.4% | 90.9% | 83.9% | 85.7% | 80.0% | 3518 / 4955 / 5459 | $0.2709 |
| 9 | <img src="logos/openai.svg" width="18" alt=""> GPT-5.6 Luna | 82.9% (247/298) | 81.8% | 80.3% | 86.4% | 88.7% | 81.0% | 72.5% | 2510 / 3584 / 3822 | $0.4744 |
| 10 | <img src="logos/hy4.svg" width="18" alt=""> Hy4.1 Flash | 80.2% (239/298) | 79.2% | 86.4% | 79.5% | 83.9% | 76.2% | 70.0% | 3960 / 5820 / 6328 | $0.1414 |

### 3.1 怎么读这张表

- **Kimi 第一，但不是每个端第一**：LOLM 94.3%、JCC App 87.5% 最高；LoL 只有 84.9%，JCC 92.9%。
- **DeepSeek V4.1 Flash 是 LoL / 王者最强**：LoL 93.9%、王者 95.2%，但 JCC PC 76.2% 拖累宏平均；总准确率与 GPT-6 同为 88.3%，按宏平均排第 3。
- **GPT-6 Luna 是 JCC PC 最强**：95.2%；dead 100%、teamfight 97.5%。它从 R4 的第 5 升到并列第 2，但 LoL 83.3% 仍低于 DS-base / DS-fast / MiniMax。
- **DeepSeek V4.1 Flash Fast 是 p50 最快**（2214ms），但价格 $0.4762/千张，不是成本选择；准确率 87.9% 第 4。
- **Hy4.1 Flash 最便宜**（$0.1414/千张），但 80.2% 第 10，且 ECE 0.172、53 次高置信错答；只适合极限成本场景。
- **GPT-5.6 Luna 第 9**（82.9%）：carousel 0%、preparation 38.9%，但 teamfight 100%、combat 100%；ECE 0.154、48 次高置信错答，校准是比准确率更严重的问题。

### 3.2 一致性、置信度与成本

- **HTTP 错误 1 次**（Qwen3.8，重试后恢复）、**4 条非法 JSON**（DS-base 2、DS-fast 1、Qwen 1），均保留在原始记录；无模型整体失败。
- **两轮一致**：DS-base 148/149、GLM 148/149、MiMo 148/149、Hy4 148/149；MiniMax 最低 129/149。一致不等于正确——MiniMax 的 129 一致里仍有 10 张两轮全错。
- **高置信错答（confidence ≥ 0.9 且错）**：Hy4 53、GPT-5.6 48、Qwen 37、GPT-6 33、Kimi 19、MiniMax 19、DS-fast 9、DS-base 6、GLM 0、MiMo 21。GLM 的“错但不嘴硬”反而适合加人工复核。
- **ECE5**：DS-fast 0.043、DS-base 0.047、MiniMax 0.056、Kimi 0.062、GLM 0.072、MiMo 0.082、GPT-6 0.099、Qwen 0.104、GPT-5.6 0.154、Hy4 0.172。
- **成本**：最贵 Kimi $0.4907/千张，最便宜 Hy4 $0.1414/千张；GPT-6 $0.2341、DS-base $0.2381 处于“高质量 + 中低成本”的甜点区。

---

## 4. 状态拆解与覆盖

### 4.1 14 个状态的最佳/最低

| 状态 | 帧 | 最佳 | 最低 | 读法 |
|---|---:|---|---|---|
| 大厅 `lobby` | 12 | 全员 100% | — | 稳定 |
| 准备确认 `ready` | 11 | 全员 100% | — | 稳定 |
| 选人 `champ_select` | 14 | GLM 100% | GPT-5.6 67.9% | LoL 选人易被判 loading；GPT-5.6 在选人上偏弱 |
| 加载 `loading` | 8 | MiMo 100% | Hy4 56.2% | LoL 暗色加载帧是主要难点 |
| 对线/发育 `laning` | 13 | DS-base / DS-fast 100% | Qwen 61.5% | 去掉野区帧后更干净；Qwen 明显弱 |
| **刷野/打野 `jungle`** | **7** | **Qwen 71.4%** | **MiMo 28.6%** | 新状态；LOLM 蓝 buff 0/20，王者红 buff 较好 |
| 团战 `teamfight` | 20 | GPT-5.6 / Hy4 100% | GLM 95% | 已基本解决 |
| 商店 `shop` | 5 | 全员 100% | — | 稳定 |
| 阵亡 `dead` | 7 | **GPT-6 100%** | Hy4 28.6% | 从 R4 最高 57.1% 大幅提升；清晰 UI 帮助明显 |
| 强化选择 `augment` | 20 | 全员 100% | — | 稳定 |
| 共享选秀 `carousel` | 4 | Kimi 50% | 多数 0% | 仍是最难状态；小样本 |
| 备战/布阵 `preparation` | 9 | DS-base / GLM 88.9% | Hy4 22.2% | 与 combat 边界分裂 |
| 自动战斗 `combat` | 8 | GPT-5.6 / GPT-6 100% | DS-fast 56.2% | 与 preparation 镜像：不同模型偏置相反 |
| 结算 `ended` | 11 | DS-base 100% | MiniMax 95.5% | 稳定 |

> 小样本格（jungle 7 帧、carousel 4 帧、dead 7 帧、shop 5 帧）波动大，不作稳定排名。完整状态 × 模型热力图见看板 `#states`。

### 4.2 覆盖矩阵（帧数）

| 状态 / 端 | LoL PC | LOLM | 王者荣耀 | JCC PC | JCC App |
|---|---:|---:|---:|---:|---:|
| lobby | — | 4 | 3 | 3 | 2 |
| ready | — | 4 | 4 | 1 | 2 |
| champ_select | 3 | 6 | 5 | — | — |
| loading | 1 | 4 | 2 | — | 1 |
| laning | 6 | 3 | 4 | — | — |
| **jungle** | **N/A** | **4** | **3** | — | — |
| teamfight | 8 | 6 | 6 | — | — |
| shop | 5 | — | — | — | — |
| dead | 4 | 1 | 2 | — | — |
| augment | 6 | 8 | — | 3 | 3 |
| carousel | — | — | — | 1 | 3 |
| preparation | — | — | — | 6 | 3 |
| combat | — | — | — | 5 | 3 |
| ended | — | 4 | 2 | 2 | 3 |

**N/A** = 当前样本模式不适用（LoL PC 为 ARAM 类，无经典野区）；**—** = 本轮未收录。

### 4.3 各游戏还缺什么（优先级）

| 优先级 | 缺口 | 为什么值得补 | 数据从哪来 |
|---|---|---|---|
| P0 | `recall` 回城读条 | MOBA 高频、UI 明确，且与 laning/jungle 边界近 | 现有采集回放抽帧 + 人工标注 |
| P0 | `objective` 大型资源 | 小龙/大龙/先锋/暴君/主宰是决策关键；可与 teamfight 区分 | 现有采集抽帧 + 对局日志/事件 |
| P0 | `shop`（WZ / LOLM） | 当前只有 LoL 有商店；移动端同样有装备/商店界面 | 现有 session 抽帧 |
| P0 | LoL PC 的 `lobby / ready / ended` | LoL 端当前只有对局内 + 选人 + 加载 | 另采客户端大厅/结算 |
| P0 | JCC PC 的 `loading` | JCC PC 缺加载状态，App 有 1 帧 | JCC PC 录屏 |
| P1 | LoL Summoner's Rift `jungle` | 当前 LoL 是 ARAM；经典野区需 SR 对局 | **另采 SR 对局**（本轮不硬造） |
| P1 | `ban_pick` 细分 | 当前并在 `champ_select`；BP 阶段决策价值高 | 选人帧二次标注 |
| P2 | `spectate` / `reconnect` / `pause` | 边缘但线上会遇到 | 另采 |
| — | JCC 的 `jungle` / 独立 `shop` | 不适用/已并入 preparation，不建议硬拆 | — |

---

## 5. Jungle 专项

**7 帧、每模型 14 次调用、pooled 68/140 = 48.6%。**

| 模型 | 正确/调用 | 准确率 |
|---|---:|---:|
| Qwen3.8 Flash | 10/14 | **71.4%** |
| MiniMax M3.1 Flash | 9/14 | 64.3% |
| DeepSeek V4.1 Flash Fast | 8/14 | 57.1% |
| Hy4.1 Flash | 8/14 | 57.1% |
| DeepSeek V4.1 Flash | 6/14 | 42.9% |
| GLM-5.3 Flash | 6/14 | 42.9% |
| GPT-6 Luna | 6/14 | 42.9% |
| GPT-5.6 Luna | 6/14 | 42.9% |
| Kimi K3.2 Flash | 5/14 | 35.7% |
| MiMo V2.6 Flash | 4/14 | 28.6% |

**读法：**

- **Qwen 是 jungle 第一**（71.4%），但它总榜只排第 7（86.2%）——说明“总榜强”不等于“新状态强”，也说明状态级评测有必要。
- **Kimi 在 jungle 上只排第 9**（35.7%）；它的总榜第一主要靠 lobby/ready/shop/augment/teamfight 等高频状态的稳定。
- **LOLM 蓝 buff 帧 `lolm_e315` / `lolm_e434` 是 0/20**：19–20 次被模型判成 laning。画面里是蓝 buff 营地，没有小兵；模型显然把“在野区”与“对线”混淆，或没有把 LOLM 的营地视觉当作 jungle 线索。
- **王者红 buff `wz_f124` 是 20/20 全对**，蓝 buff `wz_f148` 是 9/20；说明“野怪营地”本身可识别，但不同端/不同营地的视觉差异很大。
- **LoL PC 没有 jungle 标签**：当前 33 帧 LoL 是 ARAM 样本，没有经典野区；本轮不把 ARAM 团战/清线硬标成 jungle。要测 LoL SR 野区，需要补采。

> 下一步：给 jungle 补 recall/objective 的对照，并增加“是否在野区 + 是否与野怪交战”的规则化说明；同时把 LOLM 的蓝 buff 帧加入训练/提示示例前，先确认标注与端内 UI 一致。

---

## 6. 视觉升级效果：共同 141 帧 R4→R6

> 为隔离“重标 4 帧”的影响，这里只取 **R4 与 R6 标签一致、且都在两轮中的 141 帧**。R6 同时改了图片和提示词（新增 jungle），因此是 **合并效果**，不能单独归因于“去马赛克”。

| 模型 | R4（512px 重马赛克） | R6（1024px 轻模糊） | Δ |
|---|---:|---:|---:|
| Kimi K3.2 Flash | 92.2% | 93.3% | +1.1pt |
| GPT-6 Luna | 85.5% | 91.1% | **+5.7pt** |
| DeepSeek V4.1 Flash | 82.6% | 90.4% | **+7.8pt** |
| DeepSeek V4.1 Flash Fast | 83.7% | 89.4% | +5.7pt |
| MiniMax M3.1 Flash | 79.4% | 88.6% | **+9.2pt** |
| GLM-5.3 Flash | 85.8% | 89.0% | +3.2pt |
| Qwen3.8 Flash | 86.9% | 86.9% | 0.0pt |
| MiMo V2.6 Flash | 87.6% | 89.7% | +2.1pt |
| GPT-5.6 Luna | 80.5% | 85.5% | +5.0pt |
| Hy4.1 Flash | 72.7% | 81.2% | **+8.5pt** |

**9/10 模型提升，平均 +4.8pt；Qwen 持平。** 提升最大的几个模型，正好是 R4 在 dead / preparation / loading 等依赖 UI 细节的状态上失分最多的模型；这与“图像更清晰、重马赛克不再遮住 HUD”一致。但必须保留两个 caveat：

1. **不是纯视觉 A/B**：R6 prompt 同时新增了 jungle；laning 描述也去掉了“打野”。需要下一轮做“旧图 vs 新图、旧 prompt vs 新 prompt”的 2×2 才能单独归因。
2. **标签有修正**：4 张重标帧被排除；但其余 141 帧的标签未动。R4 的数字来自 R4 原始记录，R6 来自审计后记录。

**dead 的改善最明显**：R4 最高 57.1%（Kimi），R6 GPT-6 100%、DS-base 92.9%、DS-fast / Kimi 85.7%。清晰的重生倒计时/阵亡提示让“死没死”不再靠猜。  
**carousel 仍然难**：R4 最高 75%，R6 最高 Kimi 50%（4 帧）；这说明“更清晰”不等于“会理解共享选秀”。

---

## 7. GPT-Luna 专题

| 指标 | GPT-6 Luna | GPT-5.6 Luna |
|---|---:|---:|
| 总准确率 / 排名 | **88.3% / #2** | 82.9% / #9 |
| 宏平均 | 88.1% | 81.8% |
| LoL / LOLM / 王者 / JCC PC / JCC App | 83.3 / 88.6 / 93.5 / **95.2** / 80.0 | 80.3 / 86.4 / 88.7 / 81.0 / 72.5 |
| dead / carousel / preparation | **100%** / 25.0% / 77.8% | 64.3% / 0% / 38.9% |
| p50 / p90 / p95 | 2566 / 3556 / 3889 ms | 2510 / 3584 / 3822 ms |
| $/千张 | $0.2341 | $0.4744 |
| 高置信错答 / ECE | 33 / 0.0987 | **48 / 0.1544** |

- **GPT-6 已经进入第一梯队**：总榜并列第 2、JCC PC 第 1、dead 100%。在 R4 时它还是“第 5 的对照项”；R6 的视觉升级 + prompt 调整对它帮助很大（共同 141 帧 +5.7pt）。
- **GPT-5.6 仍不建议做主模型**：准确率第 9、校准更差（ECE 0.154、48 次高置信错答、错误时平均置信 0.967）、价格却是 GPT-6 的两倍。
- **如果只能选一个 Luna，选 GPT-6**；如果用于线上，配合置信度阈值与人工复核（尤其是 carousel / preparation / JCCA）。

---

## 8. 前序工作（R4 / R5）

### R4 · 2026-12-25（147 帧 / 13 状态 / 10 模型）

- 8 个 Flash + GPT-Luna 两档的首轮横评：Kimi 91.2% 第一，GPT-6 84.0% 第 5，GPT-5.6 78.2% 第 9。
- R6 重制其 145 张原图（另 2 张只剩 512px 重马赛克，已替换/移除）并做了标签审计；R4 的 512px 图与旧数字保留在归档中，不再作为主展示。
- 归档：[round4-flash-luna-2026-12-25](https://github.com/YuanCao1996/dsh-game-jinbao/blob/main/docs/benchmarks/round4-flash-luna-2026-12-25/REPORT.md)

### R5 · 2026-12-25（Prompt checklist × ROI 裁剪 A/B，5 模型 / 2 轮）

- **Prompt checklist**：pooled 87.3→88.2%（+0.95pt），dead +8.6pt；但 ended 95.5→90.9%（−4.5pt）；每模型 Kimi +1.7、Qwen +1.0、GPT-6 +3.4、GLM −1.0、MiMo −0.3。结论：按模型启用，不全局铺开。
- **ROI v1 不成立**：35 帧子集上 full+checklist 64.9%，ROI+checklist 61.1%（−3.7pt）；Qwen/MiMo/GPT-6 分别 −8.6/−8.6/−11.4pt。下一步是“全图 + ROI inset”+ 留出验证。
- R6 主表未启用 checklist，以保持与 R4/R3 可比；R5 清单作为参考保留在 `PROMPTS.md`。
- 归档：[round5-roi-prompt-2026-12-25](https://github.com/YuanCao1996/dsh-game-jinbao/blob/main/docs/benchmarks/round5-roi-prompt-2026-12-25/REPORT.md)

---

## 9. 多场景评测矩阵与强化符文 pilot

### 9.1 场景矩阵（摘要）

| 场景 | 状态 | 说明 |
|---|---|---|
| 状态识别（含 jungle） | **R6 已跑** | 149 帧 × 10 模型 × 2 轮；14 状态 |
| 强化符文识别 | **R6 pilot 已跑** | 118 例 × 5 模型 × 1 轮 |
| 英雄识别 | 待扩样 | 已有 1 个 seed（loading 页 10 英雄称号）；建议扩 20 例，允许称号/英雄名别名 |
| 装备识别 | 待标注 | 真值优先来自对局日志 `me.items` / 商店；先做 10–20 例 |
| 游戏模式识别 | 待补多样本 | 当前 LoL 为 ARAM、JCC 为标准模式，方差不足；需 5 模式 × 10 帧，真值来自采集元数据 |
| HUD / 场景读数 | 有 3 个 seed | clock / score / KDA / level / gold；字段级比对；先扩到 20 例 |
| 决策建议 | 需 rubric + 裁判 | 4 维 rubric；人工 + judge 双评；单独成表，不进准确率主榜 |
| 聊天转写 | 链路已有 | 聊天区裁切 + OCR；按 CER，阈值建议 5% |
| 赛季 / 版本 | 不建议纯单帧 | 单帧通常不可见；建议带 patch/season 元数据的上下文问答 |
| 多帧 / 时序 | 待建 | “刚才发生了什么 / 下一步做什么”；与决策建议一起做 |

完整说明与数据来源见 [SCENARIOS.md](SCENARIOS.md)。

### 9.2 强化符文 pilot（118 例 × 5 模型 × 1 轮）

- 输入：一张海克斯/强化三选一截图；输出从左到右三个强化名（JSON 数组）。
- 真值：对局日志 `_truth.json`；不来自模型。评分：3 个位置逐项命中 / 3（部分分）；另记 exact-set 与合法 JSON。
- 用例来源：`tools/eval/cases/augment-recognition.jsonl`（118 例，含 45 例原始集与 rebuilt 集）。

| 模型 | 部分分 | 3/3 全对 | 合法 JSON | p50 |
|---|---:|---:|---:|---:|
| Qwen3.8 Flash | **96.6%** | 108/118 | 118/118 | 2935ms |
| Kimi K3.2 Flash | 92.7% | 108/118 | **110/118** | 3070ms |
| MiMo V2.6 Flash | 92.7% | 96/118 | 118/118 | 2835ms |
| GPT-6 Luna | 84.5% | 79/118 | 117/118 | 1497ms |
| GLM-5.3 Flash | 78.2% | 63/118 | 115/118 | 1134ms |

**读法：**

- 强化识别比状态识别更“饱和”（前三名 ≥92.7% 部分分）；但 **Kimi 有 8/118 非法 JSON**，GLM 只有 63/118 全对；说明“识别准”与“格式稳”是两件事。
- 这是 **5 模型、1 轮** 的 pilot，不是全模型排名；不进入状态总榜。
- 下一步：补 5 模型到 10 模型、2 轮；加 exact-set 与别名规范化；与状态识别分开报告。

### 9.3 其他场景：为什么先不做成“分数”

- **英雄识别**：1 个 seed 不够；需要扩到 20 例并做“称号 → 英雄名”别名表，否则会把“不祥之刃”和“卡特琳娜”误判为错。
- **装备识别**：必须先有可靠真值（日志/商店），不能靠模型自标；否则只是在测“模型认不认同另一个模型”。
- **游戏模式**：当前样本模式单一（LoL ARAM、JCC 标准），模式识别会变成“全猜 ARAM/标准”的高分假象；需要跨模式采集。
- **赛季/版本**：单帧通常看不到赛季/版本；硬塞进截图识别会迫使模型猜。建议做“给定 patch/season 元数据 + 截图”的上下文问答，或专门 UI 截图。
- **决策建议**：没有唯一答案；先用 rubric 做 10 个情境的专家双评，再决定是否扩大；不与准确率混表。

---

## 10. 提示词（摘要）

完整全文见 [PROMPTS.md](PROMPTS.md) 与看板 `#prompts`。

- **System**：`你是游戏画面状态分类器。只输出一个 JSON 对象，不要解释、不要 Markdown。`
- **MOBA**（R6，节选）：

```text
- laning：对局内非团战阶段（对线、清线、补刀、走位、游走、推塔等）
- jungle：打野/刷野：玩家在野区清理野怪或拿 buff（非对线补刀、非多人团战、非大型资源团）
- teamfight：对局内多人交战/团战/技能与伤害数字密集/连续击杀播报
...
判定优先级（同时出现时）：augment > shop > dead > ready > champ_select > loading > teamfight > jungle > laning
```

- **JCC PC / JCC App**：与 R3 相同；`preparation`（备战/布阵，商店集成）优先于 `combat`（自动战斗）。
- **R5 checklist**：未用于 R6 主表；全文保留在 `PROMPTS.md`。
- **说明**：prompt 中“部分文字/头像/聊天可能被马赛克遮挡”沿用 R3 措辞；R6 图像实际使用轻量高斯模糊。为保持与 R4 可比未改这句话。

---

## 11. 局限与下一步

### 11.1 局限

1. **jungle 只有 7 帧**：3 王者 + 4 LOLM；LoL PC 无 SR 野区样本；模型排名波动大。
2. **LoL PC 是 ARAM 样本**：33 帧不能代表 LoL 排位/匹配；LoL PC 的 lobby/ready/ended 也缺。
3. **视觉升级不是纯 A/B**：图片、prompt、标签审计同时发生；共同 141 帧的提升不能单独归因于去马赛克。
4. **标签审计由人工/视觉复核**：4 张重标、5 张剔除；没有第二标注者一致性（Cohen's κ）。
5. **多场景只跑通 augment pilot**：5 模型、1 轮；其他场景仍是设计/种子，不是结果。
6. **无决策建议/多帧/视频**：不构成对“完整游戏理解”的结论。
7. **延迟是并发墙钟**：10 模型并发、模型内串行；p50/p90/p95 不是单请求 SLA。
8. **价格与模型版本时点**：2026-12-26 的配置与列表价；模型更新后需重跑。

### 11.2 下一步

- **R6.1（数据）**：补 `recall`、`objective`、WZ/LOLM `shop`、LoL `lobby/ready/ended`、JCC PC `loading`；若需要 LoL jungle，另采 SR 对局。
- **R6.2（视觉 A/B）**：旧 512 重马赛克 vs 新 1024 轻模糊，固定 prompt 与标签，做 2×2 隔离。
- **R6.3（多场景）**：英雄 20 例 + 装备 15 例 + 模式 30 例；augment 扩到 10 模型 × 2 轮；HUD 扩到 20 例。
- **R6.4（决策）**：10 个情境 × 4 维 rubric，人工 + judge 双评；单列报告。
- **R6.5（LoL SR）**：采集 Summoner's Rift 野区/对线/团战/大龙/小龙，补 LoL PC 的真实状态分布。

---

## 12. 复现与文件

```text
round6-state-v2-2026-12-26/
├─ REPORT.md                        本报告
├─ README.md                        一页入口
├─ PROMPTS.md                       完整提示词
├─ SCENARIOS.md                     多场景矩阵与数据计划
├─ round6-summary.json              汇总（含 per-model/per-state/label_audit）
├─ round6-dataset-manifest.json     149 帧清单（source、label、note、audit）
├─ images/r6_*.jpg                  149 张 1024px 轻量脱敏图
├─ logos/*.svg                      10 个模型 Logo
├─ raw/round6_results.json          2,980 条计分 + warmup；已按审计后标签重算
├─ raw/round6-eval.log              首轮 154 帧日志（含审计前）
├─ raw/round6_augment_results.json  强化符文 pilot 590 条
├─ raw/round6_augment_summary.json  强化符文汇总
├─ raw/prompts.json                 提示词机器可读版
├─ source/r6_eval.py                R6 状态评测
├─ source/r6_analyze_final.py       审计后分析
├─ source/r6_finalize.py            标签审计/重算
├─ source/augment_eval.py           强化符文 pilot
├─ source/build_images.py           1024px 轻量脱敏重制
├─ source/build_round6_site.py      看板生成
├─ source/site.css / site.js        看板样式与交互
├─ site/index.html / data.js        交互看板（总榜/热图/覆盖/提示词/场景/Case Study）
└─ poster/poster.png / banner.png   海报与横幅
```

- 交互看板：`site/index.html`（或 GitHub Pages）
- 运行（在具备图片、清单、密钥环境变量的评估机上）：

```bash
python3 r6_eval.py --passes 2 --threads 10 --out results.json
python3 r6_analyze_final.py   # 或先 r6_finalize.py 重算审计后标签
python3 augment_eval.py       # 强化符文 pilot
```

- 模型配置：`temperature`、`thinking/reasoning_effort` 与 R4 相同；`max_tokens=512`；Kimi temperature=0.6；2 轮，随机顺序固定 seed。公开版本不包含端点/密钥。
- 计分：状态完全匹配为正确；准确率 = 正确调用 / 298；宏平均 = 5 端等权；p50/p90/p95 为 HTTP 200 延迟分位；成本按列表价 × token。
- 原始数据中的 `provider` 等平台字段已脱敏为 `gateway`；不影响模型/分数/耗时。

---

*报告生成：2026-12-26 · 金宝 Game Intelligence · 数据与脚本均可复现。*
