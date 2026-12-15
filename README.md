# Oreki-OpenCore

我在自己的 Ryzen 5 5600G 台式机上调试 OpenCore。这个仓库记录每版配置、实际启动结果和下一次实验为什么这样改。

我想保留原来的 Ubuntu，让 macOS 能在同一块硬盘上独立启动并用于日常工作。J 版让我第一次进了桌面，主板的 DP 已经有画面，WindowServer 还在使用软件合成。现在这台机器已在无需手选启动项的情况下从内部 SSD 启动 macOS。下一步是解决图形加速。

[下载发行版](https://github.com/OrekiDawson/Oreki-OpenCore/releases) · [安装手册](安装手册.md) · [构建与校验](Build/构建与校验.md) · [研究记录](Reports/)

## 目前做到哪里了

2026 年 12 月 14 日，J 版 EFI 首次成功进入 macOS Sequoia 15.8.3（24H241）桌面。OpenCore 1.0.8 DEBUG、iMacPro1,1，主板 DP 输出，Safari、Edge 和基本联网已验证。

[v0.2.0](https://github.com/OrekiDawson/Oreki-OpenCore/releases/tag/v0.2.0) 已发布，保留 [v0.1.0-pre.1](https://github.com/OrekiDawson/Oreki-OpenCore/releases/tag/v0.1.0-pre.1) 作为首次桌面救援基线。这版适合复现实机实验，暂不建议作为日常使用的稳定环境。图形加速尚未实现，存在白色壁纸、文字重叠及残影。

2026 年 12 月 15 日，我拔掉 Ventoy 后未手选启动项，从内部 Lexar SSD 启动并进入桌面。[内部引导实机记录](Reports/内部独立引导.md)收录了启动证据、计时和仍待核实的固件变量。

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

以下状态来自 [J 版首次桌面](Reports/首次桌面.md) 和 [内部引导实测](Reports/内部独立引导.md)，适用于这台机器及所列版本。

| 功能 | 状态 | 说明 |
| --- | --- | --- |
| macOS 安装与桌面 | 已验证 | Sequoia 15.8.3 |
| 主板 DP 输出 | 部分可用 | 1920 × 1080，7 MB 显存，软件合成 |
| Vega 7 Metal | 未实现 | Metal 设备数为 0，使用 -NRedOff |
| RTX 2060 | 不支持 macOS 图形加速 | 保留其他系统使用，隔离效果待验收 |
| 浏览器与基本联网 | 已验证 | Safari、Edge |
| RTL8125 | 待专项验收 | 已注入对应驱动 |
| Wi-Fi / 蓝牙 | 未验证 | J 版暂停相关注入 |
| NVMe / APFS | 部分可用 | 已启动并挂载，存储稳定性待验收 |
| USB | 待验收 | 已注入 USBToolBox 与映射 |
| macOS 内部 ESP 独立引导 | 已实测 | 脱离 Ventoy 进入桌面，未手选启动项，原有 Ubuntu EFI 文件保留 |
| Ubuntu 固件启动项 | 待核实 | 内部 ESP 的 Ubuntu shim 可见，未取得真实 BootOrder 清单 |
| NVRAM、音频、睡眠、关机重启 | 待验收 | 不视为已支持 |
| Apple 生态服务 | 待验收 | 非当前核心目标 |

## 接下来要做什么

| 版本 | 目标 | 状态 |
| --- | --- | --- |
| v0.1.0-pre.1 | 首次桌面与可复现基线 | 已发布 |
| v0.2.0 | 内部 ESP 独立引导 | 已发布 |
| v0.3.0 | [Vega 7 Metal 硬件加速](Reports/Vega7-K.md) | 实验中 |
| v0.4.0 | ACPI、PCIe 与启动性能 | 计划 |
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

