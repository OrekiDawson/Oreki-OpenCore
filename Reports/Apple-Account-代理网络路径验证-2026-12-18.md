# Apple Account 登录的代理/直连网络差异（2026-12-18）

## 结论

- ROM 修正后，用户按资料改在 App Store 登录。23:12 的 App Store 登录界面显示“无法验证你的身份。请检查网络连接后重试”；当前仍无已登录 Apple Account。
- `akd` 23:11:53 记录：`Error Domain=AKAuthenticationError Code=-7005`，底层为 `com.apple.AppleIDAuthSupport Code=6`，再底层为 `NSURLErrorDomain Code=-1001`（请求超时）；App Store 同时出现 `AMSErrorDomain Code=1`、请求超时和 bag/处理数据获取失败。
- 网络对照（只读测试）：
  - 系统代理启用时：HTTP/HTTPS/SOCKS 均指向 `127.0.0.1:7897`；`curl https://gsa.apple.com` 出现 `TLS connect error: unexpected eof while reading`；
  - `curl --noproxy '*'` 访问 `gsa.apple.com`、`appleid.apple.com` 可完成 TLS 并收到 Apple 的 HTTP 响应；
  - 用户按选项暂停 Clash/系统代理后，`HTTPEnable/HTTPSEnable/SOCKSEnable` 均为 0，`gsa.apple.com` 的默认与直连探测都返回 Apple 的 404（TLS 正常）。
- 因此，**当前 App Store 登录验证失败至少受代理路径网络故障影响**，不能把它归为纯密码或 2FA 失败；但 22:55 的旧设备验证码流程（`-7019`，用户选择“没有验证码”）是另一个独立阻碍，网络修复后仍需用户实际完成 2FA。
- 当前未登录；下一步应先在代理关闭状态下由用户在 App Store 重试一次。Agent 不输入凭据，不改网络（本次代理关闭由用户完成，仅记录状态）。

## 证据时间线

| 时间 | 事件 |
|---|---|
| 22:55 | System Settings 登录出现旧设备验证码；用户选择“没有验证码”，`AKAuthenticationError -7019` |
| 23:04 | ROM 改为 en0 MAC 后启动（配置 `b2ef…`） |
| 23:07 | 用户仍在 System Settings 重试，仍为 `-7019`（未在 App Store 尝试） |
| 23:09–23:12 | 用户在 App Store 登录；`akd` 记录 `-7023`、`-7012`，23:11:53 出现 `-7005`（AppleIDAuthSupport Code 6 / NSURLErrorDomain -1001） |
| 23:12 | App Store 显示“无法验证你的身份。请检查网络连接后重试”；无已登录账户 |
| 23:13 | 代理启用时 `gsa.apple.com` TLS EOF；`--noproxy` 可 TLS 并返回 HTTP 响应 |
| 23:14 | 用户已关闭系统代理；`gsa.apple.com` 默认/直连均 TLS 正常并可返回 Apple 响应 |

## 解释与下一步

1. 在代理关闭状态下，用户再从 App Store 登录一次；若仍有验证码提示，按账户安全流程使用仍可用的受信任设备/电话号码或 Apple Account 恢复。
2. 登录成功后再检查 System Settings 的 Apple Account 是否同步、重启后是否保持；如失败，收集新的 `akd`/App Store 日志并用默认/直连对照确认是否仍为网络问题。
3. 代理是用户配置，是否继续保持关闭或仅对 Apple 域名绕过由用户决定；Agent 不擅自修改网络配置。不得通过改 SMBIOS/序列号/MLB 或绕过 2FA 制造登录成功。
4. 当前 Apple Account 仍未收口；P0-2 的 AirportItlwm 路线和 P0-1 #41 仍待继续。

## 来源

- 用户 2026-12-18 23:12 App Store 登录错误截图（私有附件；未在报告中复制账号、密码或验证码）
- 本机 `akd`/App Store 日志和网络探测结果（原始日志私有保存）

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
