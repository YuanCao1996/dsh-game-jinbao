# 独立桌面版 0.3.81

发布：2026-11-29（CST）
重点：修复用户任务连续 413、云端建议全部失败。

## 诊断

用户上传的诊断显示 37 次 task_failed，全部是：

```text
httpStatus 413
elapsedMs 1-3
```

第一轮任务成功，之后所有 equipment/advice 任务都在 1-3ms 内失败，说明不是网络或模型超时，而是客户端 `cloudContext` 的本地上下文预算：

```text
Current facts exceed the bounded context budget
```

原预算只有 24,000 字节；用户对局中装备、事件、聊天上下文增长后超过预算，于是每次都本地 413。

## 修复

- 客户端上下文预算从 24,000 提高到 56,000 字节；
- 仍低于服务端 64,000 的上限和网关 70,000 的请求上限；
- 保留事件/偏好裁剪逻辑；
- 更新上下文预算测试。

## 验证

- cloud-agent / long-match / battle-chat 测试 13 项通过。