# NootedRed 0.9.0 A/B 实机测试（2026-12-18）

本报告记录 Oreki-Desktop 上一次受用户现场确认、可回滚的 NootedRed Kext A/B 测试。测试变量是 NootedRed 版本，EFI 配置、ACPI、Drivers、boot-args 均不变。未修改 BIOS/SMBIOS/安全机制。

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
- 第二次启动后 Edge 于 17:17:01 自动恢复，ChatGPT 于 17:18:30 启动；截至 17:20:00（90 秒）无新 GPU Reset，`gpuRestart` 总数仍为 20。可见 0.9.0 在两个启动、三次 ChatGPT 启动及 Edge 运行下未复现原来的 Channel 19 GFX 触发。

## 结论与限制

- 初始及后续 A/B 结果为**正向**：0.9.0 两次启动成功，三次 ChatGPT 启动/重开及 Edge 运行均未复现 Channel 19 GFX Reset，显示枚举也正常。此结果支持继续验证 NootedRed 0.9.0。
- **#41 仍未通过**：尚未覆盖 30 分钟、多应用真实交互、物理屏验证、微信/QQ/Safari、长时负载或睡眠/唤醒；候选还是 CI artifact，不是正式 release。
- 已测试一次 0.9.0 干净重启：成功，无新 Kernel panic，但出现 shutdown_stall 报告；旧 0.8.10 启动的 watchdogd 关机 panic 未在 ChatGPT 已退出的该次重启中复现，仍缺少相同应用条件下的对照。
- 未执行回滚；回滚 kext、脚本、完整 EFI 备份均保留。两个 0.9.0 启动和三次 ChatGPT 启动中，整机重启两次（分别用于首次启用和干净重启验证）；应用退出/重开属于应用级测试。
- 建议 ChatGPT 在任务书/验收摘要中记录：NootedRed 0.9.0 初始 A/B 正向但 #41 未通过；0.9.0 下一次干净重启无新 panic、存在 shutdown_stall；旧 0.8.10 启动在关机时出现 watchdogd panic；需继续多应用和长时间验收。
