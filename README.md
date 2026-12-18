# Oreki-OpenCore

我在自己的 Ryzen 5 5600G 台式机上调试 OpenCore。这个仓库记录每版配置、实际启动结果和下一次实验为什么这样改。

我想保留原来的 Ubuntu，让 macOS 能在同一块硬盘上独立启动并用于日常工作。J 版让我第一次进了桌面。现在 K 版已经能让 Vega 7 实际渲染，WindowServer 也启用了 Metal 合成。

[下载发行版](https://github.com/OrekiDawson/Oreki-OpenCore/releases) · [安装手册](安装手册.md) · [构建与校验](Build/构建与校验.md) · [研究记录](Reports/)

## 目前做到哪里了

2026-12-18 的当前黑苹果稳定化、重启溯源与双设备持续在线证据见 [黑苹果稳定化验收](Reports/黑苹果稳定化验收-2026-12-18.md) 和 [双设备持续在线验收](Reports/双设备持续在线验收.md)；其中未通过、未验证和待人工验收项不得视为已修复。

[v0.4.0-pre.1 · L 版启动恢复](https://github.com/OrekiDawson/Oreki-OpenCore/releases/tag/v0.4.0-pre.1) 为预览版。[实测报告](Reports/启动恢复-L.md)记录了 BIOS 2803 开启 D.O.C.P.、DDR4-3200 与 UMA 2 GB 后，从内盘进入 macOS 的过程。L 的五秒菜单默认 Ubuntu，进入 macOS 需要选择 MacintoshHD。五应用稳定性待验收。

[v0.3.0](https://github.com/OrekiDawson/Oreki-OpenCore/releases/tag/v0.3.0) 的 K 版已通过[内盘启动和图形验收](Reports/Vega7-K.md#正式路径启动验收)。12 月 15 日 12:30，主板自动从内盘加载 EFI/OC 中的 K。窗口最小化和恢复在使用缩放效果后已流畅。**[P0 #41](Reports/P0-41.md) 尚未解决。** 微信与 Edge 出现花屏，系统发生 GPU 重置及 WindowServer 超时引发的异常重启。请保留救援环境，K 版不适合日常使用。

2026 年 12 月 14 日，J 版 EFI 首次成功进入 macOS Sequoia 15.8.3（24H241）桌面。OpenCore 1.0.8 DEBUG、iMacPro1,1，主板 DP 输出，Safari、Edge 和基本联网已验证。

[v0.2.0](https://github.com/OrekiDawson/Oreki-OpenCore/releases/tag/v0.2.0) 已发布，保留 [v0.1.0-pre.1](https://github.com/OrekiDawson/Oreki-OpenCore/releases/tag/v0.1.0-pre.1) 作为首次桌面救援基线。J 版保留软件合成，作为图形实验的回退入口。

2026 年 12 月 15 日 08:49，J 版测试时我拔掉 Ventoy 后未手选启动项，从内部 Lexar SSD 启动并进入桌面。[内部引导实机记录](Reports/内部独立引导.md)收录了启动证据、计时和仍待核实的固件变量。

## 我的硬件

| 部件 | 配置 |
| --- | --- |
| 主板 | ASUS TUF GAMING B550M-PLUS (WI-FI) |
| BIOS | 2803 |
| CPU | AMD Ryzen 5 5600G |
| 核显 | Radeon Vega 7 |
| 独显 | NVIDIA GeForce RTX 2060 12GB |
| 内存 | 16 GB |
| 存储 | Lexar NVMe |
| 有线网卡 | Realtek RTL8125 |
| 无线网卡 | Intel AX200 |
| SMBIOS | iMacPro1,1 |

## 哪些功能可以用了

以下结果来自 [J 版首次桌面](Reports/首次桌面.md)、[内部引导实测](Reports/内部独立引导.md) 、[K 版 Metal 验收](Reports/Vega7-K.md)及 [L 版启动恢复](Reports/启动恢复-L.md)，适用于这台机器及所列版本。

| 功能 | 状态 | 说明 |
| --- | --- | --- |
| macOS 安装与桌面 | 已验证 | Sequoia 15.8.3 |
| 主板 DP 输出 | 已实测 | L 版 1920 × 1080，显存 2 GB。[自动息屏后黑屏 #36](https://github.com/OrekiDawson/Oreki-OpenCore/issues/36) 待修复 |
| Vega 7 Metal | K、L 已实测 | Metal 3，65,536 像素回读匹配，WindowServer 硬件合成 |
| 图形稳定性 | P0 未通过 | [跨应用花屏、GPU 挂起、重置和异常重启](Reports/P0-41.md) |
| RTX 2060 | 不支持 macOS 图形加速 | 保留其他系统使用，隔离效果待验收 |
| 浏览器与基本联网 | 部分可用 | Safari 和 Edge 能运行，Edge 花屏和卡顿仍在排查 |
| RTL8125 | 待专项验收 | 已注入对应驱动 |
| Wi-Fi / 蓝牙 | 未验证 | J 和 K 版暂停相关注入 |
| NVMe / APFS | 部分可用 | 已启动并挂载，存储稳定性待验收 |
| USB | 待验收 | 已注入 USBToolBox 与映射 |
| macOS 内部 ESP 独立引导 | 已实测 | K 曾自动进入。L 手选 MacintoshHD，默认 Ubuntu |
| Ubuntu 固件启动项 | 待核实 | 内部 ESP 的 Ubuntu shim 可见，未取得真实 BootOrder 清单 |
| NVRAM、音频、睡眠、关机重启 | 待验收 | 不视为已支持 |
| Apple 生态服务 | 待验收 | 非当前核心目标 |

## 接下来要做什么

| 版本 | 目标 | 状态 |
| --- | --- | --- |
| v0.1.0-pre.1 | 首次桌面与可复现基线 | 已发布 |
| v0.2.0 | 内部 ESP 独立引导 | 已发布 |
| v0.3.0 | [Vega 7 Metal 硬件加速](Reports/Vega7-K.md) | 内盘自动启动、Metal 与窗口交互已实测 |
| v0.4.0-pre.1 | [L 版新 BIOS 启动恢复](Reports/启动恢复-L.md) | 预览版，Metal 回读通过 |
| v0.4.0 | 优先解决 [#41](Reports/P0-41.md) | 稳定性通过后恢复 ACPI、PCIe、RTX 隔离和启动性能工作 |
| 后续 | 硬件兼容性与稳定性 | 持续研究 |

## 如果你也想尝试

从 [Releases](https://github.com/OrekiDawson/Oreki-OpenCore/releases) 获取预览产物，阅读[安装手册](安装手册.md)及[Ventoy 引导方案](Ventoy/Ventoy-OpenCore-方案.md)。

EFI 针对上述实机配置，不保证其他设备兼容。部署前必须备份现有 EFI、核对硬件、配置自己的设备身份并完成校验。不要直接覆盖其他系统的引导文件。

仓库不分发 Apple 安装介质、真实设备身份或私有 EFI。

## 构建与实验记录

支持 Windows、Linux 和 macOS x86_64 上使用 Python 3.11 及以上版本构建。详细流程见 [EFI 构建与校验](Build/构建与校验.md)。

- [首次桌面及历史诊断](Reports/首次桌面.md)
- [内部独立引导与计时](Reports/内部独立引导.md)
- [实机开发路线图](ROADMAP.md)
- [全部研究记录](Reports/)

## 致谢

这个项目离不开开源社区。感谢 [OpenCore](https://github.com/acidanthera/OpenCorePkg)、[Lilu](https://github.com/acidanthera/Lilu)、[VirtualSMC](https://github.com/acidanthera/VirtualSMC)、[NootedRed](https://github.com/ChefKissInc/NootedRed)、[USBToolBox](https://github.com/USBToolBox/tool) 及相关开源项目的开发者。

本项目与 Apple 无官方关联。各上游组件遵循其各自的许可协议。

维护者 [Oreki](https://github.com/OrekiDawson)
