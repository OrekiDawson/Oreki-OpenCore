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
- 上游复核：NootedRed 官方仓库已归档，最新 release 仍为 v0.8.10；[issue #235](https://github.com/ChefKissInc/NootedRed/issues/235) 仍开放，讨论 Sonoma+ compute/GFXOFF 路径；维护者提供的 0.9.0 测试构建尚未在本机验证，未下载或部署。

## 下一步建议

1. 该受控触发点可用于后续 A/B 验证；在此之前避免无必要的 ChatGPT 反复重启，以减少人为触发 GPU Reset。
2. 若要验证 NootedRed 上游试验版本，先按任务书完成 EFI 备份、PR/CI、写后回读和回滚路径，再考虑单次自主重启；当前未下载、未部署。
3. 建议 ChatGPT 在任务书/验收报告中引用受控重启关联，并保持 #41 为未通过；同时核对是否需要在任务书中记录本次 ChatGPT 退出/重开操作。
