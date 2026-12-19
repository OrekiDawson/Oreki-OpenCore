# GPU 重置与 WindowServer 等待链（2026-12-19）

**实机只读证据修正早先判断：16:35 的 watchdog 重启前，16:32:42 已发生 `computeUQ3` 通道超时；首个 WindowServer 主线程正在等待处理此次重置的 Radeon 内核线程。** 图形恢复路径参与了此次故障；最初的 compute 提交者、挂起机制以及 NootedRed、Apple 驱动、硬件各自的贡献仍未确认。#41 未通过，不与 Apple Account 认证事件归并。

| 时间（UTC+8） | 阳性证据 |
|---|---|
| 16:32:42.242 | `AMDRadeonX5000`：`channel 6 computeUQ3 event timeout; pending stamps [3..3]`。内核线程 `0x7e2` 同毫秒发出、入队并取出 GPU 重置请求，`stampIdx=6 type=2`。并非之前的 GFX 19 通道。|
| 约 16:32:53 | 首份 `.ips` 在 16:33:33.166 记录距最近成功 check-in 已 40 秒。check-in 是监控心跳，不等于主线程首次阻塞时刻。|
| 16:33:17.843–19.104 | GPU 重置开始，日志显示 `FenceNotRetired=1`、`PerEngineReset=1`、`FullAsicReset=0`。`DumpGPURestart` 在 19.091 写出报告，19.104 因 `Removing excessive log` 删除。没有取得该报告的提交者字段。|
| 16:33:33 附近 | 首份 `.ips` 指向 PID 161 主线程不响应；对应 `.spin` 的 12 个样本均见主线程沿 `SkyLight → QuartzCore → Metal → IOAccelerator/IOKit → IOAcceleratorFamily2` 等待 `AMDRadeonX5000_AMDAccelEventMachine`（同次启动的 `0x7e2`），后者又等待另一条带 Radeon 栈帧的内核线程。|
| 16:33:46.350–58.305 | `GPURestartEnd` 后约一秒，同一 stampIdx 再次触发并反复延期；16:33:58.305，新 WindowServer 的主线程在 `handleFinishChannelRestart` 取出该重置请求。首次 End 不代表桌面恢复。|
| 16:34:03–13 | 重拉后的 PID 4324，12 个样本均见主线程沿 `CoreDisplay/GPUWrangler → IOGraphicsFamily → IOAcceleratorFamily2 → AMDRadeonX5000` 等待内核线程；后者也在 Radeon 路径。`.ips` 的 `post IOKitWaitQuiet` 属于新进程健康检查上下文。不能把它当首次故障函数，也没有证明完整死锁环。|
| 约 16:34:54 → 16:35 | 两次强制终止后 WindowServer 仍未恢复，panic 时 `logd` 有心跳，正常关机未开始，随后整机重启。|

两份 `.ips`、两份 `.spin` 和一份 panic 已只读复制到受限私有目录，核对归档条目及大小、计算摘要。宽谓词查询提示墙钟调整且超时，故只使用过滤所得 16:32:42.242–16:35:19.432 内的阳性证据；独立的窄谓词查询正常返回 computeUQ3 起点。不以日志缺项排除显示链路、电源或应用影响，不主动重现崩溃。

## 22:31 后的运行基线（不同启动）

- 先使用已信任的旧台式机入口密钥严格核对当前地址；用户随后亲自确认同一公钥指纹并加入当前地址的记录，Agent 再以严格模式直接登录复核。确认 macOS 15.8.3 (24H241)，当前启动时间 21:03:33，并非 16:35 故障启动。单次 SSH 成功不代表持续后台任务通过。
- **当前启动内也出现过另一类 Reset。** 21:15:24.910 `channel 17 GFX event timeout`，21:15:26.791 `GPURestartEnd`（`stampIdx=17`）；报告于 21:15:26.982 写出、21:15:27.430 被轮转，未见同期整机重启。四条同毫秒信号不能计为四次独立重置。该次 GFX 17 不应与 16:32 的 computeUQ3 合并；尚无提交者证据。连续运行不代表 #41 通过。
- 已加载 NootedRed 0.8.10、LucyRTL8125 和 Intel 蓝牙三件套；未见 itlwm/AirportItlwm、AppleALC 加载。蓝牙控制器 On，真实连接未验；DP 显示器是默认双声道输出，尚未听测；板载模拟未验。
- DSH 监听 `127.0.0.1:3080`，未认证 GET 返回 401；不推断已登录浏览器能否访问，也不作为任务推进证据。系统/显示自动睡眠均为 0，不代表 #36 通过。没有修改 EFI、网络、DSH 或账户配置。

## 下一步

区分 **compute 队列最初停止前进** 与 **GPU 重置后显示进程恢复失败**。自然复发时优先保全通道类型、首次入队时间、首个 PID 线程及报告留存情况，再结合真实应用与操作判断触发条件；同窗口没有新证据前不试改 EFI、显示参数或电源策略。不再重复此前失败的候选，不退出 Apple Account。

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
