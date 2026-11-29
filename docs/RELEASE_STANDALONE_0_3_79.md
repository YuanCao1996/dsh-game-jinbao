# 独立桌面版 0.3.79

发布：2026-11-29（CST）
重点：修复海克斯识别后无法自动点击。

## 问题

0.3.74 加入四卡支持时，`card-watch.ps1` 的主循环新增了动态 `-CardCount`，但漏了默认值初始化。collector 传入 `-CardCount 3` 后，闭包里的 `$cardCount` 仍为空，`Get-JinbaoCardFrame` 拿到 0 张卡，于是每轮：

```text
augment_pick_undecided reason=no-frame frames=0
```

识别出了三张卡，但没有抓帧，无法判定玩家点了哪张。

## 修复

- `$cardCount` 默认初始化为 3；
- 卡名必须命中本地强化名录；
- 移除四卡 OCR 缓存对三选一的污染；
- 四选一由完整画面检测 4 个名录内卡名。

## 验证

- card-watch 自检：三卡判定、四卡判定、面板关闭、静止、开局动画 全部通过；
- 实时抓帧：44 帧 / 3.1 秒，不再 `no-frame`；
- 33 项强化相关测试通过。