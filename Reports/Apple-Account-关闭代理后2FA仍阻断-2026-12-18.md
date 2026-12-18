# 关闭代理后 Apple Account 仍停在受信任设备二次认证（2026-12-18）

## 结论

- 用户暂停 Clash/系统代理后，网络路径已恢复：`gsa.apple.com` 的默认与直连探测都完成 TLS；App Store 也能建立 TLS 连接，不再出现此前 `NSURLErrorDomain -1001` 的代理超时。
- 但 23:15–23:17 的 App Store 登录仍未成功。`akd` 记录：
  - `Trying to show server UI for the response.`
  - `ServerDrivenSecondaryAction ActionKey=...trustedDeviceSecondaryAuth`
  - `Failed fetching phone information for server UI delegate: Error Domain=AKAuthenticationError Code=-7027`
  - `Failed to fetch IDS cert info: Error Domain=AKAuthenticationError Code=-7027`
  - 30 秒后 `Request to show server UI came back with error: Error Domain=AKAuthenticationError Code=-7019`、`Server UI did not complete auth successfully`，随后 `Attempting to show login error: -7019`。
- 用户此前已说明 22:55 的验证码提示来自旧设备，且无法提供该验证码；当前 App Store 路线再次停在受信任设备二次认证。**网络/ROM 问题不是唯一根因；2FA/受信任设备仍是直接阻塞。**
- 当前仍未登录 Apple Account（账户计数 0）；应停止重复登录尝试，避免账户风控。Agent 不索取密码、验证码、恢复密钥或会话令牌，也不绕过 2FA/设备信任。

## 当前网络与系统状态

| 项目 | 值 |
|---|---|
| 系统代理 | 用户已关闭 HTTP/HTTPS/SOCKS 代理；当前均为 0 |
| `gsa.apple.com` | 系统代理关闭后，默认/直连均 TLS 正常，返回 Apple HTTP 响应 |
| App Store | 运行中；23:15–23:17 尝试登录未成功 |
| Apple Account | 未登录（`MobileMeAccounts` 0 个 AccountID） |
| macOS | 启动 23:04:49，1 个 console 用户；配置 `b2ef…`（ROM=en0 MAC）；蓝牙单项配置；itlwm 未加载 |
| 诊断计数 | `gpuRestart=20`、`Kernel panic=15`、`logd=12`；当前无新增重启 |

## 下一步（需用户本人）

1. 确认账户是否还有可用的受信任设备或受信任电话号码。若有，请在登录提示中选择该验证方式；若没有，只能使用 Apple Account 恢复流程。
2. 在取得可用验证方式前不再重复尝试；不要把验证码、密码或恢复密钥发给 Agent。
3. 登录成功后，验证系统设置中的 Apple Account 状态、重启保持以及用户实际需要的 iCloud 服务；这一步仍未完成。
4. 若确认账户无法完成 2FA/恢复，Apple Account 只能保持阻塞，不应以更换 SMBIOS/序列号/MLB 或绕过安全机制代替用户认证；可继续其他 P0（AirportItlwm 原生 Wi-Fi 验证、#41）。

## 来源

- 用户 2026-12-18 23:12 App Store 登录错误截图（私有；报告不复制账号或密码）
- 本机 `akd`/App Store 日志（23:13–23:17）与网络探测结果

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
