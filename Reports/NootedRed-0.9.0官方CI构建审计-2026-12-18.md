# NootedRed 0.9.0 官方 CI 构建审计（2026-12-18）

对象：Oreki-Desktop 当前加载 NootedRed 0.8.10（O 候选，EFI 备份位于私有目录）。本报告只做上游和候选构建审计，未修改 EFI、BIOS、SMBIOS 或安全机制，未部署，未重启。

> 后续更新：2026-12-18 16:56 已按用户现场授权完成部署和 A/B 测试；17:28 在第三次启动后 loginwindow 自动恢复 ChatGPT/Edge 时出现新的 GPU Reset（Codex Aperitif，Signature 1，Channel 15 GFX），初始“两启动无 Reset”的观察不能成立；#41 仍未通过。磁盘 kext 已回滚为 0.8.10，并于 17:41:46 重启验证实际加载 0.8.10；17:43:52 登录自动恢复与 17:49:37 手动重开 ChatGPT 后截至 17:51 未见新 Reset，但仍需长时观察。详见 [A/B 实机测试](NootedRed-0.9.0-A-B实机测试-2026-12-18.md) 与 [研究与回滚](NootedRed%20GPU%20Reset研究-0.9.0失败与回滚-2026-12-18.md)。本文件其余内容保留为部署前审计事实。

## 上游现状

- GitHub 镜像 `ChefKissInc/NootedRed` 已归档；仓库描述指向正在开发的 `git.chefkiss.dev/AppleHax/NootedRed`。
- 2026-12-18 只读 clone 的 forge HEAD：`1fe66266e95b43c7679dd714e45542343c476cf1`（2026-11-21，“Update to Open Knowledge License v2”）。
- forge HEAD 相对 v0.8.10 多 **151** 个提交，涉及 GFX/SMU、显示与电源管理等多处改动；GitHub 的正式 release 最新仍为 v0.8.10。
- 关键线索提交 `a9ac3fd`（2026-06-13，`iVega/X5000: Reset GFXOFF timer before compute command submissions`）明确引用 issue #235；该 issue 仍开放，讨论 Sonoma+ compute/GFXOFF 路径。
- forge 的 CI 会发布 nightly package；但站点 HTTP（API 与 package 下载）在当前环境被 Cloudflare 403 拦截，git clone 可用。GitHub 镜像仍提供构建 artifact。

## 已下载并核验的候选

- 来源：GitHub Actions artifact `Artifacts` ID `11674251731`，workflow run `38064792296`，head `9ff85a6636a3f01d3d1dc02ae09d057605b76c3c`（2026-10-10）；下载 artifacts ZIP 的 SHA-256 为 `e82dd43953948d5012b939206f11d6d22e5abea20d18a00243fe1618b9319233`。
- artifact 内包含：
  - `macosx/x86_64/release/NootedRed-0.9.0-RELEASE.zip`（SHA-256 `6a7b2d1a5a52f1b99fc75c475a322cc5bc9f3201101ea06bdd2d9b020c9a1679`）
  - `macosx/x86_64/debug/NootedRed-0.9.0-DEBUG.zip`
  - `macosx/x86_64/releasedbg/NootedRed-0.9.0-RELEASEDBG.zip`
- 核验：CFBundleVersion `0.9.0`；x86_64；`codesign` 报告未签名（当前加载的 0.8.10 同样未签名）；release 可执行文件 SHA-256 `c61c000e729b9502dad8ed745a3875cd65115d4326cd5de54c10d5989f60114e`；dSYM 中存在 `computeSubmitCommandBuffer` / `notifyGfxAccess` 符号。
- 该 artifact 构建于 v0.8.10 后 143 个提交；与 forge HEAD 之间后续提交为 license/build/migration 等 8 个提交，没有发现额外驱动功能提交。
- 另从 issue #235 下载了较早的 0.9.0 测试构建（ZIP SHA-256 `3ff06c024ff3b12e0373521bbcb8b8f582fc87e5b046cc469c5e577b94786165`，x86_64、未签名），其构建日期早于上述 CI artifact；优先考虑 CI artifact。

## 风险与未执行项

- 候选来自活跃开发分支的 CI artifact，不是正式 release；存在启动回归或新的图形问题风险。
- 没有修改当前 EFI，也没有把 0.9.0 加载到实机。升级/回退需先备份当前可启动 EFI、核对私有设备身份、执行写后回读/SHA-256，并准备可验证的救援路径。
- ChatGPT 触发的两次 GPU Reset 说明该候选有明确 A/B 观察点；但尚未在 Oreki-Desktop 上验证，不得标记 #41 通过。

## 下一步

1. 如获得可用的救援/回滚条件，按 AGENTS 的 EFI 门禁做一次 0.8.10 → 0.9.0 CI artifact 的单变量 A/B；
2. 重启后核验实际启动、NootedRed 版本/Metal/显示，再启动 ChatGPT 观察是否仍出现 Channel 19 GFX Reset；
3. 出现启动失败、panic 或新 GPU Reset 时保存日志，停止自动重试并回滚。任何 EFI 变更需同步记录在事实性报告中，任务书/治理文档仍由 ChatGPT 维护。
