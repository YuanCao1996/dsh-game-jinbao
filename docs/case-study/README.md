# Case Study 案例库（328 个逐例）

**入口：<https://yuancao1996.github.io/dsh-game-jinbao/case-study/>（`docs/case-study/index.html`）**

"不是看谁第一，是看每一张图、每一条回答到底错在哪。" 一页摊开：

| 任务 | 来源 | 逐例 | 内容 |
|---|---|---:|---|
| 状态识别（修正版） | R7 148 帧 / 2,960 次 | 148 | 已去重 R6 重复帧 `lol_cs05`；10 模型 × 2 轮预测；可筛状态/端/错题 |
| 强化符文 | R7 118 例 / 2,360 次 | 118 | 118 张原图本次补入 `round7.../images/augment/`；三选一真值 + 两轮输出 |
| 装备识别 | R7 5 例 / 100 次 | 5 | rec3 2 例 + hover 3 例；LoL 商店 |
| HUD 读数 | R8 20 例 / 400 次 | 20 | 8 字段命中；逐模型错在 kda.d / score / level 等 |
| 英雄识别 | R8 7 例 / 49 称号 / 140 次 | 7 | 称号、别名、多输出、非法 JSON |
| 决策建议 | R8 10 情境 / 50 回答 / 150 裁判票 | 10 情景 | 5 候选回答 + 3 裁判断言/评分；R9 4 情景叠加 20 条作者参考 + 校准票 |
| LoL SR 状态 | R9 20 帧 / 400 次 | 20 | teamfight/laning/dead/augment/shop；**纯 jungle 0**；2 帧野区团战单列 |

**旧页**：R4 147 张完整逐图 Case Study、R6 149 张首版（含重复帧，仅归档）、R5 报告案例、R1–R3 历史内部轮次；入口在页尾 `#legacy`。

## 边界（页内也写着）

- **不新增实验数字**：所有预测/真值/分数来自各轮 `raw`；分数仍以各轮 REPORT 为准。不是统一总分榜。
- R7 状态用 `round7_state_results.json` 的 148 帧调用；R6 首版 149 帧只作历史。
- R8 决策未人工校准；R9 作者参考是 AI 单标注、in-sample、4 情境，**不是独立人工金标**；不重排模型名次。
- LoL SR：20 帧来自 2 个 SR 会话；laning 仅 2 帧；**纯 jungle 0**；2 帧红 buff 野区团战标 `teamfight` + `zone=jungle`；不并入 R6 148 帧。
- R7 强化 118 张原图此前未在公开仓库；本次补入（R7 REPORT 已同步更新）；R7 强化/装备仍是 pilot。
- 页面 328 个 `<details>` 默认折叠，按难度排序的区最易错在最前；图片 `loading=lazy`。

## 文件

- `index.html`：案例库（由 `source/build_case_study.py` 生成；CSS 内联）。
- `source/build_case_study.py`：读取各轮 `raw/` 与清单生成；不调用模型、不改数据。
- 关联：全部轮次总览 `../overview/`；评测索引 `../benchmarks/README.md`；各轮 raw 仍在各自包里。
- 本地重建路径按环境调整 `WT`；本页相对引用均以 `docs/case-study/` 为基准（`../benchmarks/...`、`../overview/`）。
