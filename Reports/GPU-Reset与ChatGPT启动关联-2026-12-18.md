# GPU Reset 与 ChatGPT 启动/重启关联（2026-12-18）

对象：Oreki-Desktop（macOS 15.8.3 24H241，O 候选，当前启动 2026-12-16 18:18:53）。数据来自进程/LaunchServices、诊断与统一日志；另做了一次 ChatGPT 优雅退出/重开测试。未修改 EFI、BIOS、SMBIOS 或安全机制，未重启整机。

## 关键证据

- `lsappinfo`/进程信息：ChatGPT 主进程 PID 36091 由 `/Applications/ChatGPT.app` 启动，LaunchServices 记录 launch time 为 **2026-12-18 15:37:36**。
- 20 秒后，**2026-12-18 15:37:56** 出现 `Kernel_2026-12-18-153756_Oreki-Desktop.gpuRestart`，GPU Reset 报告应用为 **Codex (Aperitif)**，Signature 1，Restart Channel 19 GFX；应用路径位于 `/Applications/ChatGPT.app/.../Helpers/Codex (Aperitif).app`。
- 同次内核日志在 15:38:02–15:38:04 显示 `channel 19 GFX event timeout`、`GFX is hung`、`PerEngineReset`，随后完成 GPU 重置；无同期 Kernel panic，无整机重启。
- **受控退出/重开复现**：16:30:13 通过 AppleScript 优雅退出 ChatGPT，主进程退出且其 `NoIdleSleepAssertion` 释放；16:30:13–16:31:48 ChatGPT 未运行期间没有新的 GPU Reset 报告。16:31:48 重新打开 ChatGPT（PID 41413），**16:32:01** 出现 `Kernel_2026-12-18-163201_Oreki-Desktop.gpuRestart`：GPU Reset，应用 Codex (Aperitif)，Signature 2，Restart Channel 19 GFX；约 13 秒后触发。当前启动内共有两次 GPU Reset。
- 16:32:07–16:32:09 的内核日志再次出现 `channel 19 GFX event timeout`、`channel 19 GFX is hung!`、`GPURestartEnd`；没有同期 Kernel panic 或整机重启。
- 当前可枚举 20 个 gpuRestart 报告中，Codex (Aperitif) 触发 9 次，是出现次数最多的应用；早期一份不再在当前枚举中（轮转不影响已保存的原始归档）。

## 限制与解释

- 15:37 的首次事件与 WowType 安装/验证同分钟，并非单一变量；但 16:30–16:32 这次受控退出/重开中，主动 GUI 启动操作为 ChatGPT，退出期间无 Reset，重开后约 13 秒 Reset。两次启动后均出现 Reset，说明这是当前可重复触发的应用侧条件；仍不能单独证明 NootedRed/AMD 驱动内部的具体故障点。
- 已通过 AppleScript 优雅退出并重新打开 ChatGPT；ChatGPT 对话数据由应用持久化，但如有当时未发送的输入可能受影响，用户可重新打开应用核对。没有删除任何用户数据，未修改 EFI/BIOS，未重启整机。
- 上游复核：GitHub 镜像已归档，项目已迁移到 `git.chefkiss.dev/AppleHax/NootedRed` 并持续开发；forge HEAD `1fe66266`（2026-11-21）比 v0.8.10 多 151 个提交。已下载并核验官方 CI artifact 0.9.0（2026-10-10，`9ff85a66`）：x86_64、未签名（当前 0.8.10 也未签名），包含 compute/GFXOFF 修复线索 `a9ac3fd`。详见 [NootedRed 0.9.0 官方 CI 构建审计](NootedRed-0.9.0官方CI构建审计-2026-12-18.md)。
- 后续：2026-12-18 16:56 在用户现场确认后完成 NootedRed 0.9.0 部署；17:28 第三次启动后 loginwindow 自动恢复 ChatGPT/Edge，17:28:30 再次出现 GPU Reset（Codex Aperitif，Signature 1，Channel 15 GFX）。初始观察不能支持修复结论；磁盘 kext 已回滚为 0.8.10，17:41:46 重启实际加载 0.8.10；登录自动恢复与手动重开 ChatGPT 后短时间内未见新 Reset，尚不能称修复。详见 [A/B 实机测试](NootedRed-0.9.0-A-B实机测试-2026-12-18.md) 与 [研究与回滚](NootedRed%20GPU%20Reset研究-0.9.0失败与回滚-2026-12-18.md)。#41 仍未通过。

## 下一步建议

1. 该受控触发点可用于后续 A/B 验证；在此之前避免无必要的 ChatGPT 反复重启，以减少人为触发 GPU Reset。
2. 已取得 NootedRed 0.9.0 项目 CI artifact（未部署）；验证前先确认当前可启动 EFI 备份、PR/CI、写后回读和救援/回滚路径，再考虑单次受控重启并观察 ChatGPT 启动触发点。
3. 建议 ChatGPT 在任务书/验收报告中引用受控重启关联，并保持 #41 为未通过；同时核对是否需要在任务书中记录本次 ChatGPT 退出/重开操作。
