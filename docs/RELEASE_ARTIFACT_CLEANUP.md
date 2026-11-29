# 发布产物自动清理

## 问题

每次发版会生成：

```text
C:\Users\Administrator\jinbao-build-XXXX
C:\Users\Administrator\jinbao-out-XXXX
C:\Users\Administrator\jinbao-dist-XXXX
```

每个版本约 165 MB；60 个版本累积约 9.5 GB。

## 脚本

```powershell
powershell -NoProfile -ExecutionPolicy Bypass `
  -File tools/desktop-release/cleanup-build-artifacts.ps1 -Keep 2
```

默认：

- 保留最新 2 个版本；
- 删除更早的 build/out/dist；
- 自动执行 `git worktree prune`；
- 不删除 `jinbao-deliver`、源码、当前安装版本。

预览：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass `
  -File tools/desktop-release/cleanup-build-artifacts.ps1 -Keep 2 -Preview
```

## 发布流程

每次 build + package + 上传完成后执行一次：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass `
  -File tools/desktop-release/cleanup-build-artifacts.ps1 -Keep 2
```

这样只会保留当前版本和上一版本，避免再次堆积。