# itlwm + 蓝牙组合失败与 Ubuntu 启动恢复（2026-12-18）

## 结论

- 在蓝牙单项已稳定约 15 分钟后，加入 `itlwm.kext 2.3.0`（蓝牙三件套仍启用）做组合验证。生成的配置 SHA-256 为 `f739c19f2c9b80f9e9b55299ec77e44293faab3ae53c53bb4f67d09f0d726ddd`，**与 20:05 失败组合的配置完全相同**。
- 22:11 启动后 macOS 不稳定：SSH 抖动/失联，OpenCore 日志在 22:12 和 22:18 两次尝试 `MacintoshHD`，22:23 的日志选择了 `Ubuntu`；随后同一 MAC 的地址返回 Ubuntu SSH。macOS 当时不可达。
- 新增两份 `Kernel-*.panic`（221913、223734）以及两份 `logd-*.ips`（221445、222006）；panic 均为 `userspace watchdog timeout: no successful checkins from logd`。这与 20:11 的失败类型一致。
- 经用户协助取得 Ubuntu 访问后，在 Mac Ubuntu 内确认 EFI 为 `/boot/efi`（ESP），备份失败配置，并将 `itlwm.kext` 的 Enabled 改回 false；配置哈希回到 `b11a5795…`（与蓝牙单项稳定的配置完全一致）。22:36:11 重启，22:36:51 进入 macOS；当前已加载蓝牙三件套、未加载 itlwm，配置回读正确。
- **当前 macOS 已恢复**：1 个 console 用户、未锁屏、NootedRed 0.8.10、显示 1920×1080@165Hz、Metal 3；没有继续使用 itlwm+蓝牙组合。**当前配置不是 Wi-Fi 方案**，只是回滚后的蓝牙单项基线。

## 失败证据

| 时间 | 证据 |
|---|---|
| 22:11 | itlwm+蓝牙组合启动；配置 f739… |
| 22:12、22:18 | OpenCore 日志：`Should boot from 2. MacintoshHD`；随后系统异常/重启 |
| 22:19:13 | `Kernel-2026-12-18-221913.panic`：logd userspace watchdog timeout |
| 22:20:06 | `logd-2026-12-18-222006.ips` 等 logd 报告 |
| 22:23 | OpenCore 日志：`Should boot from 1. Ubuntu`；进入 Ubuntu |
| 22:37:34 | 另一份 `Kernel-2026-12-18-223734.panic`（logd watchdog）；当前启动之后未见新的 OpenCore 启动日志或重启动，作为失败窗口报告保留 |

新增诊断计数：Kernel panic 12 → 14；新增两份 logd `.ips`（221445、222006），当前 logd 总数为 11；gpuRestart 仍 20。OpenCore 日志显示 macOS 启动尝试失败后才出现 Ubuntu 启动；EFI 的 BootOrder 与 BootNext 未被本次恢复修改。`efibootmgr -v` 只读结果显示 BootOrder 为 `0080`，有 Boot0080/Boot0081 两个 Mac OS X 条目。

## 恢复与当前状态

- 恢复过程中，用户在本机 Ubuntu 输入了登录密码，并在 Laptop 授权把 Laptop 公钥加入 Ubuntu 的 `oreki` authorized_keys；Agent 未记录或复用该密码。此后通过 SSH 公钥完成以下操作：
  1. 读取并备份 `/boot/efi/EFI/OC/config.plist`（候选 f739…）与最近三份 OpenCore 日志到私有备份；
  2. 仅将 `itlwm.kext` 的 Enabled 从 true 改为 false；配置哈希回到 `b11a5795…`；
  3. 22:36:11 重启；22:36:51 macOS 启动，22:38 登录，实际加载 NootedRed 0.8.10 及蓝牙三件套，未加载 itlwm。
- 恢复后核验：配置 SHA-256 `b11a5795…`；boot-args `-v keepsyms=1 debug=0x100 -NRedDPDelay`；实体显示 Mi 245 HF1、1920×1080@165Hz；Metal 3；`gpuRestart=20`、`panic=14`、`logd=11`、`shutdown_stall=20`。当前启动为 22:36:51，1 个 console 用户，未锁屏。
- 失败配置与证据已私有保存于：Laptop `/home/oreki/dsh-backups/wifi-itlwm-incident-20261218-2235/`；Mac 的 `/Users/oreki/Backups/Oreki-Desktop/wifi-itlwm-heli-20261218/`。恢复过程中未删除用户数据、未改 BIOS/SMBIOS/安全设置；未对 BootOrder/BootNext 做写操作。
- 已安装 HeliPort v1.5.0（`/Applications/HeliPort.app`），但当前未加载 itlwm；它没有解决组合失败，后续是否保留取决于 Wi-Fi 方案。Ubuntu 的 Laptop 公钥是为本次救援加入的，保留以维持可恢复性。

## 解释与下一步

- 本次不是新的独立失败类型：组合配置哈希、logd panic 与 20:05/20:11 事故相同；蓝牙单项稳定而组合失败，说明 **itlwm + 蓝牙三件套的当前组合不可用**。现有证据不足以单独判定是 itlwm 本身、蓝牙与 itlwm 的组合、还是启动期间日志负载，因此不把它归为单一驱动根因。
- 下一轮必须在恢复后的 macOS 上继续：
  - 先只验证 **Wi-Fi 单项**（关闭蓝牙、只启用 itlwm + HeliPort），或先验证蓝牙关闭状态下的 **AirportItlwm-Sequoia / ForbiddenItlwm 原生路线**，不要重复当前组合；每次先备份、单变量、避开并发日志查询，异常即回滚。
  - 继续核实 `itlwm` 日志对 logd 的影响与 boot-args 的 `-v debug=0x100` 关系。
  - 蓝牙设备发现/配对与用户授权的目标设备仍未验证。
- Apple Account 仍需要用户本人键入密码/双重认证；#41 仍为 OPEN；完整第三方应用适配与启动台整理继续暂停。

## 来源

- [OpenIntelWireless itlwm 安装文档](https://openintelwireless.github.io/itlwm/Installation.html)
- [OpenIntelWireless IntelBluetoothFirmware 安装文档](https://openintelwireless.github.io/IntelBluetoothFirmware/Installation.html)
- [laobamac/itlwm（AirportItlwm-Sequoia）](https://github.com/laobamac/itlwm)
- [ForbiddenItlwm（实验性 alpha）](https://github.com/retropineaple/ForbiddenItlwm)

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
