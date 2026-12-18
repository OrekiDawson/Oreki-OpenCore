# NootedRed 0.9.0 A/B 实机测试（2026-12-18）

本报告记录 Oreki-Desktop 上一次受用户现场确认、可回滚的 NootedRed Kext A/B 测试。测试变量是 NootedRed 版本，EFI 配置、ACPI、Drivers、boot-args 均不变。未修改 BIOS/SMBIOS/安全机制。

> **17:28 复测更新：初始“正向”结论已撤回。** 第三次 0.9.0 启动后，loginwindow 自动恢复 ChatGPT/Edge；17:28:30 生成新的 `Kernel_2026-12-18-172830_Oreki-Desktop.gpuRestart`（`Codex (Aperitif)`，Signature 1，Restart Channel 15 GFX，uptime 2:33.19）。0.9.0 仍未解决 #41。磁盘 kext 已回滚；**17:41:46 已重启验证实际加载 0.8.10**，见下方“回滚验证”。详见 [进一步研究与回滚报告](NootedRed%20GPU%20Reset研究-0.9.0失败与回滚-2026-12-18.md)。

## 测试前状态与安全准备

- 基线：O 候选，NootedRed 0.8.10；当前旧启动自 2026-12-16 18:18:53 起，已发生两次与 ChatGPT/Codex Aperitif 启动相关的 GPU Reset（15:37:56、16:32:01）。
- 候选：NootedRed 0.9.0，来自项目 GitHub CI artifact 11674251731（workflow run 38064792296，head `9ff85a66`，2026-10-10；相对 v0.8.10 多 143 个提交）。二进制 SHA-256 `c61c000e729b9502dad8ed745a3875cd65115d4326cd5de54c10d5989f60114e`，x86_64，未签名；旧 0.8.10 同样未签名。
- 用户于 16:54 左右现场确认可做此测试并可在启动失败时救援。
- 备份：EFI 全量 tar `EFI-before-090.tar`，SHA-256 `3c1381c089a15424740926573c571d62fa56572e055d96c16c7e123295ba51c3`，100 个文件；解包后 100 个文件的 SHA-256 清单比对一致；另存 Oreki-Laptop `/home/oreki/dsh-backups/nootedred-090-ab-20261218-1655/`。
- 当前 EFI：disk0s1（NO NAME），config.plist SHA-256 `28aa5023dba9a0eb9c25ae6aa503651f79d30703f4d272df1f8eb327b0c94723`；OpenCore 1.0.8 的 ocvalidate 在改动前后均无问题。
- 回滚：旧 kext 放在 `EFI/OC/rollback/NootedRed-0.8.10.kext`；`restore-NootedRed-0810.sh` 和 README 位于同目录；救援说明另存 `/home/oreki/桌面/NOOTEDRED-090-RESCUE.md`。FileVault Off、autoLogin user oreki、OpenCore 含 Ubuntu EFI 入口。

## 部署

- 只替换 `EFI/OC/Kexts/NootedRed.kext`，并新增 `EFI/OC/rollback/`；重新运行 ocvalidate 通过，config.plist 哈希未变。
- 写入后回读：安装版本 0.9.0，二进制哈希 `c61c000e729b9502dad8ed745a3875cd65115d4326cd5de54c10d5989f60114e`；EFI 文件数 100 → 104（旧 kext 回滚副本 2 个文件、restore 脚本和 README 各 1 个；无 `. _` AppleDouble 残留）。
- 本次为现场授权的私有诊断 A/B，没有新增 Oreki-OpenCore 的 EFI 配置 PR；候选审计/方案见已合并的 `NootedRed-0.9.0官方CI构建审计-2026-12-18.md`。EFI 配置未改动，完整备份和回滚路径已验证。

## 重启与旧启动异常

- 16:57:40 执行 `sudo shutdown -r now`；SSH 断开。
- 新系统启动时间 17:01:21，约 17:02:31 SSH 恢复。
- 17:02:01 生成的 panic 报告经解析：`watchdog timeout: no checkins from watchdogd in 188 seconds`，`shutdown in progress, vfs shutdown not yet started`，panic 中的系统 uptime 约 46h41m，与旧 0.8.10 启动一致；它发生在旧系统关机阶段/其报告写入阶段，**不是 NootedRed 0.9.0 启动后的内核崩溃**。新启动到目前未见新的 panic。
- 旧启动的关机路径出现该 watchdogd panic，属于本次记录的新异常；可能与此前系统关机/服务状态有关，原因未确认，不将其归因于 0.9.0。

## 启动后与 A/B 结果

- macOS 15.8.3 正常启动；`kmutil` 显示 `org.ChefKiss.NootedRed (0.9.0)`；OpenCore 日志（本地 17:01，文件 `opencore-2026-12-18-090107.txt`，UTC 时间）显示 `NootedRed.kext v0.9.0` 预链接注入成功。
- 显示器由 `system_profiler` 列出：Mi 245 HF1，1920×1080，UI 165 Hz，Thunderbolt/DisplayPort；GPU 仍为 AMD Radeon RX Renoir，2 GB 显存，Metal 3。
- 第一次 ChatGPT 启动：17:03:02（PID 641）；到 17:04:02（60 秒）未产生新的 GPU Reset。
- 退出并重开：17:04:20 优雅退出；17:04:25 重开（PID 1106）；到 17:05:55（90 秒）未产生新的 GPU Reset。
- 截至 17:06:26/17:07 的检查，最新 GPU Reset 仍是旧启动的 16:32:01；没有新的 `gpuRestart` 报告。对照：0.8.10 下两次 ChatGPT 启动均在 13–20 秒内触发 GPU Reset。

## 后续：干净重启与第二次 0.9.0 启动（17:14–17:20）

- 17:14:11：ChatGPT 已优雅退出，Edge 尝试退出但主进程仍在；随后执行 `sudo shutdown -r now`。
- 17:15:04：第二次 0.9.0 启动成功；SSH 约 17:16 恢复。`last reboot` 显示 17:14 关机、17:15 重启。`Kernel-*.panic` 仍为 11 个，未新增 panic；新增一个 `shutdown_stall_2026-12-18-171421_Oreki-Desktop.shutdownStall`（shutdownStall 报告数 9 → 10）。
- 旧 0.8.10 启动的 watchdogd 关机 panic 未在这次更干净的重启中复现；但旧事件发生时 ChatGPT 正运行，测试条件不完全一致，不能据此认定根因或修复。
- 第二次启动加载的仍是 NootedRed 0.9.0；OpenCore 日志 `opencore-2026-12-18-091456.txt`（UTC 时间）显示预链接注入成功。
- 第二次启动后 Edge 于 17:17:01 自动恢复，ChatGPT 于 17:18:30 启动；截至 17:20:00（90 秒）无新 GPU Reset，`gpuRestart` 总数仍为 20。该窗口内未复现 Channel 19 GFX 触发；后续第三次启动的反例见下节。

## 第三次启动的反例（17:25–17:28）

- 17:25 在 ChatGPT 与 Edge 均运行的状态下重启（关闭前未先退出 ChatGPT/Edge）；17:25:58 第三次加载 NootedRed 0.9.0 启动。
- loginwindow 在 17:28:04 自动恢复 ChatGPT（PID 673），17:28:05 自动恢复 Edge（PID 675）。
- 17:28:30 生成 `Kernel_2026-12-18-172830_Oreki-Desktop.gpuRestart`：
  - Application：`Codex (Aperitif)`，Version 8154.108；
  - Signature 1；Restart Channel 15 GFX；Uptime 2:33.194309；
  - GPU 日志的 FirstPendingCB 为 PID 752，`Codex (Aperitif)`，Metal 提交。
- 新增 17:28 的 `gpuRestart` 报告；当前枚举仍为 20（一份较早的 Edge 报告被轮转出），未新增 Kernel panic。历史 12-15 启动也有 uptime 约 1–2 分钟的 Codex/Edge GPU Reset，说明这是既有 #41 模式，0.9.0 未消除它。
- 因而，前两次启动“无 Reset”的窗口不足以支持修复结论；两启动三次手动启动的历史观察保留，但结论撤回。
- 17:34：0.9.0 当前 EFI 已完整备份（104 文件 tar SHA-256 `143a433bcbec25cc7d140f8352bbf094ed81af491df19db03b9a35a472cef78e`），并用 `EFI/OC/rollback/restore-NootedRed-0810.sh` 将磁盘上的 `NootedRed.kext` 恢复为 0.8.10。config.plist 哈希未变、ocvalidate 通过；当前运行内核仍为 0.9.0，重启后的 0.8.10 加载尚未验证。

## 回滚验证与 0.8.10 基线观察（17:40–17:51）

- 17:40:49 在 ChatGPT/Edge 运行状态下执行重启；17:41:46 新启动，`kmutil` 显示 `org.ChefKiss.NootedRed (0.8.10)`，OpenCore 日志 `opencore-2026-12-18-094139.txt`（UTC）显示 `NootedRed.kext v0.8.10` 预链接注入成功。回滚文件已验证实际生效。
- 0.9.0 启动的这次关机关联新增 `shutdown_stall_2026-12-18-174059_Oreki-Desktop.shutdownStall`；shutdownStall 11 → 12，Kernel panic 仍为 11，没有新增 panic。
- 17:43:52 loginwindow 自动恢复 ChatGPT（PID 674）与 Edge（PID 676）；截至 17:51:23（约 7.5 分钟）没有新的 GPU Reset。
- 17:49:32 优雅退出 ChatGPT；17:49:37 手动重开（PID 1436）；截至 17:51:07（90 秒）没有新的 GPU Reset；`gpuRestart` 当前枚举仍为 20。
- 与 0.9.0 第三次启动在 loginwindow 恢复后约 25 秒触发 Codex Reset 相比，本轮 0.8.10 在相同登录恢复条件下暂未复现；但仅一个启动、一段短观察，且 0.8.10 历史启动也有多次 Reset，不能据此判定已修复。
- 为 #36 测试，17:58 退出 ChatGPT、18:02:13 重开；至 18:07:12 仍无新 GPU Reset（gpuRestart 20），0.8.10 当前 boot 17:41:46 已运行约 25 分钟。期间 Edge 持续运行；#41 仍未通过，需继续 30 分钟/五应用验收。
- 18:13:25 在同一 0.8.10 启动上新开 WeChat 4.2.1、QQ 7.0.5（QQNT）和 Safari 27.2；18:14:52、18:15:14、18:15:57 连续出现 QQ Helper GPU Reset（Signature 1、Channel 19 GFX），内核日志数秒级重复 GPURestart。关闭新开应用后循环停止。0.8.10 基线因此也不成立；详见 [多应用 GPU Reset 与 QQ Helper](多应用GPU%20Reset与QQ%20Helper-2026-12-18.md)。
- 18:21:54 仅启动 QQ（ChatGPT/Edge 仍运行），18:22:04 即出现 QQ Helper Reset，检测后立即退出；18:22:51 用 `open -a "/Applications/QQ.app" --args --disable-gpu` 启动，主进程/GPU helper 参数生效，180 秒内无新 Reset。18:26:24 退出 QQ；当前 ChatGPT/Edge 运行。说明 QQ 单应用足以触发，关闭 GPU 加速参数是初步缓解，不是驱动修复或完整验收。
- 已创建 `~/Applications/QQ-NoGPU.app`（AppleScript 启动器）及桌面符号链接，18:30:22 通过它启动 QQ；命令行含 `--disable-gpu`，到 18:31:59 无新 GPU Reset，QQ 保持运行。普通 QQ.app 未改；仍需 30 分钟与实际交互验收。
- 18:35:35 启动 WeChat、18:36:35 启动 Safari，与 QQ-NoGPU/ChatGPT/Edge 形成五应用组合；至 18:43:15 无新 GPU Reset（QQ 约 13 分钟、WeChat/Safari 约 7 分钟）。仍不足 30 分钟，未做实际交互，#41 未通过。
- 五应用继续运行至 19:07:37；QQ-NoGPU 约 37 分钟、WeChat/Safari 均超过 30 分钟，无新 GPU Reset。期间屏幕锁定、TigerVNC 观看持有 UserIsActive；无实际 UI 交互，不能替代驱动层验收，#41 未通过。

## 结论与限制

- **0.9.0 没有解决 #41**：第三次启动、loginwindow 自动恢复 Codex 后仍出现 GPU Reset（Channel 15 GFX）。前两次启动的短暂正向观察不能作为修复证据。
- **0.8.10 也没有通过多应用验证**：ChatGPT/Edge 运行约 31 分钟后，启动 WeChat/QQ/Safari 触发 QQ Helper 连续 Channel 19 GFX Reset；#41 不是 Codex 专属。当前没有已验证的修复版本。
- **#41 仍未通过**：尚未覆盖 30 分钟、多应用真实交互、物理屏验证、微信/QQ/Safari、长时负载或睡眠/唤醒；候选还是 CI artifact，不是正式 release。
- 两次 0.9.0 重启（17:14、17:25）均无新 Kernel panic，各新增一个 shutdown_stall；旧 0.8.10 启动 16:57 关机的 watchdogd panic 未在这两次复现，但测试条件和次数不同，不能据此宣告关机路径已修复。
- 已在 17:41:46 验证磁盘回滚：实际加载 0.8.10。0.9.0 当前 EFI 完整备份与 CI artifact 保留；当前系统已回到 0.8.10，0.8.10 历史失败证据仍保留。
- 建议 ChatGPT 在任务书/验收摘要中记录：NootedRed 0.9.0 A/B 复测失败，登录自动启动 Codex 仍触发 GPU Reset；回滚 0.8.10 已实测加载；0.9.0 两次重启无新 panic 但均有 shutdown_stall；0.8.10 本轮登录自动恢复与手动重开暂未复现，需继续长时观察；#41 继续未通过。
