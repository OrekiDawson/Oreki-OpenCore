# Apple Account 登录在旧设备验证码阶段中止（2026-12-18）

## 结论

- 2026-12-18 22:55 用户在系统设置发起 Apple Account 登录。系统要求输入**旧设备的验证码**；用户选择“没有验证码”后出现“验证失败 / 发生未知错误”。
- `akd` 日志与这一操作一致：22:55:08 记录了 `AKAuthenticationError Code=-7019`，发生在 `Piggybacking / Server UI` 流程；随后是 `User elected to escape before handshake completed`、`We did not capture a code`、`Attempting to show login error -7019`。该错误出现在用户退出验证码流程之后。
- 因此本轮的直接阻塞是 **2FA 的旧设备验证码不可用**，不是已经证明的网络、DNS、TLS 或密码错误；也没有证据表明是 SMBIOS/平台身份故障。不能把 -7019 单独解释为未知系统故障。
- 当前账户仍未登录；Apple Account 验收未通过。按要求，Agent 不索取密码、验证码或恢复密钥，也不绕过双重认证、设备信任或激活锁。

## 日志证据（22:55）

| 时间 | 日志 |
|---|---|
| 22:55:08.629 | `akd`: Request to show server UI came back with error: `AKAuthenticationError Code=-7019` |
| 22:55:08.629 | `akd`: Server UI did not complete auth successfully! Error: `-7019` |
| 22:55:08.631 | `akd`: Piggybacking escape hatch server UI finished, with error: `-7019` |
| 22:55:08.631 | `akd`: Passwordless token not found on server response |
| 22:55:08.631 | `akd`: User elected to escape before handshake completed |
| 22:55:08.631 | `akd`: We did not capture a code, completing with escape results |
| 22:55:08.631 | `akd`: Attempting to show login error: `-7019` |
| 22:55:08.708 | `System Settings` 显示错误表单（用户截图中的“验证失败 / 发生未知错误”） |

用户在确认中说明：“让我输旧设备验证码，我点了没有验证码”。此前只读检查确认：系统时间、时区、网络时间、默认路由和代理状态正常，Apple 端点可到达，`akd` 运行；网络可达不等于账户登录成功。

## 下一步（需要用户本人）

1. 若仍有可用的受信任设备或受信任电话号码，请在 Apple Account 的 2FA 页面选择另一验证方式（发送短信/语音验证码，或在仍登录的 Apple 设备上批准）；Agent 不接触验证码。
2. 若旧设备已无法使用、也没有可用受信任电话号码，只能走 Apple Account 恢复流程；不能在 Mac 上绕过双重认证或设备信任。
3. 在取得可用验证码之前，不重复盲目登录尝试，避免触发账户风控；失败一次已足够定位到 2FA 流程。
4. 登录成功后仍需用户本人确认重启保持与所需 iCloud 服务；本报告不宣称 Apple Account 已收口。

## 当前系统

- 当前 macOS 启动 22:52:01；蓝牙单项配置 `b11a…` 已恢复，`itlwm` 未加载；1 个 console 用户，未锁屏。
- 当前 `gpuRestart=20`、`Kernel panic=15`、`logd=12`；来自此前 itlwm 失败窗口的报告已保留，当前未新增重启。
- 本轮未修改 SMBIOS、序列号、MLB、ROM、BIOS、网络代理或安全设置；未索取或记录任何凭据/验证码。

## 参考

- 用户 2026-12-18 22:55 的 Apple Account 错误截图（私有附件）
- 本机 `akd` 统一日志 22:54:30–22:56:30（私有原始日志；此处只摘录脱敏字段）

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
