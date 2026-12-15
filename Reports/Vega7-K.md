# K 版 Vega 7 图形初始化实验

2026 年 12 月 15 日，J 版在内盘启动，主板 DP 输出 1920 × 1080。核显位于 GP17@8,1 下的 VGA@0，设备号 1002:1638。J 的帧缓冲为 IONDRVFramebuffer，显存 7 MB，Metal 枚举结果为 0。启动参数 -NRedOff 禁用了 NootedRed 的功能。见[同次启动记录](内部独立引导.md)。

[上游 0.8.10 源码](https://github.com/ChefKissInc/NootedRed/blob/63553f69307dc8abff1d5d64b1917a50332a2108/NootedRed/NRed.cpp)识别 0x1638。hwLateInit 需要取得 VBIOS，getVBIOS 优先检查 ATY,bin_image，随后才尝试 VFCT 等来源。本机旧 Recovery 曾在这一步崩溃。I 版的早期重启没有同轮调用栈，原因仍待确认。

K 沿用 J 版的 AX200 隔离、RTX 配置、USB、存储和选择器。在图形版移除 -NRedOff，并向核显提供本机校验过的 ATOMBIOS。相对 I 仅增加固件属性。相对 J 有两处变化，且安装阶段已经不同，不能单独归因。固件只在启动时传给驱动，不刷写显卡。文字救援保持 -NRedOff。

在干净合并提交按[构建指南](../Build/GoldenGate图形引导与文字备用EFI.md)准备双构建后，在私有目录运行以下命令。真实固件与身份禁止进入仓库和公开报告。

    python Build/生成图形引导.py 私有输出目录 --metal-vbios 本机固件路径

只在核对挂载目标、原有文件、整分区备份和盘外回读后，新增 EFI/OCK，放入 DEBUG 图形版 OC 目录的内容。先在副本演练，部署后回读整分区并核对全部既有文件、候选清单和 GPT。按 [OpenCore 1.0.8 文档](https://github.com/acidanthera/OpenCorePkg/blob/1.0.8/Docs/Configuration.tex)直接加载对应目录中的 OpenCore.efi。以上是切换前的一次性试验步骤。试验时通过 GRUB 加载 K，J 当时仍在原路径。切换后的恢复方式见文末。

验收时先核对新日志中的 EFI/OCK 路径及内核参数，再检查核显驱动、显存、Metal 渲染回读、WindowServer 合成方式和交互。观察壁纸、文字和窗口重绘，记录 Panic 或看门狗超时。若 K 无法进入桌面，或进入桌面后出现无法恢复的黑屏，保留可取得的日志，停止实验并用已核验的 J 救援镜像启动。同日实机结果见下文。

在桌面执行下列命令，核实默认设备名称。探针先核实默认设备对应的 PCI 节点为 1002:1638，只在 GPU 完成绘制、缓冲区回读及 65,536 个像素全部匹配时报告成功。J 实测输出为 0 个设备，无默认 Metal 设备。还须核实渲染设备为本机 Vega 7，并检查真实桌面交互。

    xcrun swift Build/metal-probe.swift

## 2026 年 12 月 15 日 10:17 试启动

通过 GRUB 一次性启动内盘 EFI/OCK。对应 [PR #33](https://github.com/OrekiDawson/Oreki-OpenCore/pull/33) 合并提交 db8ead78c04f1d2bc6154267f41bbc463ff0dc95，OpenCore 1.0.8 DEBUG，macOS Sequoia 15.8.3（24H241）。本次系统时间为北京时间，OpenCore 时钟按 UTC 对齐。核对了 188 个 EFI 文件，另外保留根目录的 Shell 和两份启动日志。分区布局与部署前一致，J、Ubuntu 及回退文件保持原摘要。完整共享 ESP、日志和清单已在本机及异机私有归档，异机解压后全分区摘要匹配。

固件属性设置成功。回读配置中的 55,296 字节与本机已校验 VBIOS 逐字节相同，IORegistry 报告的 ATY,Rom# 与 ROM 内部版本相符。运行时没有取得 NootedRed 选择固件来源的独立日志，不能据此断言只有注入才可加速。

    00:000 00:000 OC: Storage root \EFI\OCK\OpenCore.efi
    00:005 00:002 OC: Boot timestamp - 2026.12.15 02:17:15
    00:810 00:002 OC: Setting devprop PciRoot(0x0)/Pci(0x8,0x1)/Pci(0x0,0x0):ATY,bin_image - Success
    03:443 00:002 OC: Prelinked injection NootedRed.kext (AMD Cezanne 1002:1638) - Success
    03:445 00:001 OC: Prelinked injection NootedRed.kext v0.8.10
    03:607 00:002 AAPL: #[EB|LOG:EXITBS:START] 2026-12-15T02:17:19

内核参数为 -v keepsyms=1 debug=0x100。kmutil 显示 Lilu 1.7.2、NootedRed 0.8.10、AMDRadeonX5000 和 AMDRadeonX6000Framebuffer 已加载。IGPU 下出现 Radeon 帧缓冲与 Vega 加速服务。系统报告 Metal 3，显存 512 MB，主板 DP 输出 1920 × 1080。WindowServer 启用 Metal 合成。采集时未发现本轮新的 WindowServer 看门狗报告或内核 Panic。

    2026-12-15 10:17:58.263 Df WindowServer[159:32f] [com.apple.SkyLight:default] Metal compositor activated.
    2026-12-15 10:18:20.376 Df loginwindow[164:36e] [com.apple.loginwindow.logging:Standard] -[LoginApp loginDone] | Enter

[渲染探针](../Build/metal-probe.swift)在 PCI 1002:1638 的默认设备上绘制双色图案并逐像素读回，两次执行均成功。

    Metal devices: 1
    Device: AMD Radeon RX Renoir Graphics, removable: false
    Default: AMD Radeon RX Renoir Graphics
    Offscreen render verified: 65536 pixels

## 交互与限制

用户反馈壁纸恢复，最小化和恢复时仍有卡顿。使用同一块屏幕和相同的显示回调采样程序，各取约 12 秒。两轮前台负载未严格匹配，表中为单轮测量，不能等同于真实输出帧率或长期性能。

| 指标 | J | K |
| --- | ---: | ---: |
| NSScreen 最大刷新频率 | 30 Hz | 60 Hz |
| 显示回调次数 | 363 | 720 |
| 间隔中位数 | 33.30 ms | 16.67 ms |
| 间隔第 95 百分位 | 35.03 ms | 16.72 ms |
| 超过 50 ms 的间隔 | 4 | 0 |
| WindowServer CPU（单核为 100%） | 74.84% | 13.02% |

在 920 × 540 的 AppKit 测试窗口内用 WebKit 滚动中文页面、程序移动窗口并执行三次最小化与恢复。每组测试开始、移动后和最终恢复时的网页快照一致。切换 Dock 的缩放效果后，最小化完成通知延时中位数从 545.1 ms 降至 242.9 ms，恢复从 533.1 ms 降至 231.2 ms。该设置只影响用户桌面，EFI 不包含 Dock 偏好。通知延时反映动作时长，无法单独证明丢帧原因。测试没有覆盖每个浏览器、实际鼠标拖动和显示器物理残影。

本次已验证 K 的 Metal 渲染和系统合成。一次性引导未验证固件默认顺序，长期稳定性仍待观察。保留 J 及其独立救援介质。

同次启动在 10:52 自动息屏后出现黑屏。[现场恢复记录](K版自动息屏后黑屏.md)列出键鼠和显示电源事件、临时设置及 v0.7.0 复测条件。

## 正式路径切换

试验通过后，在 macOS 中把 J 的整个 EFI/OC 目录归档到 EFI/OCJ，将已校验的 EFI/OCK 整体移为 EFI/OC。原有 EFI/OC/OpenCore.efi 路径继续指向同版引导器。读回完整分区后逐项核对了 191 个文件、95 个目录，原 EFI/ubuntu、EFI/BOOT、GPT 布局及两个版本的配置摘要均与预期一致。实盘镜像与副本演练逐字节摘要相同，异机解压后校验通过。没有新增或改写 UEFI 启动项。

以下为当时的切换预案，已随 [OCJ 清理](ESP清理.md) 停用。

> 切换后，主板原有的 OpenCore 入口将加载 K。若进不了桌面或出现无法恢复的黑屏，先保存可取得的日志，从本轮回读确认过的 Ventoy J 救援镜像启动。按项目规则核对救援介质和内盘目标，先将现状备份到盘外并验证，再用 J 的归档清单比对 EFI/OCJ 的完整目录及所有文件。在副本上演练后，确认 EFI/OCK 可用作空闲路径，将 EFI/OC 整体移回 EFI/OCK，随后将 EFI/OCJ 移回 EFI/OC。若第二步失败，恢复刚移走的原目录。回读并比对完整 ESP、两个配置和其他引导目录，盘外归档通过后再正常重启。全程保留固件启动项和原顺序。

## 正式路径启动验收

2026-12-15 12:30（北京时间），主板自动启动，用户确认没有按 F8 手选固件项。仅检测到 Lexar 内盘，未接 Ventoy。新日志指向内盘 EFI/OC，188 个 EFI 文件通过比对，配置 SHA-256 与 10:17 实测的 K 相同，EFI/OCJ 保留 J。切换时的 191 个文件还包括 EFI 目录外的 Shell 和两份旧日志。本次依据是新增日志、配置摘要和运行结果。未直接读到未重定向的 BootOrder 和 BootNext，无法从单次行为推断持久顺序或排除一次性覆盖。

实测版本为 PR #33 合并提交 db8ead78c04f1d2bc6154267f41bbc463ff0dc95 的 K，OpenCore 1.0.8 DEBUG，macOS 15.8.3（24H241）。VBIOS 注入成功，Lilu 1.7.2、NootedRed 0.8.10、AMDRadeonX5000 和 AMDRadeonX6000Framebuffer 已加载。Vega 7（1002:1638）显示 512 MB、Metal 3，主板 DP 输出 1920 × 1080。默认 GPU 绘制并逐像素回读成功，WindowServer 启用 Metal 合成。用户确认 Dock 切换为缩放效果后，最小化和恢复均已流畅。

OpenCore 时钟按 UTC 对齐。以下摘录保留菜单和交接时间，菜单显示至选择系统约 9.39 秒，包含选择等待时间。

    00:000 00:000 OC: Storage root \EFI\OC\OPENCORE.EFI
    00:006 00:002 OC: Boot timestamp - 2026.12.15 04:30:27
    00:792 00:002 OC: Setting devprop PciRoot(0x0)/Pci(0x8,0x1)/Pci(0x0,0x0):ATY,bin_image - Success
    01:253 00:002 OCB: Showing menu...
    10:641 00:000 OCB: Should boot from 2. MacintoshHD (T:2|F:0|G:0|E:0|DEF:0)
    11:102 00:000 OC: Prelinked injection NootedRed.kext v0.8.10
    11:216 00:000 AAPL: #[EB|LOG:EXITBS:START] 2026-12-15T04:30:39

内核与统一日志使用北京时间。同期未见新增内核 Panic 或 WindowServer 看门狗报告。

    2026-12-15 12:31:11.328 Df kernel[0:7e9] Boot args: -v keepsyms=1 debug=0x100
    2026-12-15 12:31:13.472 Df WindowServer[161:32f] [com.apple.SkyLight:default] Metal compositor activated.
    2026-12-15 12:31:26.042 Df loginwindow[166:367] [com.apple.loginwindow.logging:Standard] -[LoginApp loginDone] | Enter
    2026-12-15 12:31:43.219 Df kernel[0:815] (IOAcceleratorFamily2) GPU hang:
    2026-12-15 12:32:28.714 Df kernel[0:815] (IOAcceleratorFamily2) GPU hang:

渲染探针输出如下。

    Metal devices: 1
    Device: AMD Radeon RX Renoir Graphics, removable: false
    Default: AMD Radeon RX Renoir Graphics
    Offscreen render verified: 65536 pixels

12:31:43 至 12:32:29 的采样中有 7 条 GPU hang 日志。至 12:32:34 取得 4 份 gpuRestart 报告，应用字段为空。日志条数不能直接当作独立故障次数。Edge 花屏、卡顿与这些事件之间的关系尚未确定。v0.3.0 的结论限于本机内盘启动、硬件加速和所测交互，长期稳定性、其他应用及息屏恢复仍需验证。
