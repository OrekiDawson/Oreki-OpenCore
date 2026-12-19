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
