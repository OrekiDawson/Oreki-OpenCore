# Oreki-OpenCore 路线图

目标：macOS Sequoia 15.8.3 日常使用，保留 Ubuntu 与救援基线。以下为计划，不代表已验收。

| 版本 | 目标 | 实机验收 |
|---|---|---|
| v0.1.0-pre.1 | 首次桌面（已发布） | J 基线，未实现 Metal |
| v0.2.0 | [内部独立引导](Reports/内部独立引导.md)（已发布，内部自动启动已实测） | 拔 Ventoy 进入 macOS、Ubuntu 文件不变；固件启动项缺少直接证据 |
| v0.3.0 | [Vega 7 Metal](Reports/Vega7-K.md)（实机通过） | 内盘自动进入 K，逐像素回读、系统合成和窗口缩放通过 |
| v0.4.0 | ACPI、PCIe、启动和图形稳定性 | 设备枚举、RTX 隔离、分段启动耗时、Edge 与 GPU 异常 |
| v0.5.0 | 网络与无线 | RTL8125 双向吞吐、协商速率及丢包；AX200 Wi-Fi 连接重连；蓝牙音箱 |
| v0.6.0 | 外设与存储 | USB 映射、APFS、NTFS 安全读写、可选板载音频 |
| v0.7.0 | 电源与稳定性 | NVRAM、关机、重启、睡眠唤醒及异常恢复 |
| v0.8.0 | 日常使用与开发 | GNU、Apple SDK、SSH、常用应用及真实开发 |
| v0.9.0 | 发布候选 | 回归、救援回滚、可复现构建及脱敏文档 |
| v1.0.0 | 稳定版 | 核心功能实测通过，明确剩余限制；Apple 生态及可选功能不作硬门禁 |

网络慢可立即无重启诊断，影响 SSH 或主线时优先修复。以实际枚举为准，iperf3 与可用局域网对端建立基线，区分局域网、互联网、代理与图形卡顿，不以理论 2.5Gbps 为强制门槛。研究可信 RTL8125、AX200 驱动，原生 Wi-Fi 优先，itlwm + HeliPort 兜底。更换驱动前确保救援及本地恢复路径，不切断唯一 SSH 通道。未验证功能不得标为通过。

GNU 工具链可提前后台安装：可信国内镜像优先（CERNET、中科大、清华按覆盖选择），Intel Bottle 优先，独立进程可临时 unset proxy，官方源兜底；保留下载校验、Apple 原生工具链和系统代理，不覆盖系统工具。

模型沿用任务书：v0.2.0 Sol high，v0.3.0 Astra xhigh，v0.4.0 Astra high，后续常规任务 Sol medium，独立 Kody 治理 Sol medium。允许并行研究，不重置 Goal，按实际验收发布，技术路线由 Codex 决定。

v0.2.0 已发布。08:49 的 J 版启动结果见[内部引导报告](Reports/内部独立引导.md)。CLT 离线包优先，GNU 工具链可并行建设，保留 Apple 工具链。可在独立进程中临时取消代理并使用可信国内镜像。ESP 压缩归档须验证解压后原始 SHA-256。

2026-12-15 12:30，主板自动从内盘进入 K，实机通过 Metal 回读、WindowServer 合成和窗口缩放交互验收。见 [K 版实测](Reports/Vega7-K.md#正式路径启动验收)。EFI/OC 为 K，EFI/OCJ 为 J，完整 ESP 回读及盘外归档已通过。未改写固件启动项，BootOrder 与 BootNext 原值未直接核实。无需为此切换 Ubuntu。

现有 K 布局已核实，跳过重复部署、备份、重启和图形初始化研究。若已回退到 J 或回读出现非预期差异，先核实实际状态，按既有流程验证并部署候选版后再验收。回退方法见 [正式路径切换](Reports/Vega7-K.md#正式路径切换)。

图形实验使用独立 EFI 目录，优先从现有入口单次加载，不要求反复唤出隐藏的 GRUB 菜单。正式部署在 macOS 中沿用原有 OpenCore 首选路径 EFI/OC/OpenCore.efi，保留 EFI/BOOT、Ubuntu 及所有固件启动项和顺序，不注册新项，不写 BootOrder 或 BootNext。保留 J 版可回退目录和独立救援镜像。

v0.3.0 交付 K 版硬件加速。发布后主会话使用 GPT-6.3 Astra high 推进 v0.4.0，核实 ACPI、PCIe、RTX 2060 隔离和分段启动耗时。对照 Edge、Safari、GPU 进程与 WindowServer，排查花屏、卡顿、GPU 重置及内存映射错误。临时关闭 Edge 加速仅作对照。保留 [#36](https://github.com/OrekiDawson/Oreki-OpenCore/issues/36)，暂时禁用自动息屏，允许提前研究，正式修复并验证后关闭。

Google Drive、OneDrive 和小米云盘仅保存同一份已实机验收的稳定 IMG，使用本地验收时记录的同一个 SHA-256。每个平台先用新文件名上传并从远端回读比对，匹配后才清理该平台上一份稳定 IMG。未登录、容量不足或校验失败时保留旧文件并记录缺口。实验镜像、日志、源码及其他归档不上传。首次桌面和加速历史基线在本地与异机永久私有保存。

ROADMAP.md、任务书.md、AGENTS.md 三份文档统一维护；修改任一份时同步检查并更新另外两份，原则上同一 PR 提交，区分阶段任务与长期规则，并交付[最新 Goal Prompt](任务书.md#goal-prompt)，继承现有目标及计时。
