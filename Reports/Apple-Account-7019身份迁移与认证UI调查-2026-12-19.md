# Oreki-Desktop Apple Account `AKAuthenticationError -7019` 调查

日期：2026-12-19（Asia/Shanghai）
范围：macOS Sequoia 15.8.3、OpenCore SMBIOS 迁移、AuthKit/Apple Account 登录。报告依据本机已保存日志、私有 EFI 历史快照及用户补充；不包含真实 UUID、序列号、MLB、ROM、MAC、账户标识或认证秘密。

## 结论与验收

- `-7019` 没有可查到的 Apple 官方错误码定义。精确检索错误码和日志中的认证流程字段，也没有找到可复现的权威错误码映射。不能单凭这个数字推断 UUID 冲突。
- 本机日志将失败定位在 Apple Account 二次验证 UI/握手阶段。一次 System Settings 流程由用户退出验证码选择后结束，记录 `User elected to escape before handshake completed` 和 `We did not capture a code`。之后 App Store 流程进入服务端的 `trustedDeviceSecondaryAuth` 分支，读取受信任电话和 IDS 证书信息失败（`-7027`），约 30 秒后 server UI 以 `-7019` 失败。
- 用户补充账户绑定手机号，但错误发生在验证码页面出现之前。故当前问题不是已提交验证码被拒绝；手机号绑定也不证明 AuthKit 已成功展示该号码或短信选项。
- Apple Account 当前仍未登录；App Store 账户识别与重启后的登录保持尚未验收。修复网络路径和 ROM 只修复了本机前置条件，未解决账户侧认证 UI 故障。

## 设备身份迁移核验

检查了只读挂载的活动 EFI、当前 IORegistry 与可找到的私有历史 EFI 快照：

| 检查项 | 结果 |
|---|---|
| 早期与当前 SMBIOS | 已存 J/M/K 快照为 iMacPro1,1；后续 N/O 及当前配置为 Macmini8,1 |
| Mac mini SystemUUID | 当前 Generic 值与本次运行的 `IODeviceTree:/efi/platform` `system-id` 相符 |
| 跨 SMBIOS UUID 重复 | 在现存 iMac 配置快照中未发现当前 Mac mini UUID；历史快照不覆盖所有从未保存的 EFI，因此不能证明绝无历史重复 |
| SystemSerialNumber、MLB | 当前运行系统与活动配置相符；历史 Mac mini 与 iMac 快照使用不同值，报告不输出实际值 |
| ROM | 此前发现与 `en0` MAC 不匹配；2026-12-18 已改为匹配 `en0` 的 6 字节值，后续 OpenCore 启动日志记录该值成功设置。实际值不公开 |
| NVRAM | 当前树中活动 `system-id` 来自当前 Generic；只读查询未发现旧 MLB/ROM/序列号或旧 system-id 残留。启动卷 `previous-system-uuid` 属于卷启动元数据，不能据此认定为旧 SMBIOS 身份 |
| Hardware UUID | `IOPlatformUUID` 与 OpenCore Generic `SystemUUID` 是不同字段；不能因二者文本不相等就判定 Generic UUID 沿用旧值 |
| Macmini8,1 | Apple 将 2018 Mac mini 列入 Sequoia 兼容机型；当前主机上没有证据将此型号与 `-7019` 联系起来 |

就现有证据，**SMBIOS 切换时沿用旧 SystemUUID 的假设未获支持**；设备身份冲突的可能性低于 AuthKit/服务器二次验证 UI 初始化问题。尚不能直接查看 Apple Account 设备列表或服务器记录，因此也不能声称已排除 Apple 服务器端注册问题。

## 已完成的修复与实验结果

1. **ROM 校正**：ROM 从与 `en0` MAC 不同的值改为 `en0` MAC。变更经备份并只改 ROM；之后 ROM 在配置和启动日志中一致。修正后 System Settings 仍遇到验证码流程中止，App Store 仍进入二次验证 UI 错误。因此 ROM 错配是真实配置问题，但不是已证实的 `-7019` 根因。
2. **代理网络排查**：2026-12-18 代理路径曾出现 `gsa.apple.com` TLS EOF 及 Apple ID 请求超时（`-7005` / `NSURLErrorDomain -1001`）；关闭代理后直连 TLS 恢复。2026-12-19 对 `gsa.apple.com`、`appleid.apple.com` 的直连和本地代理非认证探测均完成 TLS 并收到 HTTP 响应。HTTP 404/403 是非认证根路径探测结果，只证明传输可达，不证明认证可用。
3. **错误码分流**：先前 `-7005` 是网络请求超时，`-7019` 是 server UI/二次验证流程结果；二者不能混为一谈。`CVE-2017-7019` 则是旧版 WebKit 漏洞编号，与 AuthKit 错误无关。
4. **防重复验证**：未在 2026-12-19 再次发起登录。重启后短时间 AuthKit 查询没有新认证事件；用户级 MobileMeAccounts 中 AccountID 数为 0。
5. **重启后认证组件与服务状态（2026-12-19 16:51 CST）**：当前图形登录会话中的 `akd`、`accountsd` launch agents 均处于运行状态；系统级 `akd` 以按需方式未运行，符合其可由 XPC 请求唤醒的配置。最近 30 分钟没有新的 AuthKit/Accounts 认证错误记录，与未发起登录一致。Apple System Status 实时数据未列出 Apple Account、iCloud Account & Sign In、App Store 的在途事件。此结果只能说明当前没有公开的全局服务事件、且本地代理已加载；不能排除账号级限制、请求阶段特定的服务器故障或 AuthKit 后端异常。
6. **相似社区案例对照**：2026-10-26 一篇 ThinkPad X250/Monterey 个人记录称 System Preferences 登录出现 `-7019`，随后先通过 App Store 的“账户尚未用于 App Store”审核流程并成功登录 iCloud。该案例没有公开完整认证日志，也没有证明 UUID/SMBIOS 是因素，证据等级为单机轶事。Oreki-Desktop 已记录过实际 App Store 登录尝试，并进入 `trustedDeviceSecondaryAuth` 后在取受信任电话/IDS 证书阶段报 `-7027`，与“仅缺少 App Store 首次审核”的案例前提不同；不建议把该案例当作重复 App Store 登录的理由。

## 最小后续路径

1. 保持当前 Mac mini 身份组，不换 UUID、序列号、MLB 或 ROM，不清 NVRAM。当前设备树身份一致，没有证据证明重置会修复 server UI。
2. 避免重复登录。若确需再试，由账户持有人在一次受控尝试前记录准确时间，并在其后立即采集同一时间窗 `akd`、App Store/System Settings 日志，重点读取 `-7027` 周边 underlying error、phone information fetch、IDS cert fetch、server-driven auth action 与网络状态。
3. 用户已有绑定手机号；若验证 UI 出现，选择受信任号码完成 Apple 正常验证。若仍在 UI 出现前失败，以具体日志向 Apple Support 反馈“受信任手机号已绑定、macOS 未显示验证码 UI、AuthKit server UI 失败”，并由账户持有人核对账户安全/恢复状态。
4. 只有在取得新证据显示 Apple 服务器拒绝设备身份或当前身份字段实际混杂时，才评估重建完整 Mac mini 身份组；若执行，先备份整个 EFI 与现配置，保留旧组回滚点，并避免一次只改 UUID。

## 关键脱敏证据

```text
2026-12-18 22:55  akd: AKAuthenticationError -7019
                  User elected to escape before handshake completed
                  We did not capture a code

2026-12-18 23:15–23:17  ServerDrivenSecondaryAction: trustedDeviceSecondaryAuth
                        Failed fetching phone information ... -7027
                        Failed to fetch IDS cert info ... -7027
                        ~30 seconds later: server UI ... -7019

2026-12-18 23:11:53  -7005 -> AppleIDAuthSupport Code 6
                    -> NSURLErrorDomain -1001 (request timeout; proxy active)
```

上述为已有私有日志的脱敏摘录；没有原始认证令牌、设备身份值或账户数据。更完整的逐事件材料见本仓库已有报告：

- [Apple Account 旧设备验证码流程](Apple-Account-2FA验证码阻断-2026-12-18.md)
- [代理网络路径差异](Apple-Account-代理网络路径验证-2026-12-18.md)
- [关闭代理后仍停在二次验证](Apple-Account-关闭代理后2FA仍阻断-2026-12-18.md)
- [ROM 与 en0 校正及 App Store 路线](ROM-en0修复与Apple-Account-AppStore路线-2026-12-18.md)

## 参考资料

- [Apple：登录 Apple Account](https://support.apple.com/en-us/111001)
- [Apple：System Status](https://www.apple.com/support/systemstatus/)，检查时间：2026-12-19 16:51 CST；Apple Account、iCloud Account & Sign In、App Store 均未显示事件。
- [ThinkPad X250 黑苹果个人记录（2026-10-26）](https://dwp.my.id/blog/2026/hackintosh-thinkpad-x250-monterey/)，报告 `-7019` 后完成 App Store 首次账户审核并登录 iCloud；仅作为低等级社区对照，和本机已观测到的 `-7027` 受信任电话/IDS 获取失败并不等价。
- [Apple：Apple Account 恢复流程](https://support.apple.com/en-us/118574)
- [Apple：查看 Apple Account 设备列表](https://support.apple.com/en-ie/102649)
- [OpenCore 官方配置参考：PlatformInfo/Generic](https://raw.githubusercontent.com/acidanthera/OpenCorePkg/master/Docs/Configuration.pdf)
- [Acidanthera：Hardware UUID 注入讨论 #711](https://github.com/acidanthera/bugtracker/issues/711)
- [Dortania：修复 iMessage 和 Apple 服务](https://dortania.github.io/OpenCore-Post-Install/universal/iservices.html)
- [SideStore 非官方协议实现：设备二次验证与短信验证分支](https://github.com/SideStore/apple-private-apis/blob/master/icloud-auth/src/client.rs)。仅用于解释日志字段，不代表 Apple 官方错误码定义或认证绕过方案。
- [NVD：CVE-2017-7019](https://nvd.nist.gov/vuln/detail/CVE-2017-7019)，与本机 AuthKit `-7019` 无关。

## 状态

**未解决 / 未通过验收。** 已修复 ROM 与网络路径前置问题，当前设备身份配置自洽；账户登录本身仍停在 2FA server UI 初始化阶段。需要新的单次受控复现日志或 Apple 账户侧核查，才能确认剩余根因。
