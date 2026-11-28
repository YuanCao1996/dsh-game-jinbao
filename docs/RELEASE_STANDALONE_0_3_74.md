# 独立桌面版 0.3.74

发布：2026-11-28（CST）
重点：支持海克斯大乱斗城邦事件的 4 选 1。

## 证据

城邦事件面板有 4 张卡：

![四选一面板](../augment-frames/20261128-230202-066/panel.jpg)

旧链路全部按 3 张写死：

- `Get-JinbaoCardRects` 只生成 3 个卡槽；
- `capture-augments.ps1` 只切 3 条标题带、只接受 slot 0..2；
- `augment-observer.mjs` 的 current/slots/pending/anchors 固定 3；
- `card-watch.ps1` 判定循环固定 3；
- 悬浮窗 `offers.slice(0,3)`。

## 修复

- 截图增加 4 卡标题条回退 OCR，输出 `cardCount=4`；
- observer 支持动态 3/4 槽位；
- card-watch 支持 4 卡几何、4 卡签名和点击坐标映射；
- 悬浮窗推荐显示“四选一”和 4 个候选；
- 保留真实鼠标点击确认和新面板识别。

## 验证

- 4 卡截图 OCR：titleLines slot 0..3 完整；
- observer 4 卡：输出 4 个 options；
- card-watch 自检：4 卡落在 slot2 时 picked=2；
- augments 测试 33/33 通过。