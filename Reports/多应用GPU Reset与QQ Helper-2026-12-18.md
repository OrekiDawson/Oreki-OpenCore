# 多应用 GPU Reset 与 QQ Helper（2026-12-18）

## 结论

- 在回滚后的 NootedRed 0.8.10 上，ChatGPT/Edge 运行约 31 分钟无明显 GPU Reset；18:13:25 启动 WeChat 4.2.1、QQ 7.0.5（QQNT）与 Safari 27.2 后，**QQ Helper 连续触发 GPU Reset**：
  - 18:14:52、18:15:14、18:15:57 三份 `Kernel_2026-12-18-1814/1815…gpuRestart`；
  - 均 Application `QQ Helper`、Signature 1、Restart Channel 19 GFX；
  - 内核日志在 18:14:54–18:15:50 间重复出现 `GPURestartBegin/End`、`GPU hang`、HangState `0x0000000e`、HangFlags `0x00000005`，约数秒一轮；
  - 关闭新启动的 QQ/WeChat/Safari 后重置循环停止；18:18 复查未再新增报告，亦无新 Kernel panic。
- 这证明 #41 **不是 Codex (Aperitif) 专属触发**，当前 0.8.10 基线也不满足多应用稳定性；0.9.0 A/B 已失败并回滚，因此当前没有经过验证的 NootedRed 修复版本。
- 实验期间未修改 EFI、BIOS、SMBIOS 或安全设置；只启动/退出应用。当前系统保持 0.8.10，ChatGPT/Edge 继续运行。

## 实验经过

- 17:41:46 NootedRed 0.8.10 启动；17:43:52 loginwindow 自动恢复 ChatGPT/Edge；17:49:37 手动重开 ChatGPT；此后至 18:13 无新 GPU Reset（期间为 #36 测试做过 ChatGPT 退出/重开）。
- 18:13:25 在同一会话启动：
  - `WeChat.app` 4.2.1
  - `QQ.app` 7.0.5（bundle `com.tencent.qq`，包含 QQNT/Chromium 风格 Framework 与 QQ Helper）
  - `Safari.app` 27.2
- 18:15:40–18:16 期间关闭新应用：QQ/Safari 退出；WeChat 通过 AppleScript 退出返回“用户已取消”，但进程随后消失。循环随之停止。
- 当前 `gpuRestart` 枚举为 20（枚举轮转后）：Codex (Aperitif) 8、QQ Helper 5、Microsoft Edge H 2、WindowServer 1、iconservicesagent 1、字段缺失 3。`Kernel-*.panic` 11、`shutdownStall` 12，未新增 panic。
- 三份 QQ GPU Reset 报告和对应最早报告已保存：
  - Mac：`/Users/oreki/Backups/Oreki-Desktop/qq-gpu-reset-20261218-1815/`
  - Oreki-Laptop：`/home/oreki/dsh-backups/` 下对应副本。

## 社区与替代线索

- 中文社区文章 [“Vega 8 加速后 QQ 让整台机器死机”](https://mp.weixin.qq.com/s?__biz=MzU2MTU5ODI3MQ==&mid=2247490460&idx=2&sn=e5de51cc282cef55c185bcdb18c37da0) 描述 QQ 登录/图片路径触发 Metal/Hard Freeze，并建议在保留驱动的情况下关闭 Electron/应用级硬件加速；这是社区经验，尚未在本机验证。
- 中文社区 [AMDHelper v0.2](http://imacos.top/2024/09/03/amdhelper-v0-2/) 的检索摘要称可缓解 Chrome/QQ 等硬件加速应用引起的卡死、卡顿、花屏，并称需等待 NootedRed 修复；本页正文本次抓取失败，属未独立核实的旧资料。
- 国际社区 [InsanelyMac: howto avoid opengl crash and speed up chrome & ms edge browsers](https://www.insanelymac.com/forum/topic/358160-howto-avoid-opengl-crash-and-speed-up-chrome-ms-edge-browsers/) 提供 BFixup 等 Lilu 插件，通过降级 OpenGL 版本缓解 Chrome/Edge 崩溃；帖子较旧（2023，Big Sur/Ventura），面向 OpenGL 而非 QQNT 当前 Metal 路径。**未安装 BFixup、AMDHelper 或任何第三方补丁。**
- 本地 NootedRed 官方 Issue #235 仍将 compute/GFXOFF 等路径列为 Sonoma+ 挂起问题；本次 QQ Helper 日志的重复重置与既有 GPU Reset 模式一致，仍需单独的 QQ 触发实验隔离。

## 下一步

1. 在 0.8.10 上做单应用隔离：只启动 QQ、不启动其他新应用，观察是否复现；避免在触发循环中反复重启应用。
2. 查找并验证 QQ 自身的硬件加速开关（应用设置或启动参数），做“加速开/关”对照；同时检查 WeChat/Safari 是否只是共同负载或存在独立触发。
3. 不将社区 BFixup/AMDHelper/非官方 NootedRed-dev 直接部署；若测试，需先审计源码、确认 macOS 15.8.3 适用性、完整 EFI 备份与回滚。
4. #41 继续保持未通过；记录 0.9.0 登录自动恢复、0.8.10/QQ Helper、历史 Codex/Edge 多类事件。
