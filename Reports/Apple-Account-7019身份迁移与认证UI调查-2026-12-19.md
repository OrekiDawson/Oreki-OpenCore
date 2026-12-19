# Oreki-Desktop Apple Account `AKAuthenticationError -7019` 调查

日期：2026-12-19（Asia/Shanghai）
范围：macOS Sequoia 15.8.3、OpenCore SMBIOS 迁移、AuthKit/Apple Account 登录。报告依据本机已保存日志、私有 EFI 历史快照及用户补充；不包含真实 UUID、序列号、MLB、ROM、MAC、账户标识或认证秘密。

## 结论与验收

- `-7019` 没有可查到的 Apple 官方错误码定义。精确检索错误码和日志中的认证流程字段，也没有找到可复现的权威错误码映射。不能单凭这个数字推断 UUID 冲突。
- 本机日志将失败定位在 Apple Account 二次验证 UI/握手阶段。一次 System Settings 流程由用户退出验证码选择后结束，记录 `User elected to escape before handshake completed` 和 `We did not capture a code`。之后 App Store 流程进入服务端的 `trustedDeviceSecondaryAuth` 分支，读取受信任电话和 IDS 证书信息失败（`-7027`），约 30 秒后 server UI 以 `-7019` 失败。
- 用户补充账户绑定手机号，但错误发生在验证码页面出现之前。故当前问题不是已提交验证码被拒绝；手机号绑定也不证明 AuthKit 已成功展示该号码或短信选项。
- **新增跨设备证据（用户提供的 Android 浏览器截图）**：同一账户在 `www.icloud.com.cn` 的双重认证页只要求输入发送至“iMac Pro”的验证码，页面可见操作只有重新发送到该设备，没有手机号/短信选项。它证明服务端网页挑战也将旧 iMac Pro 作为当前可见验证目标，故问题不只在 Mac 本机的 System Settings/`akd` 弹窗。
- 本机当前显示名称是 `Oreki-Desktop`，OpenCore 注入机型为 `Macmini8,1`。Git 历史显示从 iMacPro1,1 切换到 Macmini8,1 时，机型、SystemSerialNumber、MLB、SystemUUID 和 ROM 是一组整体变更；当前运行时 UUID 与当前 EFI 注入相符。结合“同一物理主机”背景，现有证据更支持 Apple Account 仍将以旧 iMac Pro 名称呈现的可信设备记录作为验证路由，而非单独 UUID 冲突。**但设备显示名不是序列号/UUID，尚未查看账户设备记录中的型号与序列号，因此不能确认该记录对应这台物理主机，也不能把相关性提升为已证实因果。**
- **设备列表清理与本机验证（用户报告，2026-12-19 17:05 CST）**：用户已通过 Apple Account 官方网页移除全部关联设备，并报告列表为空。之后在本机当前 `Macmini8,1` 的系统设置发起了一次认证；屏幕和系统设置可访问性树均显示“验证失败 / 发生未知错误”。本机 AccountID 记录仍为 0。最近 20 分钟的统一日志查询未找到 `-7019`、`-7027` 或 `-7005`，因此这次只能记作**当前身份登录失败、界面阶段/底层错误码未确认**，不能冒称是一次新的 `-7019` 复现。也没有证据显示设备列表为空本身已修复登录。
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
| 当前本机与网页挑战名称 | 当前 macOS 主机名为 `Oreki-Desktop`、平台型号为 `Macmini8,1`；Android 上同账户挑战指向“iMac Pro”。该名称差异与历史 SMBIOS 切换相符，但不能代替 Apple 账户设备详情里的型号/序列号核验 |

**根因评估更新（置信度为调查判断，不是 Apple 错误码定义）**：

- 高：设备列表清理前，账户二次验证网页把旧 iMac Pro 作为可见目标；Mac 历史日志也进入 `trustedDeviceSecondaryAuth` 后取电话信息/IDS 证书失败（`-7027`），再以 `-7019` 结束。旧设备记录/号码回退路由是此前认证失败的直接阻塞。
- 中：SMBIOS 切换可能使同一物理电脑在 Apple 账户侧成为一个新 Mac mini 身份，而旧 iMac Pro 可信设备记录仍保留。用户现已报告移除全部设备，Macmini8,1 的一次新认证仍以通用错误结束，但缺少本次底层日志和中间验证码页信息，因此还不能判断认证失败是否仍由身份迁移、账户因子状态、或其他认证服务环节造成。
- 低：单独 `SystemUUID` 重复是根因。当前 UUID 与活动 EFI/运行时一致，已存旧 EFI 快照未发现重复；截图只暴露设备显示名，不含能够比较的 UUID 或序列号。
- 未定：用户所说的“绑定手机号”是否为账户安全设置中的**受信任电话号码**，以及当前网页是否因流程/账户状态暂不显示 SMS/语音选项。Apple 文档说明在验证码页选择“没有收到验证码/无法使用设备”后，才可选受信任号码；截图中没有看到该入口。不要因此推断号码无效，也不要反复重新登录或连续请求验证码。

## 已完成的修复与实验结果

1. **ROM 校正**：ROM 从与 `en0` MAC 不同的值改为 `en0` MAC。变更经备份并只改 ROM；之后 ROM 在配置和启动日志中一致。修正后 System Settings 仍遇到验证码流程中止，App Store 仍进入二次验证 UI 错误。因此 ROM 错配是真实配置问题，但不是已证实的 `-7019` 根因。
2. **代理网络排查**：2026-12-18 代理路径曾出现 `gsa.apple.com` TLS EOF 及 Apple ID 请求超时（`-7005` / `NSURLErrorDomain -1001`）；关闭代理后直连 TLS 恢复。2026-12-19 对 `gsa.apple.com`、`appleid.apple.com` 的直连和本地代理非认证探测均完成 TLS 并收到 HTTP 响应。HTTP 404/403 是非认证根路径探测结果，只证明传输可达，不证明认证可用。
3. **错误码分流**：先前 `-7005` 是网络请求超时，`-7019` 是 server UI/二次验证流程结果；二者不能混为一谈。`CVE-2017-7019` 则是旧版 WebKit 漏洞编号，与 AuthKit 错误无关。
4. **防重复验证**：未在 2026-12-19 再次发起登录。重启后短时间 AuthKit 查询没有新认证事件；用户级 MobileMeAccounts 中 AccountID 数为 0。
5. **重启后认证组件与服务状态（2026-12-19 16:51 CST）**：当前图形登录会话中的 `akd`、`accountsd` launch agents 均处于运行状态；系统级 `akd` 以按需方式未运行，符合其可由 XPC 请求唤醒的配置。最近 30 分钟没有新的 AuthKit/Accounts 认证错误记录，与未发起登录一致。Apple System Status 实时数据未列出 Apple Account、iCloud Account & Sign In、App Store 的在途事件。此结果只能说明当前没有公开的全局服务事件、且本地代理已加载；不能排除账号级限制、请求阶段特定的服务器故障或 AuthKit 后端异常。
6. **相似社区案例对照**：2026-10-26 一篇 ThinkPad X250/Monterey 个人记录称 System Preferences 登录出现 `-7019`，随后先通过 App Store 的“账户尚未用于 App Store”审核流程并成功登录 iCloud。该案例没有公开完整认证日志，也没有证明 UUID/SMBIOS 是因素，证据等级为单机轶事。Oreki-Desktop 已记录过实际 App Store 登录尝试，并进入 `trustedDeviceSecondaryAuth` 后在取受信任电话/IDS 证书阶段报 `-7027`，与“仅缺少 App Store 首次审核”的案例前提不同；不建议把该案例当作重复 App Store 登录的理由。

## 最小后续路径

1. **保留当前 Macmini8,1 身份，停止重复登录**：不生成第二组 UUID/序列号/MLB/ROM，不清 NVRAM。一次移除设备后的尝试已返回通用失败，当前没有底层码来支持更换身份。
2. 下一步先核实本次操作事实：用户只需说明验证过程中是否出现过验证码页面，以及页面目标/可选因子；不要提供凭据或验证码。如果验证码页曾出现，确认账户安全设置中的号码是否确为受信任电话号码，再按 Apple 正常流程使用短信/语音或可信设备验证码。若本次在验证码页前直接失败，不再试登录，以本次时间和“所有设备已移除、绑定号码但 Mac 通用错误”为线索联系 Apple Support 检查账户/验证服务状态。
3. 如果一次受控认证最终成功，核对 Mac mini 是否重新出现在 Apple Account 设备列表、是否标记可信并能显示验证码；随后验证 App Store 账户识别和一次重启后的登录保持。成功时保留现身份，不需换 UUID。
4. Apple 官方说明移除设备会使该设备不能再显示验证码，也不能访问 iCloud/查找等服务，除非之后重新登录。账户设备列表已清空的状态由用户报告；Agent 未独立登录网页验证该服务端状态。
5. 只有新日志或 Apple Support 明确指出服务器拒绝当前硬件身份，才评估备份后的完整身份重建。一次未带底层错误码的通用弹窗不足以支持身份变更。

## 关键脱敏证据

### 跨设备 Apple Account 二次验证页面

用户提供的 Android 浏览器截图显示：页面域名为 `www.icloud.com.cn`，标题为“双重认证”，验证码提示目标是“iMac Pro”，且可见按钮是“重新发送验证码到 iMac Pro”；当前画面没有短信/手机号选项。截图未包含 Apple Account 标识、密码、验证码、恢复密钥或 SMBIOS 身份参数。原始截图作为本报告的脱敏证据附件保存在 [iCloud-cn-2FA旧iMacPro验证码目标.jpg](证据/iCloud-cn-2FA旧iMacPro验证码目标.jpg)。截图只能证明页面展示的目标与可见选项，不能证明 Apple 后端记录的序列号或 UUID。

### 清空关联设备后的本机尝试

2026-12-19 17:05 的系统设置截图及随后读取的可访问性状态均显示“验证失败 / 发生未知错误”。本次时段的统一日志查询没有返回相关 AuthKit 错误条目；当前 AccountID 记录仍为 0、平台型号仍为 `Macmini8,1`。因此只记录视觉认证失败，不从通用文案反推 `-7019` 或其他错误码。未将含桌面其他窗口内容的原始截图公开到仓库。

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
- [Apple：受信任电话号码与受信任设备](https://support.apple.com/en-sg/122621)
- [Apple：获取验证码并使用双重认证登录](https://support.apple.com/en-ie/102606)
- [Apple：查看和移除 Apple Account 设备](https://support.apple.com/en-euro/102649)
- [OpenCore 官方配置参考：PlatformInfo/Generic](https://raw.githubusercontent.com/acidanthera/OpenCorePkg/master/Docs/Configuration.pdf)
- [Acidanthera：Hardware UUID 注入讨论 #711](https://github.com/acidanthera/bugtracker/issues/711)
- [Dortania：修复 iMessage 和 Apple 服务](https://dortania.github.io/OpenCore-Post-Install/universal/iservices.html)
- [SideStore 非官方协议实现：设备二次验证与短信验证分支](https://github.com/SideStore/apple-private-apis/blob/master/icloud-auth/src/client.rs)。仅用于解释日志字段，不代表 Apple 官方错误码定义或认证绕过方案。
- [NVD：CVE-2017-7019](https://nvd.nist.gov/vuln/detail/CVE-2017-7019)，与本机 AuthKit `-7019` 无关。

## 状态

**未解决 / 未通过验收。** 账户设备列表已由用户清空；Macmini8,1 在一次新认证尝试中仍显示通用验证失败，但本机未取得对应错误码，因此尚不能断言此失败为新的 `-7019`。当前身份组自洽、没有 UUID 重复证据；不应先改 UUID。需要确认本次错误发生在验证码页前还是之后，并取得可用的受信任电话号码验证因子或 Apple Support 对账户状态的核查，才可继续对根因定责。
