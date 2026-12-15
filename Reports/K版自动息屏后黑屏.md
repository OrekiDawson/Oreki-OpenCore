# K 版主板 DP 自动息屏后黑屏

2026 年 12 月 15 日，显示器自动息屏后，移动鼠标和敲击键盘都未恢复画面。macOS 收到了鼠标输入并报告开屏，整机始终处于运行状态。重新检测显示端口并临时切换分辨率后，现场确认画面恢复。根因待查，按[已知缺陷 #36](https://github.com/OrekiDawson/Oreki-OpenCore/issues/36)纳入 [v0.7.0 电源与稳定性](../ROADMAP.md)。

本次沿用 [K 版 10:17 试启动](Vega7-K.md)，对应 [PR #33](https://github.com/OrekiDawson/Oreki-OpenCore/pull/33) 的合并提交 `db8ead78c04f1d2bc6154267f41bbc463ff0dc95`。OpenCore 1.0.8 DEBUG 从 `EFI/OCK` 启动，macOS 15.8.3（24H241），Ryzen 5 5600G / Vega 7，主板 DP 输出 1920 × 1080、60 Hz。已确认加载 NootedRed 0.8.10、AMDRadeonX5000 和 AMDRadeonX6000Framebuffer。

## 事发过程

以下时间均为北京时间，取自 `pmset -g log` 和 macOS 统一日志。表中仅保留诊断字段。

| 时间 | 记录 |
| --- | --- |
| 10:52:33 | 空闲 10 分钟后，WindowServer 的用户活动断言到期，`pmset` 记录 `Display is turned off`。显示电源状态从 4 降至 3。 |
| 10:52:47.709 | IODisplayWrangler 从 3 降至 2，内核记录 `PowerChangeDone: ON_STATE->ON_STATE`。随后 AMD 核显端口 0 报告 `PMDisplaySleep`。 |
| 10:54:59.206 | USB 鼠标重新枚举。此前 XHCI 的 `stopEndpoint` 返回 19。 |
| 10:55:00.396 | IOAcceleratorFamily2 连续三次报告图形内存映射失败，每次请求 8,912,896 字节。WindowServer 的 Metal 命令缓冲区报错 `e00002bd`，SkyLight 报错 `0x1` 并为 GPU 重启恢复刷新显示空间。 |
| 10:55:01.305 | USB 键盘重新枚举。此前 XHCI 的 `stopEndpoint` 同样返回 19。 |
| 10:55:01.615 至 10:55:01.616 | WindowServer 收到鼠标 HID 事件 17，IODisplayWrangler 从 2 回到 4，powerd 记录 `Display state: On`。整机仍为 `ON_STATE`，实屏仍黑。 |

同次统一日志摘录，重复的映射失败只列一条。

    2026-12-15 10:52:47.773 Df kernel[0:7a5] (AppleGraphicsDevicePolicy) AGDP:: VendorEventHandler:621 VendorEventHandler [IGPU:AMD]: Port: 0.00000000 Event:PMDisplaySleep [5]
    2026-12-15 10:55:00.396 F  kernel[0:32f] (IOAcceleratorFamily2) virtual bool IOAccelResource2::prepare(): failed to wire down system mapping, size=8912896.
    2026-12-15 10:55:00.396 Df WindowServer[159:a863] [com.apple.SkyLight:default] Flushing display space to aid GPU restart recovery.
    2026-12-15 10:55:01.616 Df powerd[101:ae8c] [com.apple.powerd:systemLoad] Display state: On NotificationWake : 0

## 判断依据

- 本次启动的 `pmset -g stats` 显示 Sleep、Dark Wake、User Wake 次数均为 0。WindowServer 进程号未变，事后 SSH 有已建立的连接。此次归为显示恢复失败，整机睡眠唤醒仍待独立验收。
- 开屏由鼠标活动触发，后续电源断言也记录到 USB 键盘输入。事后两路 Radeon 帧缓冲的当前和最大电源状态均为 2，IGPU 为 2/3，`AsicOnLowPower` 为 0。系统报告显示器在线，故障期间 [Metal 离屏探针](../Build/metal-probe.swift)回读的 65,536 个像素全部匹配。物理输出仍须现场确认。
- 10:40 已有同类映射和 Metal 错误。四份 GPU Reset 报告出现在 10:23 至 10:26，事发时段未发现新的 GPU Reset、内核 Panic 或 WindowServer 看门狗报告。现有记录无法确定 USB 重枚举、图形错误和 DP 黑屏之间的因果关系。

## 现场恢复与临时设置

1. 执行 `caffeinate -du -t 90` 后系统报告显示器已唤醒，现场确认仍然黑屏。
2. 对本次活动的 AMD 帧缓冲调用 `IOServiceRequestProbe`，选项为 `kIOFBUserRequestProbe`，等待 3 秒。
3. 使用 CoreGraphics 的 `kCGConfigureForAppOnly` 临时切到 1600 × 900、60 Hz，约 4 秒后恢复原来的 1920 × 1080、60 Hz。用户确认画面恢复，桌面会话保留。端口检测与模式切换连续执行，尚未单独验证各自效果。

为维持无人值守开发和 SSH 可用性，本机已执行 `sudo pmset -a sleep 0 displaysleep 0 disksleep 0`。原先整机和磁盘空闲计时器均为 0，仅自动息屏由 10 分钟改为 0。`pmset -g custom` 与 `pmset -g live` 均已回读确认。保留 K 版 EFI 与图形驱动。后续如需恢复本机原有计时，在有人值守时执行 `sudo pmset -c displaysleep 10`。

## v0.7.0 复测

有人值守且 SSH 可用时恢复 10 分钟自动息屏，核实计时器和电源断言，保留整机睡眠关闭的条件。从正常显示开始，空闲等待并对照 pmset 的关屏时间及用户活动断言到期记录，确认由空闲超时触发。鼠标和键盘分两轮测试。每轮核对实屏、桌面交互和 SSH。若黑屏可复现，两次都从正常显示重新触发并确认黑屏，一轮只做端口检测，另一轮只做模式切换。记录结果后恢复临时电源设置。整机睡眠另行测试。无法恢复时保留现场日志，停止实验并用 J 救援。
