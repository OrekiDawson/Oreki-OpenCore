# NootedRed GPU Reset 研究：0.9.0 复测失败、回滚与中外互联网调查（2026-12-18）

本报告记录 Oreki-OpenCore 5.53.15 下的 P0 研究：NootedRed 0.9.0 在 Oreki-Desktop 的复测、失败结论、EFI 回滚状态，以及按 5.53.15 要求开展的中外互联网与多语言调查。未修改任务书、AGENTS、ROADMAP 等受保护文档。

## 一、结论摘要

- NootedRed 0.9.0 **没有解决 #41**。第三次 0.9.0 启动（17:25:58）后，loginwindow 自动恢复 ChatGPT 与 Edge；17:28:30 出现新的 GPU Reset 报告：`Codex (Aperitif)`，Signature 1，Restart Channel **15 GFX**，系统 uptime 2:33.19。新增报告后当前枚举 gpuRestart 仍为 20（一份较早 Edge 报告被轮转出）。
- 先前 16:56–17:20 的初始“A/B 正向”不能成立为修复结论：0.9.0 在两个启动中未触发，并不代表在第三次启动/登录自动启动条件下稳定。保留此前两次成功观察，但把结论改为 **0.9.0 试验不支持 #41 修复**。
- 已把当前 EFI 的 `NootedRed.kext` 回滚为 0.8.10；**17:41:46 重启后实际加载 0.8.10 验证通过**；config.plist 未改、ocvalidate 通过。17:43:52 loginwindow 自动恢复 ChatGPT/Edge；17:49:37 手动重开 ChatGPT；截至 17:51:23 无新 GPU Reset。0.9.0 的这次关机新增一个 shutdownStall（累计 12），未新增 Kernel panic。
- 上游官方 issue #235 仍开放；维护者提供的 0.9.0 测试构建针对 Raven compute GFXOFF 工作，维护者称 Renoir 表现更严重且暂无思路。官方 FAQ 的 `allowMetalTransferSession=false` 变通在本机自 12-15 13:09 已设置，但之后仍发生多次 Codex/Edge GPU Reset，**该变通在本机不足以解决问题**。
- 检索到社区实验分支 `xwe86/NootedRed-dev`（GitCode 镜像 `weixin_47785647/NootedRed-dev`），其 2026-11-18 提交默认在 Renoir 上跳过 compute 提交 Hook，并加入 `-NRedComputeSubmit` / `-NRedNoComputeSubmit` 等救援参数。该分支仅 1 星、非官方、未在 5600G/macOS 15.8.3 验证，且含大量其他实验改动，**本轮不部署**；仅列为后续需源码审计和受控 A/B 的候选。

## 二、5.53.15 检索范围与方法

- 主要 P0：`Codex (Aperitif)`/ChatGPT 启动触发的 GPU Reset 与登录自动启动条件。
- 目标与约束：macOS 15.8.3、Ryzen 5 5600G、AMD Radeon RX Renoir（1002:1638）、NootedRed 0.8.10/0.9.0、SMBIOS Macmini8,1、OpenCore 1.0.8 DEBUG。
- 使用渠道：GitHub 官方仓库/Issue/提交/Release、NootedRed 官方站点变更、AMD OS X 论坛、中文远景论坛、GitCode/GitHub 社区分支、土耳其 osxinfo 论坛；按英文、中文、日文、韩文、俄文检索相关关键词。
- 交叉核对：把 0.9.0 的源码/构建提交、维护者 issue 评论、社区分支源码与本机日志分开标注；社区经验不替代 Oreki-Desktop 实机结果。
- 已知限制：日文、韩文、俄文检索未得到足够的可独立交叉验证的 5600G/15.8.3 实测样本；俄文与日文检索有大量非相关结果。后续仍需扩大跨语言资料覆盖。

## 三、本机复测与新失败证据

- 17:25:58 第三次加载 NootedRed 0.9.0 启动；`kmutil` 与 OpenCore 日志均确认 0.9.0。
- 登录后 ChatGPT 与 Edge 被 loginwindow 自动恢复：
  - ChatGPT PID 673，启动时间 17:28:04；
  - Microsoft Edge PID 675，启动时间 17:28:05。
- 17:28:30 生成 `Kernel_2026-12-18-172830_Oreki-Desktop.gpuRestart`：
  - Application：`Codex (Aperitif)`；Version：8154.108；
  - Signature：1；Restart Channel：15 GFX；OS：15.8.3 (24H241)；
  - report 内 Uptime：0:02:33.194309；FirstPendingCB 为 Codex Aperitif 的 Metal 提交。
- 当前枚举：`gpuRestart` **20**（新增 17:28 报告，一份旧的被轮转）、`Kernel-*.panic` 11、`shutdownStall` 11、userspace watchdog `.spin` 10；这次没有新增 Kernel panic。
- 对照历史事件：12-15 启动内也有 uptime 约 1–2 分钟即出现的 Codex/Edge GPU Reset；说明这是既有 #41 模式，并非本轮新引入。0.9.0 没有消除它。
- 17:14（ChatGPT 已退出）与 17:25（ChatGPT、Edge 运行中）两次重启都没有新 Kernel panic，各新增一个 shutdownStall；旧 0.8.10 启动 16:57 关机才出现 watchdogd panic。该差异只是一次观察，尚未构成“0.9.0 修复关机”的充分证据。

## 四、上游与社区研究结果

### 4.1 官方 NootedRed

- GitHub 镜像 `ChefKissInc/NootedRed` 已归档，活跃开发在 `git.chefkiss.dev/AppleHax/NootedRed`；forge HEAD `1fe66266`（2026-11-21）相对 v0.8.10 多 151 个提交。GitHub mirror 最新 artifact 为 0.9.0（2026-10-10，commit `9ff85a66`，143 个提交）；其后 forge 提交主要是许可证、构建与迁移，没有发现新的驱动功能修复。
- [Issue #235](https://github.com/ChefKissInc/NootedRed/issues/235) 仍 OPEN（更新至 2026-11-05），标题为 Sonoma+ 特定 compute 任务（如壁纸解码）可能挂起。
- Issue 顶部维护者说明：已找到工作区变通（`allowMetalTransferSession=false`）；2026-06-02 维护者发布 Raven compute GFXOFF 测试构建 0.9.0；2026-06-03 评论称 Renoir 行为“看起来像应用 GFXOFF 工作区后更严重的 Raven”，并表示暂无思路。
- 官方本次 0.9.0 包含 `computeSubmitCommandBuffer` 提交 Hook 和 `a9ac3fd`（Reset GFXOFF timer before compute submissions）；本机 0.9.0 源码含这些提交，但新的 `Restart Channel 15 GFX` 仍出现。
- 官方 FAQ 变通（新用户 setup 与已有桌面两条路径）在 [官方站点提交 f48b982](https://git.chefkiss.dev/ChefKiss/Website/commit/f48b98265e51c3c6e4f72570a1fdff7f4927ef89) 中给出；本机 `/Library/Preferences/com.apple.coremedia.plist` 的 `allowMetalTransferSession=0` 自 12-15 13:09 起生效，但之后多个 Codex/Edge GPU Reset 仍发生。

### 4.2 社区分支 NootedRed-dev

- GitHub `xwe86/NootedRed-dev`，GitCode 镜像 `weixin_47785647/NootedRed-dev`；创建于 2026-11-18，约 1 星，非官方分支，无 release；运行源码基线为 2026-10-10 上游快照。
- 其 `f1b64c8`（2026-11-18）标题为“X5000: 默认跳过 Renoir compute 提交 Hook，补充启动救援参数”。提交说明称 Renoir 的 compute 提交路径安装 GFXOFF 通知 Hook 后出现过 `computeUQ` 通道超时，默认跳过；新增 `-NRedComputeSubmit`、`-NRedNoComputeSubmit`、`-NRedLegacyEngineAlloc`，并记录 `NRedKernelComputeHook` 状态。
- 该分支还包含大量实验性扩展：VPF/DVPF 共享缓存补丁框架、VCN 2.2 视频、EC 背光、`-NRedDisplayFix`（OpenGL/Metal/SubmitGuard）等，默认关闭，需启动参数；其验证文档仅给 4800U + macOS 14.8.9 的模板/范围，非 5600G + 15.8.3 的已验证结果。
- 其中“跳过 Renoir compute Hook”与本机问题有直接研究关联，但当前新 Reset 的通道是 15 GFX 而非 computeUQ；不能据此断言该分支可修复本机。**风险**：非官方来源、许可证为 NOASSERTION、改动面大、单源且无独立复现，不应盲装。
- 本机桌面壁纸为 `com.apple.wallpaper.choice.aerials`（动态 Aerial，开启 Shuffle）；用户头像是 Eagle 照片，不是 Memoji。Issue #235 中“动态壁纸 / Memoji 触发登录 GPU Reset”和官方 CoreMedia 变通与本机壁纸类型相关，但本机 0.8.10 在 Aerial 壁纸下本轮暂未复现，只是 1 次启动/约 10 分钟观察；静态壁纸或关闭登录自动恢复是下一步可逆缓解候选，尚未修改用户桌面偏好。

### 4.3 其他中英文与多语言社区

- [AMD OS X：macOS Sequoia 15.7.8 – AMD Hackintosh won't sleep（Ryzen 5 5600G / NootedRed）](http://forum.amd-osx.com/threads/macos-sequoia-15-7-8-amd-hackintosh-wont-sleep-ryzen-5-5600g-nootedred.6540/)：同 CPU/核显用户报告“显示器关闭但系统不进入睡眠”，与本机 #36 自动空闲熄屏问题部分相近但并非同一症状；未给出最终修复。
- [中文远景论坛 5600G + NootedRed 讨论](https://bbs.pcbeta.com/viewthread-1990587)：有用户报告睡眠/唤醒/4K 输出可用，也有用户报告动画卡顿/死机；信息来自 2024 年旧版，需按本次 macOS/kext 版本复核，不能替代当前实机验证。
- 土耳其 osxinfo 论坛的 5600G APU 求助帖显示该平台通常需要移除 WhateverGreen、改用 NootedRed；属于平台适配经验，未提供本 GPU Reset 的根因或修复。
- 日文、韩文、俄文检索未发现能独立交叉验证上述结论的新实测；相关关键词的检索覆盖面记录见方法部分。

## 五、回滚与当前状态

- 回滚前已把 0.9.0 当前可启动 EFI 全量备份：`EFI-before-rollback.tar`，SHA-256 `143a433bcbec25cc7d140f8352bbf094ed81af491df19db03b9a35a472cef78e`，104 个文件（含 rollback 目录）；Mac 备份和 Oreki-Laptop 均有副本。
- 使用 `EFI/OC/rollback/restore-NootedRed-0810.sh` 已把 `EFI/OC/Kexts/NootedRed.kext` 恢复为 0.8.10；写入后版本为 0.8.10、二进制 SHA-256 `17233591492a0b6ad9384080d5c3c880b9177a4f90944482f871a483be00b5c7`；文件数 104 不变；config.plist SHA-256 仍为 `28aa5023dba9a0eb9c25ae6aa503651f79d30703f4d272df1f8eb327b0c94723`；OpenCore 1.0.8 ocvalidate 通过。
- **17:41:46 重启后已实际加载 0.8.10**；0.9.0 退出启动。之后约 10 分钟内 ChatGPT/Edge 自动恢复、手动重开均未见新 GPU Reset；Kernel panic 11、shutdownStall 12。回滚验证完成，但 #41 仍需长时观察，不能因一跳过 10 分钟判为通过。
- 本次回滚是私有诊断状态的恢复动作，未改 EFI 配置/ACPI/Drivers，未做新的协议层改动；任务书/AGENTS/ROADMAP 未改。

## 六、下一步优先级

1. **P0 回滚验证/复现对照**：下一轮受控重启，核验 0.8.10 实际加载；在同等“ChatGPT/Edge 打开并退出时保存登录状态”的条件下观察登录恢复是否触发 GPU Reset，补齐同条件对照。
2. **P0 #41 路线**：不因 0.9.0 单次窗口无 Reset 而宣告修复；保留官方 0.8.10 基线，审计并仅在具备来源可信、可回滚、有 5600G/15.8.3 证据后考虑跳过 Renoir compute Hook 的实验分支或应用级缓解（如禁硬件加速/避免登录自动启动）的 A/B。
3. **P1 #36**：在应用退出且无显示睡眠断言时复测自动空闲熄屏，并结合 AMD OS X 5600G 睡眠线索，区分“显示器不熄”和“系统不进睡眠”。
4. **P1 关机异常**：对比 0.8.10 回滚后的关机/重启；保留 16:57 watchdogd panic 和两次 0.9.0 shutdown_stall 证据，不把 0.9.0 的两次无 panic 当作已修复。

## 七、主要来源

- [ChefKissInc/NootedRed Issue #235](https://github.com/ChefKissInc/NootedRed/issues/235)
- [NootedRed 官方站点 allowMetalTransferSession 变通提交](https://git.chefkiss.dev/ChefKiss/Website/commit/f48b98265e51c3c6e4f72570a1fdff7f4927ef89)
- [xwe86/NootedRed-dev（GitHub）](https://github.com/xwe86/NootedRed-dev) / [GitCode 镜像](https://gitcode.com/weixin_47785647/NootedRed-dev)
- [AMD OS X 5600G + NootedRed 睡眠讨论](http://forum.amd-osx.com/threads/macos-sequoia-15-7-8-amd-hackintosh-wont-sleep-ryzen-5-5600g-nootedred.6540/)
- [中文远景论坛 5600G + NootedRed 讨论](https://bbs.pcbeta.com/viewthread-1990587)
- 本机报告：[NootedRed 0.9.0 A/B 实机测试](NootedRed-0.9.0-A-B实机测试-2026-12-18.md)
