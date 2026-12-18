# ChatGPT 使用 Skia Graphite 仍触发 GFX Reset（2026-12-18）

## 结论

- 在已回滚到官方 NootedRed 0.8.10 的基线（配置 SHA-256 `28aa5023…`，启动 21:42:23）直接启动 ChatGPT，并显式传入 NootedRed Discussion #387 中的 Skia Graphite 参数。主进程与 Codex/Skia 辅助进程的参数确认 `UseSkiaGraphite` 已启用。
- **仍在启动约 19 秒后触发两次 Channel 17 GFX Reset**：首次待处理命令为 `Codex (Aperitif)`，Metal，VMID 6；内核为 `GPU HangState 0x0e`、`FenceNotRetired`、`PerEngineReset`。Skia Graphite 这个 Chromium 渲染器变通没有解决本机 #41 触发路径中的 GPU Reset。
- 已终止 ChatGPT；内核仍为 0.8.10，未重启、未修改 EFI。未新增 Kernel panic；新增的 gpuRestart 文件被系统保存后没有保留在当前枚举目录，当前 gpuRestart 文件数仍为 20（统一日志保留事件）。

## 测试条件

| 项目 | 值 |
|---|---|
| 系统 | macOS 15.8.3、Ryzen 5 5600G、AMD Radeon RX Renoir（Vega 7，1002:1638） |
| 基线 | 21:42:23 启动的官方 NootedRed 0.8.10；`config.plist` SHA-256 `28aa5023…`；boot-args 不含 `-NRedDisplayFix` |
| 启动时间 | 2026-12-18 21:47:48 |
| 附加参数 | `--enable-skia-graphite --skia-graphite-backend=metal --enable-features=UseSkiaGraphite,SkiaGraphitePrecompilation --disable-features=UseSkiaRenderer --use-angle=metal` |
| 参数核验 | 主进程命令行包含全部参数；Codex (Aperitif) 辅助进程命令行包含 `UseSkiaGraphite` 与 `--use-angle=metal` |
| 并发负载 | 普通 QQ（含 GPU 进程）自登录后运行；ChatGPT 启动前约 5 分钟无 Reset |

## 时间线与证据

| 时间 | 事件 |
|---|---|
| 21:47:48 | ChatGPT 主进程（PID 1162）带上述参数启动 |
| 21:48:07.179 | `AMDRadeonX5000 [7:0:0]: channel 17 GFX event timeout; pending stamps [1742..1768]` |
| 21:48:09.001 | `GPU HangState 0x0000000e, HangFlags 0x00000005 ... FenceNotRetired 1, PerEngineReset 1` |
| 21:48:09.017 | 报告内 `FirstPendingCB: PID = 1178, Name = Codex (Aperitif); SubmitContext = Metal, VMID = 6`；GPU hang |
| 21:48:16.279 | 第二次 `channel 17 GFX event timeout` |
| 21:48:18 | 第二次 GPU hang；`FirstPendingCB: PID = 1331, Name = Codex (Aperitif); SubmitContext = Metal, VMID = 6` |
| 21:48:09、21:48:19 | DumpGPURestart 保存 `Kernel_2026-12-18-214809/214819*.gpuRestart`；当前枚举目录中这些新报告未保留，gpuRestart 总数仍为 20 |
| 21:48:48 后 | 终止 ChatGPT；至 21:49:18 无新 GPU Reset、无新 panic |

原始事件私有保存于 `/Users/oreki/Backups/Oreki-Desktop/nred-dev-20261218-2126/graphite-failure-2148/failure-log.txt`。

## 解释

- NootedRed Discussion #387 推荐的 Skia Graphite 路径在 Chromium 中绕过旧的 Ganesh/GL 渲染路径，但本机 ChatGPT 的触发仍发生在 Metal 提交的 GFX 通道超时，且与正常启动一样约 20 秒出现。因而本机 #41 **不能仅靠 Chromium 渲染后端切换规避**。
- 结合此前官方 0.8.10/0.9.0、社区 NootedRed-dev 0.9.0（带显示修复、compute Hook 跳过）以及这次 Skia Graphite 基线测试，当前证据更支持故障位于 NootedRed 的 Renoir/Vega 7 硬件加速路径或其与 Apple 驱动的 Metal 提交交界，而不是单一应用、VNC、启动恢复或 Chromium Ganesh 后端。
- 这仍不是完整根因闭环：需要继续定位具体命令/显存映射/驱动补丁站点；`--disable-gpu-compositing` 这类应用级规避虽然可减少个别应用 Reset，不能作为 #41 的正式收口。

## 下一步

1. 停止 App 级后端变通实验；下一轮转向 Codex Metal 提交触发时的 GFX 环形队列/任务快照与 NootedRed 补丁的源代码级对照。
2. 任何新的 EFI 候选按仓库 PR/CI 门禁准备；先区分 `-NRedDisplayFix`、surface/compute 路径和 baseline 0.8.10 的差异。
3. 仍需稳定候选后的五应用真实交互 ≥30 分钟与一次完整关机冷启动；当前不具备该条件，#41 保持 OPEN。
4. 图形 P0 收口前继续暂停完整应用适配与启动台整理。

## 主要来源

- [NootedRed Discussion #387：Use Skia Graphite on Chromium to workaround GL issues](https://github.com/ChefKissInc/NootedRed/discussions/387)
- [ChefKissInc/NootedRed Issue #235](https://github.com/ChefKissInc/NootedRed/issues/235)
- [xwe86/NootedRed-dev issue #2](https://github.com/xwe86/NootedRed-dev/issues/2)
- 本机 `Kernel` 统一日志与私有备份（2026-12-18 21:48）

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
