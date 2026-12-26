# 全部轮次总览（R6–R9）

**入口：<https://yuancao1996.github.io/dsh-game-jinbao/>（`docs/overview/index.html`）**

一页看完 Round 6 → Round 9：时间线、各能力域当前有效结论、公开更正记录、R1–R5 早期索引、全部看板直达链接。**不是统一总分榜**，不重排模型，不把 pilot / AI 单标注 / 单帧状态当结论。

- 关联：**Case Study 案例库** `../case-study/`（328 个逐例：状态 148 修正版、强化 118、装备 5、HUD 20、英雄 7、决策 10 + R9 校准、SR 20；R4/R6 完整旧页直达）。
- `index.html`：总览页（由 `source/build_overview.py` 生成；不新增实验数字，所有数字来自各轮 REPORT / raw）。
- 根 `docs/index.html`：重定向到本页；R9 看板保留原 URL：`../benchmarks/round9-decision-calibration-2026-12-26/site/index.html`。
- 各轮看板直达：R6 / R7 / R8 / R9（见总览页底部或 `docs/benchmarks/README.md`）。
- 重建：`python3 source/build_overview.py`（输出路径按本地环境调整）。

**更新约定**：新增一轮时，先更新该轮报告与 raw，再改本页的“时间线 / 当前有效口径 / 更正记录 / 看板直达”，并同步 `docs/benchmarks/README.md` 与根 README。旧轮数字被替代时保留归档并标灰，不删历史。
