# NootedRed-dev 候选失败与回滚（2026-12-18）

## 结论

- 为推进 P0 #41，部署并测试了社区分支 `xwe86/NootedRed-dev` 的最新 0.9.0 Release（commit `393de27a883d709dd27986643d330446c33df022`，CI run 44511879898），并在启动参数中启用 `-NRedDisplayFix`。候选的 `NRedKernelComputeHook=0`（Renoir 默认跳过 compute Hook）、`NRedSurfaceOverride=0`、`NRedDisplayFixEnabled=1`。
- 候选能启动并进入桌面：NootedRed 0.9.0 加载，实体显示器 1920×1080@165 Hz，Metal 3，离屏回读 65,536 像素成功；普通 QQ 的 Chromium GPU 进程也在 login 后启动。
- **候选没有解决 #41。** 21:30:52 手动启动 ChatGPT 后，21:31:16 出现 Channel 17 GFX event timeout；报告的第一个待处理命令来自 `Codex (Aperitif)`（Metal，VMID 7），21:31:18 发生 GPU Reset；21:31:24 再次 Channel 17 GFX timeout，21:31:25 再发生 GPU Reset。两次都满足 `GPU HangState 0x0e`、`FenceNotRetired`、`PerEngineReset`。候选不是可用的 #41 修复，已回滚。
- 回滚后于 21:42:23 启动 0.8.10；当前 0.8.10、原配置 `28aa…`、无 `-NRedDisplayFix`，实体显示与 Metal 3 正常，未出现新的 GPU Reset/Panic。回滚没有删除历史诊断报告。

## 候选与测试条件

| 项目 | 值 |
|---|---|
| 基线 | macOS 15.8.3 (24H241)、Ryzen 5 5600G、Vega 7 1002:1638、SMBIOS Macmini8,1、OpenCore 1.0.8 DEBUG |
| 原有配置 | `config.plist` SHA-256 `28aa5023dba9a0eb9c25ae6aa503651f79d30703f4d272df1f8eb327b0c94723`；NootedRed 0.8.10，二进制 SHA-256 `17233591492a0b6ad9384080d5c3c880b9177a4f90944482f871a483be00b5c7` |
| 候选来源 | [xwe86/NootedRed-dev](https://github.com/xwe86/NootedRed-dev) commit `393de27a883d709dd27986643d330446c33df022`；CI run [44511879898](https://github.com/xwe86/NootedRed-dev/actions/runs/44511879898)，artifact `NootedRed-Release` |
| 候选二进制 | version 0.9.0；SHA-256 `adb5ef585eecd62b9728582462a20a21fa0a266c1f9f47d7f713b1778d880927`；未签名；Xcode 16.4 / macOS 15.5 SDK 构建 |
| 修改 | 仅替换 `EFI/OC/Kexts/NootedRed.kext`，并在 `boot-args` 末尾增加 `-NRedDisplayFix`；配置文件变为 SHA-256 `ddb6e4f60ca079632f266b2f60e1ff587652e10e8daf0570b4271d0eb0a04120` |
| 校验 | OpenCore 1.0.8 `ocvalidate` 通过；候选 `kmutil` 显示 `org.ChefKiss.NootedRed (0.9.0)` |
| 备份 | 变更前完整 EFI tar 存于 Mac 的 `/Users/oreki/Backups/Oreki-Desktop/nred-dev-20261218-2126/`，并复制到 Oreki-Laptop；原配置、0.8.10 二进制与候选 artifact 都保留 |

## 测试时间线

| 时间 | 事件 |
|---|---|
| 21:25:45 | 重启进入候选 |
| 21:26:35 | 新内核启动；21:27 登录 |
| 21:28:00 | 普通 QQ 自动运行；QQ GPU/Renderer 进程存在；此阶段无 Reset |
| 21:30:52 | ChatGPT 主进程 PID 1111 启动（正常 GPU 合成；本轮 loginwindow 没有自动恢复它，因此手动启动） |
| 21:31:16 | `AMDRadeonX5000: channel 17 GFX event timeout; pending stamps [2724..2747]`；`HW Channel 0 GFX is occupied by channel 17` |
| 21:31:18 | GPU 报告 `FirstPendingCB: PID = 1123, Name = Codex (Aperitif); SubmitContext = Metal, VMID = 7`；Channel 17 GFX hang，GPURestart |
| 21:31:24 | 第二次 `channel 17 GFX event timeout` |
| 21:31:25 | 第二次 GPU hang/Reset；报告内首待处理命令为 `Codex (Aperitif)` PID 1278、Metal、VMID 7 |
| 21:31:18、21:31:28 | `DumpGPURestart` 两次保存新 gpuRestart 报告后立即以 “Removing excessive log” 删除；当前枚举仍为 20 份，统一日志保留了完整事件 |

两次重置的关键栈字段：

```text
AMDRadeonX5000 [7:0:0]: channel 17 GFX event timeout; pending stamps [2724..2747]
AMDRadeonX5000HWLibs: GPU HangState 0x0000000e, HangFlags 0x00000005:
  IndividualEngineHang 1, NonEngineBlockHang 0, FenceNotRetired 1,
  PerEngineReset 1, FullAsicReset 0
IOAcceleratorFamily2: GPU hang
FirstPendingCB: PID = 1123, Name = Codex (Aperitif); SubmitContext = Metal, VMID = 7
GPURestartEnd stampIdx=17 type=2
```

原始失败日志私有保存于同目录 `candidate-failure-2131/failure-log.txt`；本报告只保留脱敏字段。

## 运行与回滚结果

- 候选的 `NRedDisplayFixEnabled=1`、`NRedDisplayPlannerRequested=127`、`NRedDisplayFixVersion=3`、`NRedKernelComputeHook=0`、`NRedSurfaceOverride=0`；显示修复确实已加载，但仍出现同一 Codex/Metal GFX Reset。
- 故障后终止 ChatGPT，并按备份恢复。完整 tar 解包在 EFI 上出现停滞（`tar` 进程长时间处于不可中断状态），因此改从已核验备份直接恢复 `config.plist`，并确认 NootedRed 0.8.10 已恢复；最终读回：
  - `config.plist` = `28aa5023…`；
  - `NootedRed` = `0.8.10`，SHA-256 `17233591…`；
  - `boot-args` = `-v keepsyms=1 debug=0x100 -NRedDPDelay`。
- 21:42:23 重启回滚后的 0.8.10；21:44 检查：1 个 console 用户、未锁屏、`autoLoginUserScreenLocked=0`、display 1920×1080@165 Hz、Metal support Metal 3、Metal 离屏探针仍通过。gpuRestart 仍为 20、Kernel panic 12；回滚过程新增 21:25、21:41 两份 shutdown_stall（关机统计，不是 GPU Reset）；未见新的 GPU Reset/Panic。
- 当前启动是 21:42:23 的 0.8.10。后续需重新运行至少 30 分钟真实应用交互及一次冷启动对照；本轮没有候选可进入该阶段。

## 根因含义与局限

- 该实验**否定了**认为「NootedRed-dev 的 Renoir compute Hook 跳过 + surface override 关闭 + 当前显示修复」已足以解决 #41 的判断。首次待处理命令仍是 Codex (Aperitif) 的 Metal 提交，复现的是系统正在处理的同一类 GFX 通道超时，而不是单纯的启动/显示初始化失败。
- 这并不证明这些补丁本身造成 Reset，也不能据此断言社区分支的全部组合无效；它只证明**这一个候选配置在本机仍失败**，且失败发生时显示修复和 compute Hook 跳过均已生效。
- 历史事实仍成立：官方 0.8.10、官方 0.9.0、社区 0.9.0（带显示修复）均在这台机器上出现 GFX Reset；官方上游 [Issue #235](https://github.com/ChefKissInc/NootedRed/issues/235) 仍开放，社区分支 [issue #2](https://github.com/xwe86/NootedRed-dev/issues/2)、[issue #3](https://github.com/xwe86/NootedRed-dev/issues/3) 也未关闭。根因尚未闭环，不能把 #41 标记为已修复。
- 本轮未修改 BIOS/SMBIOS/安全设置，未关闭 Metal/Watchdog/自动重启，也未删除历史报告或用户数据；该候选是私有诊断 A/B，未写入公开 EFI 构建产物。

## 下一步

1. 不重复当前候选。若要继续使用社区分支，应先按仓库 PR/CI 门禁准备可复核的候选配置和回滚脚本，再单独区分 `-NRedDisplayFix` 开关、0.9.0 的其余路径以及用户态/内核补丁的影响。
2. 鉴于 Compute Hook 关闭和显示修复均未阻止 Codex Metal 提交触发 GFX timeout，下一轮应把研究重点放在 Codex/Metal 提交涉及的 GFX 环形队列、显存映射与 Apple 驱动/NootedRed 交界，必要时用受控的单应用复现收集完整 GPU 状态和任务序列；不要只重复“换 kext 后短时观察”。
3. 真实负载（WeChat、Edge、Safari、Codex、Finder 的切换、滚动、缩放、截图/显示输出）与至少 30 分钟同轮交互仍是 #41 的硬门槛；还需一次完整关机后的冷启动复测。当前无稳定候选，不能启动该阶段。
4. 图形 P0 收口前继续暂停完整应用适配/启动台整理；已保留历史证据。

## 主要来源

- [xwe86/NootedRed-dev](https://github.com/xwe86/NootedRed-dev)（commit `393de27`；CI run 44511879898）
- [ChefKissInc/NootedRed Issue #235](https://github.com/ChefKissInc/NootedRed/issues/235)
- [NootedRed-dev issue #2：运行时 GPU Reset](https://github.com/xwe86/NootedRed-dev/issues/2)
- [NootedRed-dev issue #3：surface 导致的登录黑屏](https://github.com/xwe86/NootedRed-dev/issues/3)
- 本机私有备份与诊断目录：`/Users/oreki/Backups/Oreki-Desktop/nred-dev-20261218-2126/`

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
