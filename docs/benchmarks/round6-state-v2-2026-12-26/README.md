# 金宝 · 游戏理解评测 Round 6（状态理解 v2）

**2026-12-26 · 149 帧 · 5 端 · 14 状态 · 10 模型 · 2 轮 · 2,980 次计分调用**

> 从 512px 重马赛克到 **1024px 轻量模糊**；新增 **刷野/打野** 与两轮标签审计（2026-12-26 更正 2 帧）；10 个模型 **品牌 Logo**；公开 **完整提示词**；新增 **多场景矩阵** 与 **强化符文 118 例 pilot**。

![Round 6 海报](poster/poster.png?v=2)

> **更正（2026-12-26 09:45 + 21:35）：** ① 首版 149 帧含 1 张重复帧 `lol_cs05`（与 `lol_cs02` 同源同哈希，均为 `shot-215504.jpg`）；Round 7 移除后为 **148 帧 / 2,960 次**，主口径见 [Round 7 报告](../round7-multi-scenario-2026-12-26/REPORT.md)。② **标签更正**：`lolm_e315`、`lolm_e434` 是复活出门，并非在野区攻击野怪；按「刷野 = 英雄在普通峡谷模式的野区攻击野怪」口径，两帧由 `jungle` 改回 `laning`。最终 jungle 5 帧（王者 3、LOLM 2）、laning 15 帧；预测未重跑，correctness 与全部汇总重算。R6 归档（149 首版，含重复帧）已同步更正并重算；R7 为 148 帧主口径。

> **Case Study 更新（2026-12-26 21:35）：** R7 修正版 148 帧逐图页见 [Case Study 案例库 · 状态 148](../../case-study/index.html#state)，已包含 2 帧复活出门标签更正；本页仍是 149 首版归档（含重复帧 `lol_cs05`，标签与分数已同步更正）。

## 一眼看结果

| # | 模型 | 总准确率 | 宏平均 | 一句话 |
|---:|---|---:|---:|---|
| 1 | <img src="logos/kimi.svg?v=2" width="18" alt=""> Kimi K3.2 Flash | **91.3%** | **90.6%** | LOLM 98.9%、JCC App 87.5%；刷野/打野 50.0%（5/10） |
| 2 | <img src="logos/openai.svg?v=2" width="18" alt=""> GPT-6 Luna | 89.6% | 89.1% | 与 DS-base 并列第 2；JCC PC 95.2%、阵亡 100% |
| 3 | <img src="logos/deepseek.svg?v=2" width="18" alt=""> DeepSeek V4.1 Flash | 89.6% | 88.2% | LoL 93.9%、王者 95.2%；JCC PC 76.2% |
| 4 | <img src="logos/deepseek.svg?v=2" width="18" alt=""> DeepSeek V4.1 Flash Fast | 89.3% | 87.3% | p50 2214ms 最快；价格偏高 |
| 5 | <img src="logos/glm.svg?v=2" width="18" alt=""> GLM-5.3 Flash | 88.3% | 87.1% | 选人 100%；GLM 校准最好（0 高置信错答） |
| 6 | <img src="logos/minimax.svg?v=2" width="18" alt=""> MiniMax M3.1 Flash | 88.3% | 86.5% | 刷野/打野 90.0% 第二；JCC App 75% |
| 7 | <img src="logos/qwen.svg?v=2" width="18" alt=""> Qwen3.8 Flash | 87.6% | 86.4% | **刷野/打野 100% 第一**；对线/发育 66.7% 最低 |
| 8 | <img src="logos/xiaomi.svg?v=2" width="18" alt=""> MiMo V2.6 Flash | 87.6% | 86.3% | 加载 100%；刷野/打野 40.0% 最低 |
| 9 | <img src="logos/openai.svg?v=2" width="18" alt=""> GPT-5.6 Luna | 84.2% | 82.7% | ECE 0.141、44 次高置信错答 |
| 10 | <img src="logos/hy4.svg?v=2" width="18" alt=""> Hy4.1 Flash | 81.5% | 80.1% | 最便宜 $0.1414/千张；校准最差 |

完整数字、分状态、延迟/成本、置信度见 [REPORT.md](REPORT.md) 与交互看板 [site/index.html](site/index.html)。

## 这一轮的新东西

- **Logo**：排行榜、Case Study、难样本、海报、README 都带模型品牌标识；Logo 文件在 [logos/](logos/)，来源见 [logos/README.md](logos/README.md)。
- **更清晰**：145 张原图从 1920×1080 / 3200×1440 重新导出 1024px 宽；旧 PII 区域由块状马赛克改为轻量高斯模糊；2 张仅剩 512px 重马赛克的旧选人帧被替换/移除。
- **刷野/打野**：MOBA 新增刷野/打野；口径 = **在普通峡谷模式野区攻击野怪**（复活出门/仅路过不算）。首轮 154 帧经审计为 149 帧：剔除 5 张错标/歧义帧，4 张对线/发育重标为刷野/打野；2026-12-26 再将 2 帧复活出门（`lolm_e315` / `lolm_e434`）由 jungle 改回 laning。最终 **5 帧（王者 3 / LOLM 2）**、laning 15 帧。**LoL PC 当前为 ARAM 样本，无经典野区，标 N/A**。
- **提示词**：看板 `#prompts` + [PROMPTS.md](PROMPTS.md)：system、MOBA（含刷野/打野）、JCC PC、JCCA、R5 checklist、ROI 前缀。
- **多场景**：[SCENARIOS.md](SCENARIOS.md) 给出 10 类场景的可行性、真值来源与优先级；已跑 **强化符文识别** 118 例 × 5 模型 pilot（Qwen 96.6% 部分分最高；Kimi 8 例非法 JSON）。
- **品牌口径**：公开产物不含外部网关品牌名；raw 中平台字段已脱敏。

## 关键发现

1. **Kimi 91.3% 第一，但不是全端第一**：LOLM / JCC App 最强；LoL 84.9%、刷野/打野 50.0%。GPT-6 Luna 与 DS-base 同为 89.6%，按宏平均分列第 2、第 3。
2. **视觉升级有效，但不是纯视觉 A/B**：排除 4 张重标帧后的共同 141 帧，9/10 模型提升、平均 +4.8pt；GPT-6 +5.7pt、MiniMax +9.2pt、Hy4 +8.5pt；Qwen 持平。R6 同时新增了刷野/打野提示词，属合并效果。
3. **刷野/打野经标签更正后为 68.0%，但只有 5 帧**：pooled 68/100；Qwen 100% 最高、MiMo 40% 最低；最难的 `lolm_e544`、`wz_f148` 各 9/20，LOLM 蓝 buff `lolm_e610` 20/20 全对。此前“蓝 buff 0/20”的 2 帧实为复活出门，已改回 laning；样本太小，不作稳定排名。
4. **阵亡大幅改善**：R4 最高 57.1% → R6 GPT-6 100%、DS-base 92.9%；清晰 UI 对“死没死”很关键。
5. **共享选秀仍难**：R6 最高 Kimi 50%；备战/布阵 / 自动战斗的边界在不同模型上偏置相反。

## 文件

- [REPORT.md](REPORT.md) · [SCENARIOS.md](SCENARIOS.md) · [PROMPTS.md](PROMPTS.md)
- [site/index.html](site/index.html)（交互看板：总榜 / 热图 / 覆盖审计 / 多场景 / 提示词 / Case Study）
- [poster/poster.png?v=2](poster/poster.png?v=2) · [poster/banner.png?v=2](poster/banner.png?v=2)
- [round6-summary.json](round6-summary.json) · [round6-dataset-manifest.json](round6-dataset-manifest.json)
- [raw/round6_results.json](raw/round6_results.json) · 首轮审计日志仅本地保留（未随仓库分发）
- [raw/round6_augment_results.json](raw/round6_augment_results.json) · [raw/round6_augment_summary.json](raw/round6_augment_summary.json)
- `images/` 149 张 1024px 图 · `logos/` 模型 Logo · `source/` 评测/分析/建站脚本

## 复现

```bash
python3 r6_eval.py --passes 2 --threads 10 --out results.json
python3 r6_analyze_final.py
python3 augment_eval.py
```

模型配置与 R4 相同（`max_tokens=512`，Kimi temperature=0.6 等）；2 轮，固定 seed；公开脚本通过环境变量读取端点与密钥，不含密钥。完整方法、标签审计与局限见 [REPORT.md](REPORT.md) §11。

## 历史

- Round 4（2026-12-25，147 帧 / 13 状态）：[round4-flash-luna-2026-12-25](https://github.com/YuanCao1996/dsh-game-jinbao/blob/main/docs/benchmarks/round4-flash-luna-2026-12-25/REPORT.md)
- Round 5（2026-12-25，Prompt checklist × ROI）：[round5-roi-prompt-2026-12-25](https://github.com/YuanCao1996/dsh-game-jinbao/blob/main/docs/benchmarks/round5-roi-prompt-2026-12-25/REPORT.md)
