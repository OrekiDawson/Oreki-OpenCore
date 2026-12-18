# iServices 前置检查、ROM 修正与 App Store 优先登录路线（2026-12-18）

## 结论

- 根据用户提供的两份资料复核 Apple Account/iServices 前置条件：
  - `en0` 为 Ethernet 且 `IOBuiltin=Yes`（已确认）；
  - 时间、时区、网络时间、默认路由正常；
  - NVRAM 可读；
  - **`PlatformInfo/Generic/ROM` 原来为另一个 6 字节值，与 en0 MAC 不一致**（具体值仅保留在私有备份/原始配置中）。
- 资料中的 iServices 文档要求 ROM 与所选网卡 MAC 对应；另一篇博客在相同 `AKAuthenticationError -7019` 情况下，保持 en0/ROM/时间正确后，通过**先登录 App Store 并接受条款**，再让系统设置中的 iCloud 跟随登录。
- 已获得用户明确授权，**只修改 ROM 为 en0 MAC**，完整备份后重启验证。未修改 SMBIOS、SystemSerialNumber、MLB、SystemUUID，未清空 NVRAM。
- 当前配置 SHA-256 为 `b2ef20f1e4ce6d40428b0ce6dc951467357bbab0a94c950da3e4b58fa0e12e91`；23:04:49 启动 macOS，1 个 console 用户；NootedRed 0.8.10、蓝牙三件套加载，itlwm 未加载；`gpuRestart=20`、Kernel panic=15、logd=12。
- 已打开 App Store，等待用户本人先尝试 App Store 登录；Apple Account 仍未登录，故本项尚未验收。用户 22:55 的失败记录仍保留在 `Apple-Account-2FA验证码阻断-2026-12-18.md`：当时系统要求旧设备验证码，用户选择“没有验证码”，AuthKit 记录 `-7019` 并记录 `User elected to escape before handshake completed`。ROM 修正和 App Store 路线可能改善 -7019，但不能替代用户可用的 2FA。

## 23:07 系统设置复测

- ROM 修正与重新启动后，23:07 日志再次出现 `AKAuthenticationError -7019`（Piggybacking / Server UI），随后仍是 `User elected to escape before handshake completed`、`We did not capture a code`。
- 用户确认这次仍是在 **System Settings** 中登录，尚未在 App Store 内点登录。因此 ROM 修正没有消除 2FA/旧设备验证码条件；资料建议的 **App Store 首次登录并接受条款** 路线尚未实际执行，不能据此判定该路线失败。
- 下一步需用户在 App Store 先登录；若 App Store 也要求旧设备验证码而用户无法提供，则只能使用受信任电话号码或 Apple Account 恢复，不能绕过 2FA。

## 检查与变更

| 项目 | 结果 |
|---|---|
| en0 | Ethernet，`IOBuiltin=Yes`，`IOPrimaryInterface=Yes`，驱动 LucyRTL8125；MAC 值不列于公开报告 |
| SMBIOS | Macmini8,1，SystemProductName 未改动；SystemSerialNumber/MLB 存在且长度正常；SystemUUID 存在 |
| 原 ROM | 与 en0 MAC 不一致（值已脱敏） |
| 新 ROM | 与 en0 MAC 一致（值已脱敏） |
| 变更 | 仅 `PlatformInfo/Generic/ROM` 改为 en0 MAC；其余身份字段、NVRAM、启动参数、ACL/安全设置未改 |
| 备份 | `/Users/oreki/Backups/Oreki-Desktop/rom-en0-20261218-2305/`：完整 EFI tar、变更前 config.plist、SHA256SUMS、CHECKPOINT |
| 校验 | OpenCore 1.0.8 `ocvalidate` 通过；启动后读回 ROM 与 en0 匹配 |
| 当前启动 | 23:04:49 macOS；1 个 console 用户；未锁屏；蓝牙单项配置 |

## 依据与下一步

- 用户资料：[DWP ThinkPad X250 Hackintosh：Login Apple ID 段](https://dwp.my.id/blog/2026/hackintosh-thinkpad-x250-monterey/) 明确记录 `AKAuthenticationError -7019` 和 `iForgot flow failed`，并在 en0 内建、ROM = en0 MAC、时钟同步的前提下，通过先登录 App Store、接受 App Store 条款后完成 iCloud 跟随登录。
- 另一份资料：[hnanoto/Hackintosh-and-Beyond-OpenCore-Post-Install iservices.md](https://github.com/hnanoto/Hackintosh-and-Beyond-OpenCore-Post-Install/blob/master/universal/iservices.md) 要求 en0 built-in、ROM 对应网卡 MAC、NVRAM 可用，并提醒新 Apple Account 可能需要更多条件。
- 下一步必须由用户本人操作：在已打开的 App Store 尝试登录，完成密码/双重认证/条款（如有）；之后检查 System Settings 的 Apple Account 是否同步。Agent 不输入凭据、不读取验证码。若 App Store 仍要求旧设备验证码而用户无该设备，需要改用受信任电话号码或 Apple Account 恢复流程，不能用 ROM 修正绕过 2FA。
- 若 App Store 登录失败，再检查 `akd` 日志、App Store 账户流程、NVRAM 和网络/代理路径；不轻易更改 SMBIOS/序列号/MLB，不擅自清 NVRAM。Apple Account 仍未收口。

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
