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
- 18:18 时点的 `gpuRestart` 枚举为 20（枚举轮转后）：Codex (Aperitif) 8、QQ Helper 5、Microsoft Edge H 2、WindowServer 1、iconservicesagent 1、字段缺失 3。`Kernel-*.panic` 11、`shutdownStall` 12，未新增 panic。
- 三份 QQ GPU Reset 报告和对应最早报告已保存：
  - Mac：`/Users/oreki/Backups/Oreki-Desktop/qq-gpu-reset-20261218-1815/`
  - Oreki-Laptop：`/home/oreki/dsh-backups/` 下对应副本。

## 单应用隔离与 `--disable-gpu` 对照（18:21–18:26）

- 关闭 WeChat/Safari/QQ 后，ChatGPT 与 Edge 保持运行；18:21:54 仅启动 QQ，18:22:04 即生成 `Kernel_2026-12-18-182204_Oreki-Desktop.gpuRestart`（QQ Helper，Signature 1）。检测到新报告后立即退出 QQ，没有形成多次循环；18:22:29 复查无 QQ 进程。**QQ 单应用即可触发，不需要 WeChat/Safari 同开。**
- 18:22:51 使用 `open -a "/Applications/QQ.app" --args --disable-gpu` 重启 QQ：
  - QQ 主进程参数含 `--disable-gpu`；
  - QQ Helper GPU 进程参数含 `--use-gl=disabled`；
  - Renderer 参数含 `--disable-gpu-compositing`；
- 从 18:22:51 到 18:25:55（约 180 秒）没有新的 GPU Reset；QQ 一直运行。18:26:24 正常退出 QQ，恢复 ChatGPT/Edge 运行、QQ/WeChat/Safari 关闭的状态；没有新 Kernel panic。
- 当前 0.8.10 启动 gpuRestart 枚举 20：Codex 7、QQ Helper 6、Edge 2、字段缺失 3、WindowServer 1、iconservicesagent 1；Kernel panic 11、shutdownStall 12。18:22 新报告后旧 Codex 报告被轮转。
- 该结果支持“**QQ 应用级硬件加速关闭**可缓解 Metal 路径触发”的假设，但只覆盖一个 180 秒窗口，还不是驱动层修复；常规双击 QQ 不携带该参数，需要设计可恢复的启动方式后再做 30 分钟验证。

## 持久启动器与当前状态（18:30–18:32）

- 已创建用户级 AppleScript 启动器 `~/Applications/QQ-NoGPU.app`，其唯一动作是执行：

```sh
/usr/bin/open -a "/Applications/QQ.app" --args --disable-gpu
```

- 同时在桌面创建符号链接 `~/Desktop/QQ-NoGPU.app` 供持续使用；未替换或修改原 `/Applications/QQ.app`，未安装任何第三方 kext/补丁。
- 18:30:22 通过该启动器启动 QQ（PID 5289），命令行确认含 `--disable-gpu`；到 18:31:59 复查没有新的 GPU Reset（此前普通启动约 10–15 秒即触发）。当前 QQ 保持运行、ChatGPT/Edge 也运行；尚需 30 分钟、图片/聊天等实际交互验证。
- 注意：如果先以普通方式打开 QQ，再点此启动器，macOS 可能只激活已有实例而不会补上参数；应使用该启动器从“QQ 未运行”状态启动。普通双击原始 QQ.app 仍可能触发 Reset。

## 五应用组合验证（18:35–18:43）

- 在 QQ-NoGPU/ChatGPT/Edge 运行的基础上，18:35:35 启动 WeChat 4.2.1、18:36:35 启动 Safari 27.2；三者与 ChatGPT/Edge 五应用同时运行。
- 至 18:43:15 复查，`gpuRestart` 仍为 20、`Kernel-*.panic` 11、`shutdownStall` 12，无新 Reset/panic；QQ 启动约 13 分钟、WeChat/Safari 约 7 分钟。
- 这覆盖了此前多应用触发组合，初步表明 QQ 的 `--disable-gpu` 足以避免该组合下的 QQ Helper Reset；但尚未做实际聊天、图片解码、网页视频等交互，也未满 30 分钟，不能宣告 #41 修复。

## 30 分钟窗口与锁屏状态（18:43–19:07）

- 五个应用保持运行至 19:07:37：QQ-NoGPU 约 37 分钟、WeChat 约 32 分钟、Safari 约 31 分钟、ChatGPT/Edge 更久；`gpuRestart` 仍为 20、`Kernel-*.panic` 11、`shutdownStall` 12，无新 GPU Reset 或 panic。
- 用户提供的 TigerVNC 画面（18:58）显示 Mac 处于锁屏界面；19:07 检查 `ioreg` 显示 `CGSSessionScreenIsLocked=Yes`，锁定时间约 18:38:04；`pmset` 的 `UserIsActive=1` 由 `ScreensharingAgent` 持有（远程观看）。因此本 30 分钟窗口是后台应用运行/锁屏负载，不是实际聊天、图片或视频交互验收。
- 结论：`QQ-NoGPU.app` 使五应用组合通过 30 分钟背景稳定性窗口；仍不是驱动层修复，未验证 QQ 更新后参数兼容、实际 UI 交互、解锁/重启后行为；#41 未通过。

## 19:20 重启后的 QQ 花屏复测与合成关闭（19:26–19:54）

- 19:20 重启后 QQ 普通启动在登录二维码窗口再次触发 QQ Helper GPU Reset（19:26:24、19:27:25、19:28:40、19:29:10、19:30:13 等），用户 19:27:19 截图显示二维码彩色横向噪点；关闭 QQ 后循环停止。
- `--use-angle=gl` 仍触发 Reset（19:36:16，Channel 0 GFX）；`--disable-gpu-compositing` 下未再 Reset，用户确认登录二维码、主窗口、文字和图片正常。启动器已更新为 `--disable-gpu-compositing`。
- VNC 断开后的普通 QQ 对照只进入已登录主窗口，未出现登录二维码，不能完成 VNC 捕获因子的隔离；该因素列为未解决。详见 [QQ 花屏与 GPU 合成排查](QQ-花屏与GPU合成排查-2026-12-18.md)。

## 社区与替代线索

- 中文社区文章 [“Vega 8 加速后 QQ 让整台机器死机”](https://mp.weixin.qq.com/s?__biz=MzU2MTU5ODI3MQ==&mid=2247490460&idx=2&sn=e5de51cc282cef55c185bcdb18c37da0) 描述 QQ 登录/图片路径触发 Metal/Hard Freeze，并建议在保留驱动的情况下关闭 Electron/应用级硬件加速；这是社区经验，尚未在本机验证。
- 中文社区帖 [MacOS QQNT 疯狂闪退讨论](https://machbbs.com/v2ex/767163) 与 [NGA 讨论](https://ngabbs.com/read.php?tid=39522401) 提到给 QQ/Electron 添加 `--disable-gpu` 可绕过图形加速问题；与本次 `--disable-gpu` 对照一致，但社区结论仍需长期验证。
- 中文社区 [AMDHelper v0.2](http://imacos.top/2024/09/03/amdhelper-v0-2/) 的检索摘要称可缓解 Chrome/QQ 等硬件加速应用引起的卡死、卡顿、花屏，并称需等待 NootedRed 修复；本页正文本次抓取失败，属未独立核实的旧资料。
- 国际社区 [InsanelyMac: howto avoid opengl crash and speed up chrome & ms edge browsers](https://www.insanelymac.com/forum/topic/358160-howto-avoid-opengl-crash-and-speed-up-chrome-ms-edge-browsers/) 提供 BFixup 等 Lilu 插件，通过降级 OpenGL 版本缓解 Chrome/Edge 崩溃；帖子较旧（2023，Big Sur/Ventura），面向 OpenGL 而非 QQNT 当前 Metal 路径。**未安装 BFixup、AMDHelper 或任何第三方补丁。**
- 本地 NootedRed 官方 Issue #235 仍将 compute/GFXOFF 等路径列为 Sonoma+ 挂起问题；本次 QQ Helper 日志的重复重置与既有 GPU Reset 模式一致，仍需单独的 QQ 触发实验隔离。

## 下一步

1. 已创建 `QQ-NoGPU.app` 与桌面符号链接；持续验证该启动器 30 分钟及图片/聊天等实际操作（不能仅凭 180 秒/约 2 分钟宣告解决），观察极端应用负载与重启/登录后行为。
2. 检查 QQ 自身是否有持久化硬件加速开关；若没有，比较包装启动器与系统级替代方案的侵入性，优先采用用户可撤销的方案；继续五应用 30 分钟与实际交互验收。
3. 对 WeChat/Safari 做最少化对照，确认它们是否也有独立触发；不再制造 Reset 风暴。
4. 不将社区 BFixup/AMDHelper/非官方 NootedRed-dev 直接部署；若测试，需先审计源码、确认 macOS 15.8.3 适用性、完整 EFI 备份与回滚。
5. #41 继续保持未通过；当前证据：0.9.0 登录自动恢复 Codex Reset、0.8.10 QQ Helper 单应用/多应用 Reset、历史多类应用事件。
