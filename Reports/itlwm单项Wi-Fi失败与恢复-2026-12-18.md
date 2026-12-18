# itlwm 单项 Wi-Fi 仍触发 logd watchdog 并恢复（2026-12-18）

## 结论

- 蓝牙单项稳定（配置 `b11a…`）后，为进一步隔离，关闭蓝牙三件套、**只启用 itlwm 2.3.0**（其他配置不变，HeliPort v1.5.0 已安装，boot-args 不变），配置哈希 `c6f7ee6c70ad83fa66781180a71ba8a2c1704fcbe91ccb54787e05baedc131ff`。
- 22:45 启动后 macOS SSH 在 22:47 出现但命令长时间无响应；22:51 同一 MAC 返回 Ubuntu。恢复时确认新的 panic 报告：`Kernel-2026-12-18-225245.panic`，仍是 `userspace watchdog timeout: no successful checkins from logd`，`com.apple.firehose.io-wl` 队列无响应。另有新的 `logd-2026-12-18-224734.ips`。
- 由此确认：**官方 itlwm 2.3.0 在本机单独加载也会导致不可接受的 logd watchdog/启动失败，蓝牙三件套不是必要条件**。这不是 itlwm+蓝牙组合的交互问题，**itlwm 路线在本机不可用**。
- 通过 Ubuntu 救援（Laptop 公钥仍可登录）备份失败配置 `c6f7…` 和 OpenCore 日志，将 `itlwm.kext` 改回 false 并恢复蓝牙三件套 Enabled=true；配置哈希恢复为 `b11a…`。22:52:01 重新进入 macOS；当前已加载 NootedRed 0.8.10 与蓝牙三件套，未加载 itlwm。

## 测试条件与证据

| 项目 | 值 |
|---|---|
| 基线 | 22:36:51 macOS，蓝牙单项稳定版，配置 `b11a…` |
| 本轮变量 | itlwm.kext Enabled=true；IntelBluetoothFirmware/IntelBTPatcher/BlueToolFixup Enabled=false |
| 启动 | 22:45:09 重启；HeliPort v1.5.0 已安装但未加载网络 |
| 结果 | 22:47:14 macOS SSH banner；随后命令无响应；22:51 Ubuntu SSH |
| 新报告 | `Kernel-2026-12-18-225245.panic`（logd watchdog，`firehose.io-wl`）；`logd-2026-12-18-224734.ips` |
| 当前计数 | gpuRestart 20；Kernel panic 15；logd 12；shutdown_stall 20 |
| 恢复后 | 22:52:01 启动 macOS；配置 `b11a…`；1 个 console 用户；蓝牙三件套加载，itlwm 未加载 |

失败配置与最近 OpenCore 日志已复制到 Laptop：`/home/oreki/dsh-backups/wifi-itlwm-incident-20261218-2235/wifi-only-incident/`；新 panic/logd 报告在同上级目录。完整 EFI 变更为 `/Users/oreki/Backups/Oreki-Desktop/wifi-only-20261218-2245/`。

## 判断与下一步

- 官方 itlwm 2.3.0 已被两个事实反证：①与蓝牙组合时失败；②单独加载仍失败。继续重复 itlwm 已被证明无效，应更换驱动路线。
- 下一步评估 **AirportItlwm-Sequoia 2.4.0-alpha**（laobamac，原生 Wi-Fi，宣称支持 Sequoia 15.2+ 且在 15.8 测试）或以其为基础的 ForbiddenItlwm 0.8.0-alpha.1（实验性 alpha、需额外 BTLEAdvFixup/参数；风险更高；AirDrop 非当前验收必需）。先单项验证原生 Wi-Fi，再与蓝牙组合；每次完整备份、避免并发日志查询，异常立即回滚。
- HeliPort 仅是 itlwm 的管理界面，不能改变 itlwm 的失败；切换原生 AirportItlwm 后不再依赖 HeliPort，可评估移除。
- 蓝牙设备发现/配对、用户授权的 Wi-Fi 认证、Apple Account 登录仍需用户参与。`#41` 仍未收口；完整应用适配继续暂停。

## 来源

- [OpenIntelWireless itlwm](https://github.com/OpenIntelWireless/itlwm)
- [laobamac/itlwm：AirportItlwm-Sequoia](https://github.com/laobamac/itlwm)
- [ForbiddenItlwm](https://github.com/retropineaple/ForbiddenItlwm)

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
