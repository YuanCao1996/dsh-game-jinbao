# 金宝 · 游戏理解评测 Round 6（状态理解 v2）

**2026-12-26 · 149 帧 · 5 端 · 14 状态 · 10 模型 · 2 轮 · 2,980 次计分调用**

> 从 512px 重马赛克到 **1024px 轻量模糊**；新增 **jungle 刷野/打野** 与标签审计；10 个模型 **品牌 Logo**；公开 **完整提示词**；新增 **多场景矩阵** 与 **强化符文 118 例 pilot**。

![Round 6 海报](poster/poster.png)

> **更正（2026-12-26 09:45）：** 首版 149 帧含 1 张重复帧 `lol_cs05`（与 `lol_cs02` 同源同哈希，均为 `shot-215504.jpg`）。Round 7 已移除重复帧并重算：**148 帧 / 2,960 次**，主口径见 [Round 7 报告](../round7-multi-scenario-2026-12-26/REPORT.md)。本页首版 149 帧的图表/数字保留为历史归档。

> **Case Study 更新（2026-12-26 15:40）：** R7 修正版 148 帧逐图页见 [Case Study 案例库 · 状态 148](../case-study/index.html#state)；本页仍是 149 首版归档（含重复帧 `lol_cs05`）。

## 一眼看结果

| # | 模型 | 总准确率 | 宏平均 | 一句话 |
|---:|---|---:|---:|---|
| 1 | <img src="logos/kimi.svg" width="18" alt=""> Kimi K3.2 Flash | **89.9%** | **89.6%** | LOLM 94.3%、JCC App 87.5%；jungle 仅 35.7% |
| 2 | <img src="logos/openai.svg" width="18" alt=""> GPT-6 Luna | 88.3% | 88.1% | 并列第 2；JCC PC 95.2%、dead 100% |
| 3 | <img src="logos/deepseek.svg" width="18" alt=""> DeepSeek V4.1 Flash | 88.3% | 87.3% | LoL 93.9%、王者 95.2%；JCC PC 76.2% |
| 4 | <img src="logos/deepseek.svg" width="18" alt=""> DeepSeek V4.1 Flash Fast | 87.9% | 86.4% | p50 2214ms 最快；价格偏高 |
| 5 | <img src="logos/minimax.svg" width="18" alt=""> MiniMax M3.1 Flash | 87.2% | 85.8% | jungle 64.3% 第二；JCC App 75% |
| 6 | <img src="logos/glm.svg" width="18" alt=""> GLM-5.3 Flash | 86.9% | 86.2% | 选人 100%；GLM 校准最好（0 高置信错答） |
| 7 | <img src="logos/qwen.svg" width="18" alt=""> Qwen3.8 Flash | 86.2% | 85.5% | **jungle 71.4% 第一**；laning 61.5% 最低 |
| 8 | <img src="logos/xiaomi.svg" width="18" alt=""> MiMo V2.6 Flash | 86.2% | 85.4% | loading 100%；jungle 28.6% 最低 |
| 9 | <img src="logos/openai.svg" width="18" alt=""> GPT-5.6 Luna | 82.9% | 81.8% | ECE 0.154、48 次高置信错答 |
| 10 | <img src="logos/hy4.svg" width="18" alt=""> Hy4.1 Flash | 80.2% | 79.2% | 最便宜 $0.1414/千张；校准最差 |

完整数字、分状态、延迟/成本、置信度见 [REPORT.md](REPORT.md) 与交互看板 [site/index.html](site/index.html)。

## 这一轮的新东西

- **Logo**：排行榜、Case Study、难样本、海报、README 都带模型品牌标识；Logo 文件在 [logos/](logos/)，来源见 [logos/README.md](logos/README.md)。
- **更清晰**：145 张原图从 1920×1080 / 3200×1440 重新导出 1024px 宽；旧 PII 区域由块状马赛克改为轻量高斯模糊；2 张仅剩 512px 重马赛克的旧选人帧被替换/移除。
- **jungle**：MOBA 新增 `jungle`；最终 7 帧（王者 3 / LOLM 4）。首轮 154 帧经标签审计后为 149 帧：剔除 5 张错标/歧义帧，4 张 laning 重标为 jungle。**LoL PC 当前为 ARAM 样本，无经典野区，标 N/A**。
- **提示词**：看板 `#prompts` + [PROMPTS.md](PROMPTS.md)：system、MOBA（含 jungle）、JCC PC、JCCA、R5 checklist、ROI 前缀。
- **多场景**：[SCENARIOS.md](SCENARIOS.md) 给出 10 类场景的可行性、真值来源与优先级；已跑 **强化符文识别** 118 例 × 5 模型 pilot（Qwen 96.6% 部分分最高；Kimi 8 例非法 JSON）。
- **品牌口径**：公开产物不含外部网关品牌名；raw 中平台字段已脱敏。

## 关键发现

1. **Kimi 89.9% 第一，但不是全端第一**：LOLM / JCC App 最强；LoL 84.9%、jungle 35.7%。GPT-6 Luna 与 DS-base 88.3% 并列第 2。
2. **视觉升级有效，但不是纯视觉 A/B**：排除 4 张重标帧后的共同 141 帧，9/10 模型提升、平均 +4.8pt；GPT-6 +5.7pt、MiniMax +9.2pt、Hy4 +8.5pt；Qwen 持平。R6 同时新增了 jungle 提示词，属合并效果。
3. **jungle 是新的短板**：pooled 48.6%；Qwen 71.4% 最高、MiMo 28.6% 最低；LOLM 蓝 buff 帧 0/20 被多数模型判 laning。
4. **dead 大幅改善**：R4 最高 57.1% → R6 GPT-6 100%、DS-base 92.9%；清晰 UI 对“死没死”很关键。
5. **carousel 仍难**：R6 最高 Kimi 50%；preparation / combat 的边界在不同模型上偏置相反。

## 文件

- [REPORT.md](REPORT.md) · [SCENARIOS.md](SCENARIOS.md) · [PROMPTS.md](PROMPTS.md)
- [site/index.html](site/index.html)（交互看板：总榜 / 热图 / 覆盖审计 / 多场景 / 提示词 / Case Study）
- [poster/poster.png](poster/poster.png) · [poster/banner.png](poster/banner.png)
- [round6-summary.json](round6-summary.json) · [round6-dataset-manifest.json](round6-dataset-manifest.json)
- [raw/round6_results.json](raw/round6_results.json) · [raw/round6-eval.log](raw/round6-eval.log)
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
