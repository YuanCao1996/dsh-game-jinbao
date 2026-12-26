# Round 5 · 提示词清单 & ROI 裁剪 A/B（补充实验）

> **案例入口（2026-12-26）：** R5 没有独立逐例页；ROI 案例变化见本报告。各轮逐例见 [Case Study 案例库](../case-study/index.html)。

**R4 之后继续推进的聚焦实验**：在同样的 147 帧、5 个代表模型（Kimi / Qwen / GLM / MiMo / GPT-6 Luna）、同样的 R4 请求配置上，先测“只加状态判定清单”，再测“ROI 裁剪 + 清单”。

## 一句话结论

- **Prompt checklist 有效但有代价**：5 模型 pooled **87.3% → 88.2%（+0.95pt）**，宏平均 **86.9% → 87.9%**；**dead 22.9% → 31.4%（+8.6pt）**；GPT-6 Luna **+3.4pt**（84.0→87.4）、Kimi +1.7（91.2→92.9）、Qwen +1.0；但 GLM −1.0、MiMo −0.3，**ended −4.5pt**；输入 tokens / 每千张成本 **+30–35%**。
- **ROI v1 整体不成立**：35 帧硬状态子集上，full+checklist **64.9%** → ROI+checklist **61.1%（−3.7pt）**，比 R4 62.0% 还低；仅 Kimi（74.3→80.0）与 GLM（68.6→72.9）受益，Qwen/MiMo/GPT-6 明显掉分。**不能用局部裁剪替换全图。**
- **下一步**：① 补 ended 规则；② ROI 改成“全图 + ROI 放大 inset”，只做 dead 计时器/计分板与 preparation 商店；③ 留出帧验证；④ checklist 按模型启用（GPT-6/Kimi/Qwen）。

## 文件

| 文件 | 说明 |
|---|---|
| [REPORT.md](REPORT.md) | 完整报告：设计、全量 checklist、ROI A/B、案例、建议与局限 |
| [round5-summary.json](round5-summary.json) | 汇总：每模型/每状态、ROI 子集、案例变化 |
| [raw/results_full_checklist.json](raw/results_full_checklist.json) | 1,475 条（5 warmup + 1,470 计分） |
| [raw/results_roi_checklist.json](raw/results_roi_checklist.json) | 355 条（5 warmup + 350 计分） |
| [roi_manifest.json](roi_manifest.json) / [images_crop/](images_crop/) | 35 帧 ROI 裁剪清单与裁剪图 |
| [sheet_roi.jpg](sheet_roi.jpg) | 35 张 ROI 裁剪缩略总览 |
| [source/](source/) | `r5_eval.py` / `r5_analyze.py` / `make_crops.py` |

**返回**：[Round 4 主报告](../round4-flash-luna-2026-12-25/README.md) · [评测档案索引](../README.md) · [全部轮次总览](https://yuancao1996.github.io/dsh-game-jinbao/)

## 局限

同一批 147 帧既用于发现 R4 错题，也用于 R5 验证，**无留出集**；5 个代表模型；ROI 子集 35 帧、裁剪框为人工定义的 v1；序贯 A/B，没有单独做“ROI + 原始 prompt”；所有结果仍受 R3 标签口径与 512px 宽脱敏图限制。
