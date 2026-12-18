# Apple Account 初始系统侧诊断（2026-12-18）

## 当前状态与结论

- 本机目前没有已登录的 Apple Account：`MobileMeAccounts` 中未检测到 `AccountID`；未观察到可用于定位登录失败的用户错误码。
- 22:04 只读检查：系统时间 22:04 CST，时区 Asia/Shanghai，网络时间 On；`akd` 进程运行；默认路由经 `en0`；系统代理设置启用 HTTP/HTTPS/SOCKS 代理（Clash Verge 相关）；`https://gsa.apple.com`、`https://appleid.apple.com`、`https://iforgot.apple.com` 均获得 Apple 服务器响应（HTTP 404/403/401），至少说明当前路径的 DNS、TCP 和 TLS 到达 Apple 端点。
- 约 30 分钟 `akd` 窄条件日志未发现登录失败错误：仅见重启后的 XPC 重连和 `LocalDataTask` 的正常/空错误记录。该结果**不能**证明 Apple Account 登录正常，只是当前没有用户登录尝试留下的错误证据。
- **本章不能据此归因，也不能宣称 Apple Account 已可用。** 实际登录、双重认证和设备信任必须由用户本人完成；Agent 未尝试输入或索取任何密码、验证码或恢复密钥。

## 已核实条件

| 项目 | 结果 |
|---|---|
| 系统/时间 | macOS 15.8.3 (24H241)；22:04 CST；时区 Asia/Shanghai；网络时间 On |
| 网络路由 | 默认路由经 `en0`（192.168.31.1）；有线链路在线 |
| 代理 | HTTPEnable/HTTPSEnable/SOCKSEnable=1；未修改代理配置 |
| Apple 端点 | gsa.apple.com、appleid.apple.com、iforgot.apple.com 收到 Apple HTTP 响应；无 TLS/DNS 直接失败 |
| `akd` | 运行（PID 527 本轮启动后）；近 30 分钟无明确登录失败错误 |
| 账户状态 | `MobileMeAccounts` 无 AccountID；未检测到已登录账户 |
| 安全状态 | 未改 SMBIOS/序列号/MLB/ROM；未绕过双重认证/激活锁；未读取或记录凭据 |

## 未完成的验证

- 尚未执行用户本人的 Apple Account 登录尝试，因此没有具体错误码、失败阶段或安全验证提示。
- 尚未验证重启后登录状态保持。
- 尚未按用户实际需求核对 iCloud Drive、查找、照片等核心服务状态；未开启任何服务。
- 代理路径与直连路径对 Apple Account 登录的实际影响尚未区分；不得仅凭端点可达或代理开启推断受阻原因。

## 下一步（需用户参与）

1. 请用户在本机系统设置中亲自尝试一次 Apple Account 登录；如失败，记录显示的阶段/错误码即可，不要提供密码、验证码、恢复密钥或令牌。
2. 根据该次真实错误再区分账户安全验证、设备信任、2FA、代理/TLS、时间/DNS、SMBIOS/平台身份等因素；必要时只用 `--noproxy` 或临时直连做网络对照，不改网络配置、不在证据不足时更换 SMBIOS。
3. 登录成功后验证重启保持及用户实际需要的 iCloud 服务；未启用项注明不适用，不强行开启。
4. 在此期间继续推进 P0-2（Wi-Fi）及已有 P0-1 研究；完整应用适配继续暂停。

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
