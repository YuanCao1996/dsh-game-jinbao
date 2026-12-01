# 截图回归测试

## 截图库（本机，不提交 Git）

| 来源 | 数量 |
|---|---:|
| `augment-frames` 海克斯面板 | 949 |
| `handoff/shots` 带 augment 标记的真实截图 | 597 |
| `overlay-diagnostics` 关闭/动画帧 | 386 |
| `highlights` 局内截图（负样本） | 289 |
| `Pictures/Screenshots` 桌面/加载/选人等截图（负样本） | 110 |
| 合计 | **2,331** |

## 命令

```powershell
npm run test:screens               # 默认：均匀抽 20 张
npm run test:screens:all           # 全部 augment 面板
npm run test:screens:transitions   # 加入关闭动画帧
npm run test:screens:negative      # 加入局内/桌面负样本
npm run test:screens:everything    # 全部来源
```

每张生成：

```text
1280x720 / 1600x900 / 2560x1440
```

与 1920×1080 原图比较卡牌数量、卡名集合，不逐像素比较。

## 已做 OCR 修复

1. 所有输入统一缩放到 1920 宽再 OCR；
2. 高亮/悬停卡片漏读时，对缺失 slot 做局部放大 OCR 兜底。

## 当前抽样结果

- 默认 augment 抽样 20 张：**19 pass / 1 fail**；
- 加入负样本后抽样 20 张：**19 pass / 1 fail**。

剩余失败集中在低分辨率下的个别卡片漏识别，例如：

```text
20261128-213000-095  panel.jpg
1280x720 下结果不一致
```

截图回归已经能真实复现窗口化、缩放、悬停高亮和负样本误报问题。