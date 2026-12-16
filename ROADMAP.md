# Oreki-OpenCore 路线图

目标：macOS Sequoia 15.8.3 稳定宿主及 VMware Fusion 多平台开发工作站，保留 Ubuntu 救援路径。以下为计划，不代表已验收。

| 版本 | 目标 | 实机验收 |
|---|---|---|
| v0.1.0-pre.1 | 首次桌面（已发布） | J 基线，未实现 Metal |
| v0.2.0 | [内部独立引导](Reports/内部独立引导.md)（已发布，内部自动启动已实测） | 拔 Ventoy 进入 macOS、Ubuntu 文件不变；固件启动项缺少直接证据 |
| v0.3.0 | [Vega 7 Metal](Reports/Vega7-K.md)（已发布，硬件加速通过，稳定性未通过） | 内盘自动进入 K，逐像素回读、系统合成和窗口缩放通过 |
| v0.4.0-pre.1 | [L 版启动恢复](Reports/启动恢复-L.md) | 新 BIOS 实机手选启动通过，图形稳定性待验收 |
| v0.4.0 | P0 图形稳定性优先，随后 ACPI、PCIe、启动 | 六应用混合负载无花屏、VS Code 实际开发流畅；随后设备枚举、RTX 隔离、分段启动耗时 |
| v0.5.0 | 网络与无线 | RTL8125 双向吞吐、协商速率及丢包；AX200 Wi-Fi 连接重连；蓝牙音箱 |
| v0.6.0 | 外设与存储 | USB 映射、APFS、NTFS 安全读写、可选板载音频 |
| v0.7.0 | 电源与稳定性 | NVRAM、关机、重启、睡眠唤醒、独立验证自动息屏后 DP 恢复（#36）及异常恢复 |
| v0.8.0 | 日常开发与 VMware Fusion | GNU、Apple SDK、SSH、真实开发、跨平台快捷键与 VNC 输入、锁屏解锁画面同步、AMD 硬件虚拟化与 Fusion 实机验证 |
| v0.9.0 | 发布候选 | Windows/Linux 虚拟机长期负载与真实开发、回归、救援回滚、可复现构建及脱敏文档 |
| v1.0.0 | 稳定版 | 核心功能及 VMware Fusion 双来宾稳定运行实测通过，明确剩余限制；Apple 生态及其他可选功能不作硬门禁 |

## 阶段验收细则

网络慢可立即无重启诊断，影响 SSH 或主线时优先修复。以实际枚举为准，iperf3 与可用局域网对端建立基线，区分局域网、互联网、代理与图形卡顿，不以理论 2.5Gbps 为强制门槛。研究可信 RTL8125、AX200 驱动，原生 Wi-Fi 优先，itlwm + HeliPort 兜底。更换驱动前确保救援及本地恢复路径，不切断唯一 SSH 通道。未验证功能不得标为通过。

GNU 工具链可提前后台安装：可信国内镜像优先（CERNET、中科大、清华按覆盖选择），Intel Bottle 优先，独立进程可临时 unset proxy，官方源兜底；保留下载校验、Apple 原生工具链和系统代理，不覆盖系统工具。

SMBIOS 外接显示器专项：用户希望改为 Mac mini，优先研究 Macmini8,1（2018，Sequoia），但它原生为 Intel UHD 630，不能假定 NootedRed 兼容或能解决 #36。依据 M 实测，以 N 或下一未使用字母候选隔离实验，保留 BIOS、AMD 补丁、NootedRed、L 内存映射修复及 M 自动启动策略；核对上游当前版本支持、AGDP/AGPM、SecureBootModel、USB 映射及设备身份一致性，私有保存身份字段，不公开序列号、不擅自登录或变更 Apple 账户。验证 DP 外接显示器识别、分辨率、刷新率、热插拔、关屏恢复、Metal、WindowServer、五应用至少30分钟及 GPU 日志；#36 正式通过前仍禁用自动息屏（受控测试除外）。若不兼容，回滚本轮备份，研究 MacPro7,1 作为无内置屏幕备选，不强行采用 Macmini8,1。仅实测通过后改变正式 SMBIOS；保持 Sequoia，不升级 Tahoe。

2026-12-16 用户明确终极目标：以 macOS Sequoia 为稳定宿主，通过 VMware Fusion 运行 Windows 11 x64 和 Ubuntu 24.04 LTS x64，形成多平台开发工作站，保留实体 Ubuntu 救援。当前 P0 图形稳定性优先，不打断现有实验。v0.8.0 研究 Ryzen 5 5600G 的 SVM/AMD-V、macOS 虚拟化接口及 Fusion 实际兼容性，依据可信上游资料和实机证据选择方案，不假定 AMD 硬件虚拟化可用。v0.9.0 验证两种来宾系统安装、启动、重启、挂起恢复、网络、磁盘、共享文件及真实开发构建；在宿主内存预算内验证长时间负载与可行的并行运行，记录宿主及来宾日志、性能和稳定性。v1.0.0 必须通过 Fusion 硬件虚拟化及两种来宾稳定运行验收；软件模拟、仅安装成功或其他虚拟机软件不能替代。若架构限制导致无法实现，记录证据并由用户决定后续路线，不擅自降低目标或更改 BIOS、购买硬件。

### 图形与日用回归

v0.4.0：同一候选、同次启动，微信、QQ、Edge、Safari、Codex、Finder 实际交互至少30分钟，含截图、实屏及 GPU 日志；任何花屏、挂起、重置、Watchdog、Panic 或异常重启判失败。VS Code 使用真实项目比较正常、禁用扩展、临时禁用 GPU，正式验收恢复硬件加速。Minecraft Java 可选，不替代 Metal。#36 独立验证自动息屏及键鼠唤醒后实屏恢复，修复前禁用自动息屏（受控测试除外）。

v0.8.0：远程桌面必须通过锁屏、解锁、重连、持续画面刷新、键鼠及常用快捷键实测；保留 SSH 救援。Apple ID 登录兼容性为可选功能，按 AGENTS 安全边界处理。

## 当前阶段与历史

当前执行范围以[任务书](任务书.md)为准；长期规则见 [AGENTS](AGENTS.md)。已发布及实验记录见 [首次桌面](Reports/首次桌面.md)、[内部引导](Reports/内部独立引导.md)、[Vega7-K](Reports/Vega7-K.md)、[启动恢复-L](Reports/启动恢复-L.md)、[自动启动-M](Reports/自动启动-M.md)、[Macmini-N](Reports/Macmini-N.md)、[P0-41](Reports/P0-41.md)。

整理前完整记录见 [V5.46 历史快照](https://github.com/OrekiDawson/Oreki-OpenCore/tree/f1f469a9c399730734a8c3c301dae20fb2731124)，实机证据见 Reports；历史指令不再作为当前授权。
