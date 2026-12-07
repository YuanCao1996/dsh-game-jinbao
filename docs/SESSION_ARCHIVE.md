# 对局归档与回放测试

目标：**对局越多，回归样例越多，覆盖越广**；但截图只抽样，日志和接口回放全量保留。

## 保留什么

每局结束后自动归档到本机 `D:/JinbaoData/test-sessions/<matchId>/`（不提交 Git）：

| 内容 | 位置 | 策略 |
|---|---|---|
| 原始对局日志 | `logs/lol-live-*.jsonl.gz` | **全量**（gzip） |
| 共享日志（语音/播报/界面/智能体动态等） | `logs/<name>.jsonl.gz` | 只保留本局时间窗口和本局 scope 的记录 |
| 抽样截图 | `screenshots/` | **每局最多 2 张** panel.jpg（含 meta.json） |
| 可回放接口记录 | `replay.json` | 事件流、模型播报输出、语音流水、智能体活动，全量 |
| 归档信息 | `archived.json` | 时间、英雄、模式、胜负、统计 |
| 总清单 | `../manifest.json` | 所有对局索引（按开始时间倒序） |

估算：每局约 0.3–0.5 MB（gzip 日志 + 2 张截图 + replay），100 局约 40 MB。

## 触发方式

1. **自动**：对局结束（GameEnd/PreEndOfGame）后悬浮窗进程延迟 8 秒自动归档；
2. **手动补档**：`npm run archive:sessions`（默认补所有已完成未归档对局），也支持：
   - `node tools/desktop-release/session-archive.mjs --since=2026-12-06`
   - `node tools/desktop-release/session-archive.mjs --match=lol-live-XXXX.jsonl`
3. 环境变量：`JINBAO_SESSION_ARCHIVE` 改归档根目录，`JINBAO_FRAMES_DIR` 改截图来源目录。

归档是幂等的：同一局重复调用会跳过（除非显式 `force`）。

## 回放测试怎么用

- `tools/shared/tests/session-archive.test.mjs`：归档模块本身的单元测试（压缩、抽样上限、清单、幂等）。
- `tools/dsh-onboarding/tests/archived-sessions.test.mjs`：读取本机归档，
  校验结构完整，并把历史“同一毫秒重复应用”的播报事件用**现行代码**回放，断言只保留一条。
  没有归档的机器上自动跳过，不影响其他环境。

以后新增“某局出过的问题”时，优先把该局的回放事件补成断言，而不是只靠手工复现。

## 隐私与保留

- 归档只在本机，含玩家昵称/对局日志，不要提交 Git 或上传；
- 目前不自动清理；需要时可以按 `manifest.json` 的时间做保留策略（例如只留最近 200 局）。
