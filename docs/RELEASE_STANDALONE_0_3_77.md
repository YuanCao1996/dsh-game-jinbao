# 独立桌面版 0.3.77

发布：2026-11-29（CST）
重点：修复诊断上传按钮没有真正发起 POST。

## 问题

0.3.75/0.3.76 的“上传诊断记录”按钮调用本地接口时没有传 body，`api()` 按 GET 发送，而服务端只接受 POST，所以点击后没有上传文件。

## 修复

- 按钮改为 `POST /api/diagnostics/upload`；
- 服务端已收到真实上传并保存（测试 71,841 字节）；
- 保留简化后的单按钮诊断页。

## 诊断发现

- 当前启动 45 条事件，0 任务失败，0 写入错误；
- 1 条 `overlay_heartbeat_stale` 告警：overlay 进程实际在运行、capture-host 心跳正常，属于旧 `overlay-health.json` 未持续更新导致的误报；
- 大量 `coach:skip no_live_match` 因为测试时没有进行中的对局，正常。