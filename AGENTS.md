# 协作约定（给在本仓库工作的 agent）

## 一、发版必须经用户明确同意

- **未经用户当轮明确说「发版 / 发布 / 发吧」，不要构建发布包、不要上传、不要改线上 feed、不要安装更新。**
- 可以自主做：改代码、跑测试、本地构建做验证（不发布）、写文档、提交 commit。
- 准备发版时，先说明：改了什么、目标版本号、是否需要动服务端或 feed，然后**等用户确认**。
- 线上出事故时也一样：先报告现象、根因和方案；除非用户明确说「立刻修并发布」。

## 二、不要连带另一个会话的改动

- 仓库常有多个会话并行。提交时只 `git add` 自己的文件，不把别人未提交的改动带进 commit。
- 构建发布包时用干净 worktree（`git worktree add --detach <dir> HEAD`），避免把未提交的 WIP 打进包里。
- 若发现版本号被别的会话占用，先与用户确认再决定版本号。

## 三、动服务端要谨慎

- 改服务端文件前先备份（`cp x x.bak-<时间戳>`），改完跑语法检查、说明重启影响，再重启。
- 线上 nginx 配置追加用**无 BOM** 的 UTF-8；追加前先查是否已有同版本块，避免 duplicate location。

## 四、任何代码修改都必须跑全量测试

- 修改任何代码（`tools/**`、客户端、服务端脚本、测试基础设施）后，**必须**运行：
  - `npm run test:regression`（全部 Node 测试 + 关键 PowerShell 自检）
  - `npm run test:screens`（本机真实截图回归，默认抽样）
- **不允许只跑与本次改动相关的子集，再声称测试通过。**
- 发版前额外运行：
  - `npm run test:screens:everything`（全部本机截图来源）
- 测试失败时，不得直接提交或发版；必须先修复，或在回复中明确列出失败项并等待用户决定。
- 该规则适用于本仓库所有会话，不只当前对话。
- 本机截图库只在本地使用，不提交 Git；路径和命令见 `docs/REGRESSION_SCREENSHOTS.md`。

## 五、本地文件不上传

- 个人临时笔记、本机草稿、只给本机 agent 看的规则文件：不加入 git、不提交、不推送。
- 这类文件优先写进 `.git/info/exclude`（仅本机生效），不要为此改 `.gitignore`。

## 六、自测

- 自测要求以第四节为准：改任何代码都必须跑全量回归；下面是测试入口和排障说明。
- 入口（见 `package.json`）：

```powershell
npm test                       # node --test：dsh-onboarding + dsh-coach-server + jinbao-launcher
npm run test:generic           # game-observation + generic-game-assistant
npm run test:all               # 上面两个
npm run test:regression        # PowerShell 桌面端回归
npm run test:screens           # 真实截图回归（需 Windows + 游戏截图）
```

- **未挂进 npm script 的模块要手工跑**：`cloud-desktop`、`lol-companion`、`team-room`、`shared`、`eval`，例如
  `node --test tools/cloud-desktop/tests/*.test.mjs`。
- 整套跑不下来时，加 `--test-force-exit`（并在卡住时逐文件跑）定位挂起的用例；已知 `tools/dsh-onboarding/tests/multikill-praise.test.mjs` 会挂住不退出（2026-12-06 记录，待修）。
- 依赖没装齐时（`@deepseek-ai/*` 报 `ERR_MODULE_NOT_FOUND`）先 `npm ci --ignore-scripts --legacy-peer-deps`，不要把环境问题当成代码回归。
- 需要真机、游戏客户端或截图素材的用例，说明「未跑 / 跳过」及原因，不要假装通过。

## 七、提交 / MR 的 commit 备注

- 每条提交、以及 MR 里的 commit message，**必须写清两件事：日期时间 + 改了什么**。用中文写可以。
- 时间取本机时区（Asia/Shanghai），精确到分钟；写的是这次提交完成的时间，不是开工时间。
- 推荐格式（首行控制在 72 字以内，细节写正文）：

```text
[2026-12-06 21:45] fix(augments): 高亮卡标题补全

- 改了什么：<具体改动，逐条列>
- 为什么：<起因 / 线上现象 / 需求>
- 影响与验证：<受影响模块，跑了哪些测试>
```

- 只有时间、没内容（如 `update`、`fix bug`、`[2026-12-06] 修改`）不算合规；只写内容、没时间也不算。

## 八、默认走分支 + PR，不直推 main

- 除用户当轮明确说「直接推 main / 直推」外，任何改动（包括文档）都先建特性分支并推上去，通过 PR 合入 `main`；**不要 `git push origin main`**。
- 分支命名：`docs/<主题>-<yyyymmdd>`、`fix/<主题>-<yyyymmdd>`、`feat/<主题>-<yyyymmdd>`，也可沿用仓库已有的 `codex/…` 前缀；一个分支只做一件事。
- 推分支前先 `git fetch` 并 rebase 到最新 `origin/main`，确认只包含自己的改动；测试要求见第四节，commit message 仍按第七节格式写。
- PR 标题和正文写清：改了什么、为什么、影响与验证；没有 PR 覆盖的提交不要进 `main`。
- 不要强推已经推送过的共享分支；需要改写历史时先与用户确认。
- 确需紧急直推 `main` 时，先向用户说明理由并取得当轮明确同意，事后说明原因。
