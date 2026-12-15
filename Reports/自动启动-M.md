# M 版内盘自动启动

目标为在当前 BIOS 下无按键进入 macOS，并保留同一菜单中的 Ubuntu。使用 Build/生成图形引导.py 的 --macos-m 参数提供已核验的本机 ROM。以 [L 版](启动恢复-L.md)为基线，保留五秒倒计时、Ubuntu 名称和 shim 路径、12 段 MMIO 白名单及图形配置，只去掉 OpenCore 私有易失的 OCBt0090 和 OCBtNext。不改固件 BootOrder、BootNext、共享卷标或 GRUB。

L 日志先处理一次性 Ubuntu，再从 Boot0080 注册 MacintoshHD。13:23 的 K 日志在没有该一次性选择时先从 Boot0080 注册 MacintoshHD。按 [OpenCore 1.0.8 选择逻辑](https://github.com/acidanthera/OpenCorePkg/blob/1.0.8/Library/OcBootManagementLib/BootEntryManagement.c#L356)，首个符合条件的注册项成为默认项。菜单排序和 DEF 字段都不足以单独证明自动选择。实际结果须核对新日志、倒计时、无按键情况与当前系统。

部署只更新内盘 EFI/OC/config.plist。先核对本轮盘外完整镜像并在副本演练，写后比对整个分区、GPT、清单和配置。保留已验证的 Ubuntu 独立入口。失败后停止重试，从 Ubuntu 或其他可用救援入口取证，核对当轮备份和现状，在目标确认后仅恢复 L 配置并回读。禁止直接覆盖共享分区。自动返回 SSH 救援的能力未验证时，按任务书安排现场协助。

计划重启前保存原会话、Goal、累计计时和实验现场。重启后核对实际 EFI、SSH、网络、代理、自动登录、原会话恢复与模型门禁。启动验收与 [#41](P0-41.md) 五应用至少 30 分钟稳定性验收分开记录。

## 2026-12-15 写盘与回读

[PR #46](https://github.com/OrekiDawson/Oreki-OpenCore/pull/46) 合并提交 014bd00eba977aa5102a00f7385779c2ae258e23 通过三平台 CI。由干净提交和固定依赖重建，DEBUG 与 RELEASE 均在恢复四项私有身份后通过 ocvalidate 1.0.8。实盘沿用 DEBUG。通用构建包的回退加载器与共享 ESP 的 EFI/BOOT 不同，部署排除该目录。OC 文件及 Ubuntu 名称文件比对仅有配置变化。

| 核对对象 | SHA-256 |
| --- | --- |
| L 写前 ESP 及异机回读 | 7f612c175892bc026d0e4b6ce2b7e027ae353057b71699ba5dd0c3270efe17b3 |
| M 的 EFI/OC/config.plist | f37918168175297609919ae5d68480539de88e1a275a091d477dfe9abf8e897d |
| M 写后完整 ESP 及异机回读 | 67f3b4a9201a4885558ce635362c2742837baa6bcbc16345c7c8530828366065 |
| M 的 100 项 EFI 清单 | 42dd98520589b79e2b498886fdf0286f0b8a71a9379824b1c1e474162172f462 |

从分区根目录递归扫描，取相对路径以 EFI/ 开头的所有普通文件，包含隐藏文件和临时回滚配置。排除根目录的 8 份 OpenCore 日志与 shellx64.efi。清单按相对路径排序，每行用小写十六进制摘要、两个空格、相对路径和 LF 组成。实际分区共 109 个文件、49 个目录。写前后均以压缩包传至异机，重新下载、解压、只读挂载并核对文件。已在完整副本上演练从 L 切换到 M 再还原到 L。第一次暂存时本地回读文件归 root 所有，普通用户校验中止。核实暂存与原清单完全符合预期后以只读权限复核并继续。最终只改 EFI/OC/config.plist，GPT、Ubuntu、EFI/BOOT、原有临时文件和其余内容不变。未改固件启动项。

**首次启动前的准备。** 写入配置时系统仍运行 L。macOS 已启用自动登录和 SSH，自动睡眠与息屏维持关闭。离线模拟覆盖网络未就绪、同次启动去重以及未确认的启动连续发生时暂停自动恢复。模拟无法验证失败后固件能否自动返回可用的 SSH 救援系统。首次验收须保证现场可救援，正常路径全程不按键，手选情况另记。

## 首次启动前的救援依据

回查同一主板 13:55 的 OpenCore 1.0.8 日志。Apple 引导器返回失败后，主板端停留在 OpenCore 的选择流程中，日志仅确认再次显示菜单。

    04:285 00:002 OCB: Should boot from 2. MacintoshHD (T:2|F:0|G:0|E:0|DEF:0)
    14:779 00:033 OCB: StartImage failed - Aborted
    18:134 00:002 OCB: Showing menu...

[选择器源代码](https://github.com/acidanthera/OpenCorePkg/blob/1.0.8/Library/OcBootManagementLib/OcBootManagementLib.c#L439)在做出选择后将倒计时清零，启动失败后可重新显示菜单。[L 的 SSH 基线](启动恢复-L.md#重启前的桌面与局域网基线)只覆盖 macOS 正常运行时的网络。没有证据表明引导失败后能自动进入 SSH 救援系统。正常验收全程不按键。若失败退回菜单，由在场人员选择 Ubuntu 进行恢复，并将人工恢复单独记录。

## 2026-12-15 18:11 强制重启后的核对

用户确认关掉显示器后无法恢复画面，随后强制重启，登录或打开 Codex 有人工参与。关屏发生在 L 仍在运行时。缺少当时的实屏与完整 DP 事件，未证实是空闲超时或内核崩溃。单独跟踪 [#36](K版自动息屏后黑屏.md)。

M 使用 PR #46 的 014bd00eba977aa5102a00f7385779c2ae258e23。新日志来自内盘 EFI/OC，另用完整分区 109 项清单逐文件比对（包括 EFI 外的 8 份旧日志与 shellx64.efi），全部匹配，GPT 一致，仅多本次日志。重启后 ESP SHA-256 为 7fabb2830872c01fe3e9cf1aaca09dd750024774d8ab0ce2ac82291a65a5adae。OpenCore 从 Boot0080 先注册 MacintoshHD，另注册 Ubuntu，指向原 shim。没有 L 的临时选择变量。菜单仅显示 1.856 秒便选择了 MacintoshHD，未等待完整五秒。无按键自动启动未通过验收。未验证菜单手选 Ubuntu 进入系统。以下为 UTC 启动日志摘录。

    00:000 00:000 OC: Storage root \EFI\OC\OPENCORE.EFI
    00:005 00:002 OC: Boot timestamp - 2026.12.15 10:11:18
    00:906 00:002 OCB: Building entry from Boot0080
    01:225 00:002 OCB: Showing menu...
    03:081 00:002 OCB: Should boot from 2. MacintoshHD (T:2|F:0|G:0|E:0|DEF:0)
    03:195 00:003 OCABC: MMIO devirt end, saved 131072 KB
    03:199 00:002 OCABC: Valid slides - 88-94
    03:975 00:003 AAPL: #[EB|LOG:EXITBS:START] 2026-12-15T10:11:22

北京时间 18:11:20 新内核启动。显示器在线，主板 DP 输出 1920 × 1080、60 Hz，Vega 7 显存 2 GB，Metal 3，NootedRed 0.8.10 已加载。WindowServer 启用 Metal 合成。18:13:07 登录采样器读取原检查点，18:14:10 代理网络探测通过。局域网对端收到桌面 SSH 协议标识，未验证入站认证。HTTP 和 HTTPS 代理开启，GitHub 请求返回 200。原会话和 Goal 创建时间均匹配，累计时间继续增加。自动登录处于开启状态，因人工参与无法判定全自动续接成功。

**#41 本轮失败。** 18:13:30 通道 19 超时，随后出现 GPU hang。首个待处理命令来自 Codex (Aperitif)，不足以认定根因。该事件发生在 M 加载后，不能用来解释此前 L 的关屏故障。至 18:16 初次取证未发现同次启动新增的独立 gpuRestart 文件或 Panic。采样时仅有 Codex、Edge 和 Finder，五应用有效联合观察为零。事后离屏回读通过，未继续升载。

    2026-12-15 18:11:58.676 Df kernel[0:817] Boot args: -v keepsyms=1 debug=0x100
    2026-12-15 18:11:58.676 Df kernel[0:81b] Boot args: -v keepsyms=1 debug=0x100
    2026-12-15 18:12:00.315 Df WindowServer[161:335] [com.apple.SkyLight:default] Metal compositor activated.
    2026-12-15 18:12:06.516 Df loginwindow[166:368] [com.apple.loginwindow.logging:Standard] -[LoginApp loginDone] | Enter
    2026-12-15 18:13:30.596 E  kernel[0:84c] (AMDRadeonX5000) [8:0:0]: channel 19 GFX event timeout; pending stamps [6843..6869]
    2026-12-15 18:13:32.432 Df kernel[0:84c] (IOAcceleratorFamily2) GPU hang:
    Metal devices: 1
    Device: AMD Radeon RX Renoir Graphics, removable: false
    Default: AMD Radeon RX Renoir Graphics
    Offscreen render verified: 65536 pixels

## 18:20 微信花屏与图形通道重启

[现场反馈](https://github.com/OrekiDawson/Oreki-OpenCore/issues/41#issuecomment-7731539685)记录微信和部分桌面出现严重块状花屏，菜单栏及 Dock 可见，用户未感到卡顿。M 的 SMBIOS 为 iMacPro1,1。18:20:38 微信在前台，18:20:49 前台为 Codex。该段还有 Edge 与 Finder，缺少 Safari。18:18 至 18:22 的显存可用量采样最低为 1,092,321,216 字节，采样无法排除瞬时压力或映射错误。

    18:20:42.131 AMDRadeonX5000 channel 23 GFX event timeout
    18:20:42.753 IOAcceleratorFamily2 GPURestartBegin stampIdx=23 type=2
    FirstPendingCB: Codex (Aperitif), SubmitContext = Unknown, VMID = 4
    18:20:42.766 IOAcceleratorFamily2 GPU hang:
    18:20:42.773 IOAcceleratorFamily2 GPURestartEnd stampIdx=23 type=2

图形通道确实重启。没有单独的 gpuRestart 文件也应判失败。未取得故障瞬间的系统截图与实屏配对，未发现同期 WindowServer Watchdog 或新 Panic。命令队列和前台应用只说明时间相关性。保留 #41，不把显示器关闭后的强制重启归因于这一事件。

## 18:24 截图时卡死和 Watchdog Panic

同一 M、iMacPro1,1 启动中，18:23:56 日志已有截图进程活动。18:24:00 与 18:24:06 落盘的两张系统截图均有大面积蓝色块状损坏、斜向断裂及桌面局部破坏。原图私有保存。故障已进入系统捕获的画面，单独的外接显示链路异常无法解释该现象。18:20 微信花屏在先，不能断定截图动作引发了最初的故障。

    18:24:05.396 AMDRadeonX5000 channel 17 GFX event timeout
    18:24:06.030 IOAcceleratorFamily2 GPU hang
    18:24:29.640 AMDRadeonX5000 channel 6 computeUQ3 event timeout
    18:25:06.454 IOAcceleratorFamily2 GPU hang
    18:25:11.3739 WindowServer WATCHDOG (40 s)
    18:25:38.750 AMDRadeonX5000 channel 16 SDMA0 event timeout
    18:25:51.3745 WindowServer WATCHDOG (80 s)
    WindowServer main thread: SkyLight +3784606 → IOSurface +13198
    IOSurface kernel offsets: +117519, +102136, +113735, +37321
    userspace watchdog timeout: no successful checkins from WindowServer (2 induced crashes) in 120 seconds
    System uptime in nanoseconds: 911664586020

[12:58 的故障](P0-41.md)和本次都由 watchdogd 在 WindowServer 连续 120 秒未签到后触发内核崩溃。此前主线程样本集中于 Metal 和 IOAccelerator，这次两份 spin 的主线程均经过 IOSurface。相同的最终超时不证明底层原因相同。

## 18:26:55 重启后的第二次 M 核对

同为 PR #46 的 014bd00eba977aa5102a00f7385779c2ae258e23。内盘 GPT 未变，完整分区清单 109 项全部匹配，仅追加两次启动日志。回读 SHA-256 为 dfb33162498c60aad3914067134d22e330dbc5d8ebfe7b350b4e8244971b1ceb。Ubuntu shim 已注册。显示菜单至选择 MacintoshHD 经过 5.141 秒，符合五秒倒计时。用户确认开机全程未操作，五秒倒计时后无按键进入 macOS 通过。用户手动打开 Codex，客户端自动打开未验收。

    00:000 00:000 OC: Storage root \EFI\OC\OPENCORE.EFI
    00:005 00:002 OC: Boot timestamp - 2026.12.15 10:26:43
    01:227 00:002 OCB: Showing menu...
    06:368 00:002 OCB: Should boot from 2. MacintoshHD (T:2|F:0|G:0|E:0|DEF:0)
    06:487 00:002 OCABC: Valid slides - 88-94
    12:306 00:002 AAPL: #[EB|LOG:EXITBS:START] 2026-12-15T10:26:56
    2026-12-15 18:27:26.901 Df kernel[0:7fd] Boot args: -v keepsyms=1 debug=0x100
    2026-12-15 18:27:26.901 Df kernel[0:7ff] Boot args: -v keepsyms=1 debug=0x100
    2026-12-15 18:27:30.381 Df WindowServer[161:334] [com.apple.SkyLight:default] Metal compositor activated.
    2026-12-15 18:27:41.193 Df loginwindow[166:370] [com.apple.loginwindow.logging:Standard] -[LoginApp loginDone] | Enter
    2026-12-15 18:28:26.630 E  kernel[0:836] (AMDRadeonX5000) [8:0:0]: channel 17 GFX event timeout; pending stamps [3498..3520]
    2026-12-15 18:28:28.463 Df kernel[0:836] (IOAcceleratorFamily2) GPU hang:

18:28:24 登录采样恢复，18:28:26 网络代理探测成功。SSH 端口监听，局域网对端收到 SSH 协议标识，入站认证未测，HTTP 代理请求成功。原会话 ID、Goal 创建时间与累计时间连续。18:28:28 的独立 GPU Reset 报告列出通道 17 GFX，首个待处理命令来自 Codex (Aperitif)。本轮 #41 再次失败，停止升载，五应用联合有效观察为零。上次内核崩溃报告在本次开机后落盘，按运行时间归入上次启动。
