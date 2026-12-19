# Oreki-Desktop WindowServer watchdog 整机重启事件

事件时间：2026-12-19 16:33–16:35（Asia/Shanghai）
macOS：15.8.3（24H241），OpenCore SMBIOS：Macmini8,1

## 判定

这次是 **WindowServer 连续崩溃后触发的 watchdog 内核 panic 和整机重启**，不是正常关机重启。当前证据没有显示 Agent 主动触发重启，也没有显示本次故障由 GPU reset 直接触发。WindowServer 崩溃的更深层原因仍未确定。

## 时间线与证据

| 时间 | 证据 |
|---|---|
| 15:30:47 | 前一启动的内核启动时间 |
| 16:33:33 | `WindowServer-2026-12-19-163333.ips`，bug_type 409；同分钟有 `WindowServer.userspace_watchdog_timeout.spin` |
| 16:34:13 | 第二个 WindowServer bug_type 409 报告；另有 watchdog timeout spin |
| 约 16:34:53 | panic 记录的旧系统 uptime 为 3846.999 秒，对应 WindowServer 最后成功 check-in 超时窗口 |
| 16:35:20 | 新内核启动时间，`last reboot` 显示 16:35 重启 |
| 16:36:04 | `Kernel-2026-12-19-163604.panic` 文件创建时间；该文件在 panic 后的新启动中写入，不能误当成 panic 在新启动后发生 |

panic 关键字段（已剔除地址、UUID 等无关值）：

```text
userspace watchdog timeout: no successful checkins from WindowServer
(2 induced crashes) in 120 seconds
WindowServer initialization not complete (post IOKitWaitQuiet)
service: logd ... last successful checkin: 0 seconds ago
service: WindowServer (2 induced crashes) ... last successful checkin: 120 seconds ago
System shutdown begun: NO
Process name corresponding to current thread: watchdogd
```

`System shutdown begun: NO` 与 `watchdogd` panic 支持 watchdog 强制重启的判断。两份 WindowServer 报告和 panic 文件均留存在本机 `/Library/Logs/DiagnosticReports`；公开报告只保留文件名、时间与必要错误上下文，不上传完整 `.ips`、`.spin` 或 panic 原件。

## GPU、EFI 与 Apple Account 关联

- 这次事件前后未发现新建的 `Kernel_*.gpuRestart` 报告，因此没有本次 GPU reset 证据。历史 GPU reset 不应挪用为本次重启原因。
- 重启后只读核对，EFI `config.plist` 通过 `plutil -lint`，SMBIOS 型号仍为 Macmini8,1；本事件调查没有修改 EFI/NVRAM，也未运行重启命令。
- 本次 watchdog 日志没有 Apple Account/AuthKit 错误字段。没有证据证明此事件与 `AKAuthenticationError -7019` 有因果联系；两者作为独立事件记录。

## 最后操作及归因边界

重启前本会话执行的是只读命令（日期/启动历史、日志目录清单、panic 与 WindowServer 报告读取、EFI 只读挂载及配置解析）。没有发出 `reboot`、`shutdown` 或 EFI 写入命令。WindowServer 报告发生在 16:33–16:34；仅凭事后命令时间和相邻性，不能断定某个只读检查导致 WindowServer 卡死。

可确认的直接故障链是 **WindowServer 挂起/崩溃 → watchdog 等待 120 秒无 check-in → 内核 panic → 重启**。GUI 卡死的底层触发因素尚无充分证据，保留为未决，不归因给 Apple Account、GPU reset 或特定 kext。
