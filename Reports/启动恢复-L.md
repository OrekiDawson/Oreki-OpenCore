# L 版实验记录

L 是 BIOS 2803 启用 D.O.C.P.、DDR4-3200 与 UMA 2GB 后的首个候选。两项设置同时变化，尚无法归因。保留原设置、AMD 补丁、ACPI、NootedRed 与本机核显固件。目标是让 Apple 引导器重新获得可用的内核加载位置。

## 证据与假设

2026-12-15 北京时间，K 的两份 DEBUG 日志显示以下差异。

| 时间 | 加载位置 | 最后证据 |
| --- | --- | --- |
| 13:23 | 88 至 255 共 168 个 | 05:589 到达 EXITBS:START |
| 13:55 | 可用数为 0，只能尝试 88，最大 0x0F6B7000 字节 | 04:534 出现 EB.MM.AKMR、Err(0xE)、EB.M.BAPr2 2 2 91075 0xb100000，14:779 返回 StartImage failed - Aborted |

OpenCore 1.0.8 的 [CustomSlide.c](https://github.com/acidanthera/OpenCorePkg/blob/1.0.8/Library/OcAfterBootCompatLib/CustomSlide.c) 将运行时页计入所需空间。[ServiceOverrides.c](https://github.com/acidanthera/OpenCorePkg/blob/1.0.8/Library/OcAfterBootCompatLib/ServiceOverrides.c) 可在估算前去除未列入白名单的 MMIO 区间的运行时属性。当前 13 段运行时 MMIO 中，PCIe ECAM 从 0xF0000000 起，占 0x8000 页。L 启用 DevirtualiseMmio，保留其余 12 段，预期减少 128 MiB 的映射需求。固件可能依赖这些映射，若布局变化、日志显示额外区间被排除或运行时服务异常，应停止并回滚。不得仅凭估算宣布启动成功。

## Ubuntu 救援与回滚

14:06 的 NO NAME 实际启动了 EFI/ubuntu/shimx64.efi。原目录缺少自定义名称，L 在旁边新增 .contentDetails，内容为 Ubuntu。由共享 ESP 的 sfdisk 布局和原始 Ubuntu 变量快照交叉核对设备路径。本机原记录无附加参数。由于 [OpenCore 1.0.8](https://github.com/acidanthera/OpenCorePkg/blob/1.0.8/Library/OcBootManagementLib/BootEntryManagement.c#L1262) 会丢弃加载参数，若遇带参数的记录则拒绝构建。仅在 RequestBootVarRouting 开启、WriteFlash 关闭时向 OpenCore 私有命名空间添加易失的 OCBt0090 和 OCBtNext，显示选择器 5 秒。部署前核对分区号、起点、长度、启动路径、完整映射和私有变量空位，遇到已有一次性启动请求则停止。禁止写固件 BootOrder 或 BootNext。L 每次启动都会重新选择 Ubuntu。先验证无按键进入 Ubuntu 并恢复 SSH、网络和会话。后续测试同一份 L 时须在倒计时内手选 macOS 并记录人工参与。手选 macOS 仅用于诊断内存分配和目标卷启动，不计入无按键启动验收。若改为无人值守测试 macOS，则先按下一字母提交撤掉临时选择的配置并验证回退路径。仅在日志和系统均确认进入目标卷后计入 macOS 实测。

## 选择器演练

隔离的 QEMU/OVMF 使用共享 ESP 副本和 OpenCore 的虚拟机回退入口。没有接入主机磁盘，未发送按键。第一次 KVM 演练停在处理器识别，改用 TCG 后，00:854 注册 Ubuntu，05:977 调用 Ubuntu shim。虚拟机没有 APFS 和 Ubuntu 根卷，未验证多系统竞争、实际系统启动或本机内存映射。

## 2026-12-15 实盘与启动结果

16:27 用户确认已进入桌面。内盘 EFI/OC 加载 L，自动选择仍指向 Ubuntu，MacintoshHD 为非默认项。本次按人工参与计，不计入无人值守验收。保留 BIOS 2803 的 D.O.C.P. 和 UMA 设置。

[PR #44](https://github.com/OrekiDawson/Oreki-OpenCore/pull/44) 的主分支提交 b55c44cf53711fde477f2e2a44272d71424e8ebe 通过三平台 CI。以此提交的救援配置函数、本机 ESP 分区标识和已验收的 K 配置重建 L，序列化结果与实盘配置逐字节一致。逐字节复现仅覆盖 EFI/OC/config.plist。原构建进程的工作目录未独立核实。完整分区只用于归档校验。

| 核对对象 | SHA-256 |
|---|---|
| 16:21 异机归档所附启动前完整 ESP 摘要 | 55e009e3c4f69d57f82f1f1fd3bf5de47104d5445dc772ad2a6c2355ef3783c6 |
| 本次启动后只读回读的 1,127,219,200 字节 | 7f612c175892bc026d0e4b6ce2b7e027ae353057b71699ba5dd0c3270efe17b3 |
| EFI/OC/config.plist | 3dd74f4309e99e624b180c5a3878ad31a1433259ed8cf7b4566e22ec455dc404 |

异机清单的 108 个文件与实盘全部匹配，仅新增本次 OpenCore 启动日志。EFI/ubuntu/.contentDetails 已存在，原 K 的 config.rollback 仅作临时回滚。内盘没有 OCJ。回退须先核对当轮盘外镜像与目标，保留 Ubuntu 独立入口、EFI/BOOT 及原固件顺序。新内存布局下 K 曾失败，后续写入 M 前以这份 L 作为回退目标。

## MMIO 和内核交接

OpenCore 时钟为 UTC。skip 0 仅覆盖 0xF0000000 至 0xF7FFFFFF，共 128 MiB。skip 1 的 12 段保留运行时属性。可用位置从 0 恢复到 7，范围为 88 至 94，实际选择 88。Apple 引导器进入 EXITBS，后续 macOS 内核和登录日志确认交接成功。无法单凭这些结果断言所有内存布局均可用。

    00:000 00:000 OC: Storage root \EFI\OC\OPENCORE.EFI
    00:002 00:000 OC: Boot timestamp - 2026.12.15 08:24:14
    00:150 00:000 OCABC: Got rendezvous with OpenRuntime r12
    00:151 00:000 OC: Driver OpenRuntime.efi at 0 is successfully loaded!
    00:491 00:000 OCB: Found BootNext 0090 of type 1
    02:613 00:000 OCB: Should boot from 2. MacintoshHD (T:2|F:0|G:0|E:0|DEF:0)
    02:640 00:000 OCABC: MMIO devirt start
    02:641 00:000 OCABC: MMIO devirt 0xF0000000 (0x8000 pages, 0x800000000000100D) skip 0
    02:642 00:000 OCABC: MMIO devirt 0xFD200000 (0x100 pages, 0x8000000000000001) skip 1
    02:643 00:000 OCABC: MMIO devirt 0xFD600000 (0x100 pages, 0x8000000000000001) skip 1
    02:643 00:000 OCABC: MMIO devirt 0xFEA00000 (0x10 pages, 0x8000000000000001) skip 1
    02:644 00:000 OCABC: MMIO devirt 0xFEB80000 (0x82 pages, 0x8000000000000001) skip 1
    02:645 00:000 OCABC: MMIO devirt 0xFEC10000 (0x1 pages, 0x8000000000000001) skip 1
    02:645 00:000 OCABC: MMIO devirt 0xFEC30000 (0x1 pages, 0x8000000000000001) skip 1
    02:646 00:000 OCABC: MMIO devirt 0xFED00000 (0x1 pages, 0x8000000000000001) skip 1
    02:646 00:000 OCABC: MMIO devirt 0xFED40000 (0x5 pages, 0x8000000000000001) skip 1
    02:647 00:000 OCABC: MMIO devirt 0xFED80000 (0x10 pages, 0x8000000000000001) skip 1
    02:648 00:000 OCABC: MMIO devirt 0xFEDC2000 (0xE pages, 0x8000000000000001) skip 1
    02:649 00:000 OCABC: MMIO devirt 0xFEDD4000 (0x2 pages, 0x8000000000000001) skip 1
    02:650 00:000 OCABC: MMIO devirt 0xFF000000 (0x1000 pages, 0x8000000000000001) skip 1
    02:650 00:000 OCABC: MMIO devirt end, saved 131072 KB
    02:651 00:000 OCABC: Only 7/256 slide values are usable!
    02:652 00:000 OCABC: Valid slides - 88-94
    02:707 00:000 AAPL: #[EB|MBA:OUT] <"-v keepsyms=1 debug=0x100 slide=88 ">
    03:161 00:001 AAPL: #[EB|LOG:EXITBS:START] 2026-12-15T08:24:17

## macOS 实测

系统为 15.8.3，内核时间 16:24:18。OpenRuntime r12 已加载，AppleEFIRuntime 2.1 在运行，nvram 只读枚举成功。BootOrder、BootNext 未从未重定向源读到。未写变量，跨重启持久性和完整运行时服务尚待验证。

系统报告两条 8 GB DDR4，速度栏均为 3200 MHz，符合 DDR4-3200 的配置。此处未测实时电压或内存稳定性。Vega 7 1002:1638 识别 2 GB、Metal 3，DP 输出 1920 × 1080。Lilu 1.7.2、NootedRed 0.8.10、AMDRadeonX5000 与 AMDRadeonX6000Framebuffer 已加载。北京时间日志及探针结果如下。

    2026-12-15 16:24:50.646 Df kernel[0:7d3] Boot args: -v keepsyms=1 debug=0x100
    2026-12-15 16:24:58.578 Df WindowServer[161:331] [com.apple.SkyLight:default] Metal compositor activated.
    2026-12-15 16:25:04.819 Df loginwindow[167:370] [com.apple.loginwindow.logging:Standard] -[LoginApp loginDone] | Enter
    Metal devices: 1
    Device: AMD Radeon RX Renoir Graphics, removable: false
    Default: AMD Radeon RX Renoir Graphics
    Offscreen render verified: 65536 pixels

至 16:30 的初次采样未检出 GPU hang、通道超时或新 Panic。实际采样仅确认部分应用运行，[#41](P0-41.md) 五应用至少 30 分钟的连续交互仍待验收。CoreMedia 偏好仍为布尔值 false。BIOS 同时变化，未做单变量归因。

## 公开附件的验证范围

L-OC-template.zip 从本次回读提取 89 个 OC 原文件和 Ubuntu 名称文件，另附脱敏配置模板。私有身份、核显固件、绑定本机 ESP 的临时选择项和回滚副本均已移除。模板无法直接引导，实机启动结论仅适用于完整私有配置。L-OC-template.sha256 核对 91 个公开文件，SHA256SUMS 覆盖六个附件。

L-build-kit.zip 含 PR #44 合并提交的 Build、Profiles 和 Pinned。构建脚本适用本机第一分区 ESP、原 Ubuntu 启动记录与本机 VBIOS，需要自行准备经核验的私有输入。metal-probe.swift 验证离屏渲染和回读。Boot-recovery-L.md 与 Display-wake.md 分别记录本轮引导与既往息屏缺陷，不作为长期稳定性证明。

## 同次启动的部分应用观察

北京时间 16:26:27 至 17:16:38 的 283 个采样点均检测到 Codex、Edge 和 Finder，未覆盖微信与 Safari。统一日志中未检出新增 GPU hang、通道超时和分配失败，同时段诊断报告未见新增 GPU Reset、WindowServer 异常报告或 Panic。显存可用量采样最低约 1.15 GiB。前台记录无法证明每项交互或实屏均正常，五应用验收仍未完成。本轮运行的是 L，不能将结果计入已写入磁盘的 M。

## 重启前的桌面与局域网基线

2026-12-15 16:26:27 至 17:36:19（北京时间），同一次 L 启动的 394 个采样点均有 Codex、Edge 和 Finder，微信与 Safari 均缺席。统一日志显示 Metal 合成已启用，区间内未找到 GPU hang、通道超时或分配失败。按报告内的事件时间排除旧 WindowServer 和 GPU 重置记录，未见本次新增故障。五应用共同运行的有效采样时长为零。

随后在 Edge 独立标签页打开项目报告，输入中文文件名，列表正确筛选到本报告。正文顶端在键盘翻页后从视口内约 304 像素移到视口上方约 542 像素。首次翻页控件调用超时，改用正文链接聚焦后验证翻页与复位。浏览器局部截图中可辨认中文，不能证明实屏没有残影。测试后回查最近六分钟的内核日志未检出 GPU 挂起、重置或通道超时。原生窗口控制超时，缺少微信、Safari 和完整桌面交互证据。#41 仍未通过。

| 17:31 至 17:54 的独立检查 | 结果 |
| --- | --- |
| 有线接口 | LucyRTL8125Ethernet 1.2.400，en1 自动协商 100baseTX 全双工 |
| 对端到桌面 | Oreki-Laptop 访问桌面 TCP 22，收到 SSH 协议标识。入站认证未测 |
| 桌面到对端 | 8 个 ICMP 请求全部收到回复，往返均值 43.536 ms |
| 单连接 SSH 传输 | 关闭压缩，双向各 32 MiB 随机数据。桌面发送 88.92 Mbps、接收 87.29 Mbps，SHA-256 一致 |
| 接口计数 | 传输前后输入和输出错误均为 0，累计丢弃维持 4 |
| 系统代理 | HTTP、HTTPS 已启用，经本地代理请求 GitHub 返回 HTTP 200 |

传输速率包含 SSH 加密与应用处理开销。两端均未找到 iperf3，专用吞吐测试待网络阶段补齐。测试没有更改网卡、代理或远程登录设置。
