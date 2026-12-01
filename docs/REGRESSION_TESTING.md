# 回归测试

## 命令

```powershell
npm run test:regression
```

包含：

- `tools/*/tests/*.test.mjs` 全部 Node 测试；
- 每组独立进程、`--test-concurrency=1`，避免端口/文件互相干扰；
- 单个测试 30 秒超时、单组 180 秒超时；
- 关键自检：card-watch、confirmation-countdown。

包含已知挂起用例的完整模式：

```powershell
npm run test:regression:all
```

## 当前状态

2026-12-01 首次全量运行发现基线并非全绿：

- `multikill-praise.test.mjs` 有一个用例会挂起，默认回归先用 `--test-skip-pattern` 跳过；
- `package.test.mjs` 的发布说明断言与当前 `release-notes.json` 不一致；
- 部分云端/overlay 用例存在真实超时。

这些属于已有测试债务，不代表新改动引入；修复前不要把它当作全绿门禁。