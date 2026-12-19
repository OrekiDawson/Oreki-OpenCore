# Oreki-Desktop WindowServer watchdog 整机重启事件

事件时间：2026-12-19 16:33–16:35（Asia/Shanghai）
macOS：15.8.3（24H241），OpenCore SMBIOS：Macmini8,1

## 判定

这次是 **WindowServer 停止 check-in，watchdog 两次强制终止该服务后触发内核 panic 和整机重启**，不是正常关机重启。`2 induced crashes` 是 watchdog 处置结果，不代表两次独立的应用崩溃。当前证据没有显示 Agent 主动触发重启；首次失联的原因仍未确定。

## 时间线与证据

| 时间 | 证据 |
|---|---|
| 15:30:47 | 前一启动的内核启动时间 |
| 16:33:33 | `WindowServer-2026-12-19-163333.ips`，bug_type 409；同分钟有 `WindowServer.userspace_watchdog_timeout.spin` |
| 16:34:13 | 第二个 WindowServer bug_type 409 报告；另有 watchdog timeout spin |
| 约 16:34:54 | 以 15:30:47 启动时间加上 panic 记录的旧系统 uptime 3846.999 秒推算；不是报告落盘时间 |
| 16:35:04 | OpenCore 再次进入引导，记录选择并尝试启动 `MacintoshHD`；由 Ubuntu 会话只读核对 |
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

- 现存报告未见同期 `Kernel_*.gpuRestart`，但不能排除重置或其他 GPU 故障：12 月 18 日已有报告被 `DumpGPURestart` 写出后很快清理、文件总数不变的实例（见 [NootedRed-dev 失败记录](NootedRed-dev候选失败与回滚-2026-12-18.md)）。仍需查本事件统一日志中的 GFX timeout、reset 起止及 `DumpGPURestart`；历史 GPU reset 不能直接归因本次重启。
- 重启后只读核对，EFI `config.plist` 通过 `plutil -lint`，SMBIOS 型号仍为 Macmini8,1；本事件调查没有修改 EFI/NVRAM，也未运行重启命令。
- 18:45 从 Ubuntu 只读核对内部 ESP，当前配置哈希 `b2ef20f1…` 与 12 月 18 日 AirportItlwm 实验前的回滚基线一致。15:30:43 与 16:35:04 的 OpenCore 日志均记录 `Perform boot MacintoshHD`，后者与 16:35:20 的 macOS 启动记录互证。现在读到的哈希不能单独证明 16:33 故障时加载的配置或驱动。
- 本次 watchdog 日志没有 Apple Account/AuthKit 错误字段。没有证据证明此事件与 `AKAuthenticationError -7019` 有因果联系；两者作为独立事件记录。

## 最后操作及归因边界

重启前本会话执行的是只读命令（日期/启动历史、日志目录清单、panic 与 WindowServer 报告读取、EFI 只读挂载及配置解析）。没有发出 `reboot`、`shutdown` 或 EFI 写入命令。WindowServer 报告发生在 16:33–16:34；仅凭事后命令时间和相邻性，不能断定某个只读检查导致 WindowServer 卡死。

可确认的直接故障链是 **WindowServer 停止 check-in → watchdog 两次强制终止 WindowServer，仍未恢复 check-in → 内核 panic → 重启**。按约 16:34:54 的 panic 与 120 秒倒推，最后一次成功 check-in 约在 16:32:54；两个诊断报告大约在此后 40 秒和 80 秒生成。`logd` 同期仍有 check-in，不能把这次现场等同于 12 月 18 日的 `logd` watchdog。`WindowServer initialization not complete (post IOKitWaitQuiet)` 是健康检查报告的上下文，不是首次失联时的线程栈，也不能据此判定卡在 `IOKitWaitQuiet` 函数内。

## 回到 macOS 后的只读取证顺序

1. 分别读取 16:33、16:34 两组 `.spin`／`.ips`：核对采样时段、PID、终止原因，记录主线程及持锁或回复方的代表栈。若 PID 不同，首份优先用于找起因，后份用于分析恢复失败；仍须核对抓样对象是否为首次失联的 PID。
2. 查 16:32:40–16:35:20 的持久统一日志，分别对齐 WindowServer、`watchdogd`、`DumpGPURestart`、内核图形/显示、登录与电源事件。同时记录日志留存覆盖；查询无结果不能直接证明事件未发生。比对 `pmset -g log` 以区分显示器重配、息屏/唤醒和整机睡眠；同期若有内存压力或 I/O 阻塞，再按证据展开。
3. 若两份栈指向同一驱动、显示操作或 IPC 等待，并有对应事件先于首次失联，再设计单变量对照；只有通用等待帧或 watchdog 摘要时，不改 EFI、代理或账户，也不关闭图形加速或 watchdog。

方法参考：[Apple 崩溃报告与设备日志说明](https://developer.apple.com/documentation/xcode/diagnosing-issues-using-crash-reports-and-device-logs)；[IOServiceWaitQuiet API](https://developer.apple.com/documentation/iokit/1514573-ioservicewaitquiet) 用于解释 IOKit 等待语义，不是本次调用栈证据。

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
