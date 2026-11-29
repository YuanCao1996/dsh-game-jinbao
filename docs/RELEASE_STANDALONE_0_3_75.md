# 独立桌面版 0.3.75

发布：2026-11-29（CST）
重点：设置页一键上传诊断记录。

## 功能

- 设置 → 维护与诊断新增“上传诊断记录”；
- 上传的是脱敏诊断：不含聊天正文、玩家名、截图、凭据；
- 服务端按账号隔离保存，自动保留最近 20 份、30 天清理；
- 上传成功返回诊断编号，可发给客服定位。

## 实现

- 客户端新增 `POST /api/diagnostics/upload`：
  - 使用当前官方账号 token；
  - 上传 `diagnostics.export()` 加版本/平台元数据；
  - 最大 12MB。
- 网关新增 `/desktop/agent-preview/diagnostics`：
  - 需要账号授权与限流；
  - 保存到 `/var/lib/jinbao-desktop/diagnostics-uploads/<owner>/`；
  - 文件权限 0600。

## 验证

- 真实上传：本机上传 61KB，服务端保存成功，返回编号；
- 上传文件不含玩家名、Bearer、私有 match ID；
- 客户端单元测试通过；
- 本机已安装 0.3.75。