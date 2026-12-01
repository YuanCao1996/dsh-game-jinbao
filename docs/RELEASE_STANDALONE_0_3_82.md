# 独立桌面版 0.3.82

发布：2026-12-02（CST）
重点：真实截图回归 + 低分辨率/高亮卡 OCR 修复。

## 截图回归

本机真实截图：

- `augment-frames`：949 张；
- `overlay-diagnostics`：386 张；
- 默认 20 张抽样：**18 pass / 2 fail**。

命令：

```powershell
npm run test:screens
npm run test:screens:all
npm run test:screens:transitions
```

## OCR 修复

- 所有输入统一缩放到 1920 宽再 OCR，改善 1280/1600/2560 窗口化漏卡；
- 对高亮/悬停卡片缺失的 slot，做局部放大 OCR 兜底。

## 验证

- 修复前默认抽样 16 pass / 4 fail；
- 修复后 18 pass / 2 fail；
- 剩余两例为低分辨率长尾，需要继续做标题对比度/位置自适应。