# Apple Account 登录成功与 DSH 接续记录（2026-12-19）

## 当前结论
- 2026-12-19，用户确认 macOS 系统设置已成功登录 Apple Account；截图显示系统设置正常展示账户信息。
- 成功登录前，用户通过 Apple Account 网页移除了全部关联设备；同时关闭 Clash，并在 macOS 系统设置中彻底移除 HTTP、HTTPS、SOCKS 系统代理。
- 上述账户设备清理与代理移除发生在同一修复窗口。当前只能确认组合干预后登录成功，不能据此证明单一根因是旧设备信任状态或系统代理。
- 此前 2026-12-18 Reports 中“仍未登录”“受信任设备二次认证阻断”是当时真实记录，现由本报告更新当前状态；历史报告不回写、不删除。
- 登录成功后尚未完成重启后状态保持、iCloud 同步、App Store 下载/更新等全部功能验收。不得将一次系统设置登录成功扩大解释为所有 Apple 服务均已验收。

## 历史认证与网络证据
- 历史认证流程进入 trustedDeviceSecondaryAuth，获取电话号码及 IDS 证书信息时出现 -7027，约 30 秒后以 -7019 结束。
- 历史代理路径曾出现 Apple 认证端点 TLS EOF / 请求超时；系统代理关闭后直连 TLS 探测恢复正常。
- 这些证据支持代理路径与 Apple 认证通信存在关联，但由于本次成功登录同时伴随账户关联设备清理，尚未完成单变量对照。
- 后续应保护已登录状态，不退出账户、不反复尝试登录、不更换 SMBIOS/UUID/ROM/MLB、不重置 NVRAM、不清除钥匙串。只进行只读核验及用户明确需要的服务验收。

## 2026-12-19 WindowServer watchdog 独立事件
- 用户确认没有主动触发重启；Codex 没有执行重启、EFI 写入或 NVRAM 重置。
- 日志时间线：16:33 与 16:34 连续两次 WindowServer watchdog；随后因 no successful checkins from WindowServer 触发 kernel panic，16:35 系统强制重启；System shutdown begun: NO。
- 该时间窗未发现新的 GPU reset。现有证据不能证明 GPU reset 是本次直接原因，也不能把本次 watchdog/panic 与 Apple Account 登录故障关联。
- #41 图形稳定性仍未通过；应作为独立系统稳定性事件继续研究。

## DSH 接续状态
- 本轮 macOS 稳定化以 DSH 为主要 Harness，Codex 保留为独立工具。
- DSH 模型设置界面已录入 KimiArena 自定义 API 配置与 gpt-6.2-sol、gpt-6.3-astra、gpt-6 模型项；截图仍处于“创建提供商”界面，尚不能确认 Provider 已创建或 API 连通。
- 截图中的当前会话仍显示 DeepSeek-V4.1-Flash High。用户可在同一 DSH 会话手动切换已配置模型，保留会话历史、Goal 和累计进度；Agent 不得自动切换模型、Provider 或推理强度。
- Apple 系统服务保持直连方向；DSH/开发工具通过独立 Provider 网络路径工作。不得为了 Agent 联网而擅自恢复全局系统代理。

## 下一步
1. 保护 Apple Account 当前登录状态，只读检查状态保持及用户需要的 iCloud/App Store 功能。
2. 继续 P0 #41：结合本次 WindowServer watchdog、历史 GPU Reset、panic、NootedRed/Vega 7 日志和上游资料研究根因。
3. 研究 Apple 服务直连与 DSH 独立联网共存方式；任何系统代理、Clash、DNS 变更先由用户决定。
4. 确认 KimiArena Provider 是否已创建及连通；模型切换由用户在同一 DSH 会话中完成。
5. 后续实机结果及时写入 Reports，区分事实、推断、失败实验和未验证事项。

## 隐私
本报告不包含 Apple Account 密码、验证码、恢复密钥、API Key、完整序列号、SystemUUID、MLB、ROM、MAC 地址或原始私有日志。原始日志与完整设备身份信息仅保存在本机私有位置。


## 2026-12-19 晚间进展补充

### 已完成或已有明确证据
- Apple Account：macOS 系统设置已成功登录。成功前用户同时移除了 Apple Account 网页中的全部关联设备，并关闭 Clash、从系统设置移除 HTTP/HTTPS/SOCKS 系统代理。属于组合干预，不能单独归因；当前登录状态应予保护，不退出账户、不重复触发认证。
- DSH Web：Oreki-Desktop 已部署 DSH Web 0.3.0-rc.4，服务报告监听 `127.0.0.1:3080`；已同步并加载 `dsh-gpt-compat` 0.1.0，部署报告记录 Commit `0ee7db6`。插件包含 GPT 的 `strict: false` 适配、协作表达适配、Session 级验收命令、临时启停和事件报告。
- 插件离线契约测试 4/4 通过；这只证明本地契约，不代表真实模型任务、浏览器 UI 或完整模型配置同步已经通过。
- GPT 普通 Bash Tool 与 PTY 的本机修复曾在 Laptop 当前 DSH Desktop 环境进行真实调用验证；DeepSeek 双版本离线回归通过。黑苹果 DSH Web 上尚不能据此宣称同等真实模型验收通过。
- DSH 真实模型沉默度验收入口已实现 Session 级记录与临时开关，但 Electron Host 未加载时未进行真实模型任务；随后改用黑苹果 DSH Web。当前用户决定由自己观察日常使用中的 GPT 表现，发现实际异常后再交给 Codex 专项修复，不进行主动全量问题扫描或机械全场景验收。

### 尚未确认或未解决
- DSH Web 本机认证/访问曾出现 401 与配对等待问题。用户随后要求仅监听 127.0.0.1；仅凭监听地址不能证明认证阻塞已解决。以当前实际浏览器访问和认证结果为准，未取得证据前标记待确认。
- Laptop 到 Desktop 的模型配置完整一致性尚缺少逐项核验结果；尤其 Provider 创建状态、全部模型列表、默认模型、推理强度和 API 连通性不能仅凭配置录入界面认定通过。
- dsh-gpt-compat 在 Web 端的真实模型调用、沉默度表现、浏览器实际渲染与 Session 归档一致性尚未完成完整验收。
- Vega 7/NootedRed 图形稳定性、WindowServer watchdog/GPU Reset（P0 #41）、Intel AX200 Wi-Fi、蓝牙及音频驱动启用与实测仍未因本轮 DSH 部署而解决；继续按既有证据和授权推进，不推断已修复。
- DSH 字体观察：用户发现 Linux 上 DSH 优先呈现类似微软雅黑的字体，并指出 Linux 渲染效果不如 Windows 小字号表现。当前仅为观察，尚未确认 CSS 字体栈、Fontconfig 实际匹配或渲染根因，不据此修改系统字体。

### 当前工作边界
- Oreki-OpenCore 的唯一核心目标仍是 Oreki-Desktop 黑苹果稳定化；Ubuntu/DSH 只作为运行保障与研发工具，不将 dsh-gpt-compat 插件研发扩展为本仓库主线。
- DSH/GPT 适配采用真实使用驱动的增量修复：用户自行观察；只有出现实际异常时再定位和修复。不要求一次性解决潜在兼容性问题，不主动进行全面扫描，不重复已通过的测试。
- 用户授权正常重启 DSH 服务；该授权不等于授权整机重启、EFI/SMBIOS/UUID/NVRAM 修改或模型切换。
