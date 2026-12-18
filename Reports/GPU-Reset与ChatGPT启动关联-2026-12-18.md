# GPU Reset 与 ChatGPT 启动时间关联（2026-12-18）

对象：Oreki-Desktop（macOS 15.8.3 24H241，O 候选，当前启动 2026-12-16 18:18:53）。数据来自本机只读进程/LaunchServices 与诊断日志；未修改 EFI、BIOS、SMBIOS 或安全机制，未重启整机。

## 关键证据

- `lsappinfo`/进程信息：ChatGPT 主进程 PID 36091 由 `/Applications/ChatGPT.app` 启动，LaunchServices 记录 launch time 为 **2026-12-18 15:37:36**。
- 20 秒后，**2026-12-18 15:37:56** 出现 `Kernel_2026-12-18-153756_Oreki-Desktop.gpuRestart`，GPU Reset 报告应用为 **Codex (Aperitif)**，Signature 1，Restart Channel 19 GFX；应用路径位于 `/Applications/ChatGPT.app/.../Helpers/Codex (Aperitif).app`。
- 同次内核日志在 15:38:02–15:38:04 显示 `channel 19 GFX event timeout`、`GFX is hung`、`PerEngineReset`，随后完成 GPU 重置；无同期 Kernel panic，无整机重启。
- 历史 20 个 gpuRestart 报告中，Codex (Aperitif) 触发 8 次，是出现次数最多的应用；本事件是当前启动内唯一的一次。

## 限制与解释

- 这是**时间关联**，不是受控复现实验；不能仅凭 ChatGPT 启动时间认定它导致 GPU Reset。
- 同一分钟还存在 WowType 安装/验证等并发操作，变量并非单一。附近没有同时段的 Kernel panic 或 WindowServer watchdog；事件是 GPU 子系统重置。
- ChatGPT 主进程当前仍在运行，且存在 Codex app-server/exec-server 进程；未擅自退出或重启它，避免干扰用户可能正在进行的 Codex 任务。
- 上游复核：NootedRed 官方仓库已归档，最新 release 仍为 v0.8.10；[issue #235](https://github.com/ChefKissInc/NootedRed/issues/235) 仍开放，讨论 Sonoma+ compute/GFXOFF 路径；维护者提供的 0.9.0 测试构建尚未在本机验证，未下载或部署。

## 下一步建议

1. 只有在用户确认 ChatGPT/Codex 当前无进行中任务时，才做一次受控退出/重启 ChatGPT 的复现实验，记录启动、GPU Reset、WindowServer 和系统日志。
2. 若要验证 NootedRed 上游试验版本，先按任务书完成 EFI 备份、PR/CI、写后回读和回滚路径，再考虑单次自主重启；当前未执行。
3. 建议 ChatGPT 在任务书/验收报告中引用本时间关联，并保持 #41 为未通过。
