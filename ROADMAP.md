# Oreki-OpenCore 路线图

当前目标：将 Oreki-Desktop 的 macOS Sequoia 15.8.3 整理为稳定、可维护的日常桌面系统，并保留 Ubuntu 救援路径。VMware Fusion 等路线仅为历史/未来规划，不属于当前执行范围，除非用户重新授权。以下阶段表为计划，不代表已验收。

| 版本 | 目标 | 实机验收 |
|---|---|---|
| v0.1.0-pre.1 | 首次桌面（已发布） | J 基线，未实现 Metal |
| v0.2.0 | [内部独立引导](Reports/内部独立引导.md)（已发布，内部自动启动已实测） | 拔 Ventoy 进入 macOS、Ubuntu 文件不变；固件启动项缺少直接证据 |
| v0.3.0 | [Vega 7 Metal](Reports/Vega7-K.md)（已发布，硬件加速通过，稳定性未通过） | 内盘自动进入 K，逐像素回读、系统合成和窗口缩放通过 |
| v0.4.0-pre.1 | [L 版启动恢复](Reports/启动恢复-L.md) | 新 BIOS 实机手选启动通过，图形稳定性待验收 |
| v0.4.0 | P0 图形稳定性优先，随后 ACPI、PCIe、启动 | 六应用混合负载无花屏、VS Code 实际开发流畅；随后设备枚举、RTX 隔离、分段启动耗时 |
| v0.5.0 | 网络与无线 | RTL8125 双向吞吐、协商速率及丢包；AX200 Wi-Fi 连接重连；蓝牙音箱 |
| v0.6.0 | 外设与存储 | USB 映射、APFS、NTFS 安全读写、可选板载音频 |
| v0.7.0 | 电源与稳定性 | NVRAM、关机、重启、睡眠唤醒、独立验证自动息屏后 DP 恢复（#36）及异常恢复 |
| v0.8.0 | 日常开发与 VMware Fusion | GNU、Apple SDK、SSH、真实开发、跨平台快捷键与 VNC 输入、锁屏解锁画面同步、AMD 硬件虚拟化与 Fusion 实机验证 |
| v0.9.0 | 发布候选 | Windows/Linux 虚拟机长期负载与真实开发、回归、救援回滚、可复现构建及脱敏文档 |
| v1.0.0 | 稳定版 | 核心功能及 VMware Fusion 双来宾稳定运行实测通过，明确剩余限制；Apple 生态及其他可选功能不作硬门禁 |

## 阶段验收细则

网络慢可立即无重启诊断，影响 SSH 或主线时优先修复。以实际枚举为准，iperf3 与可用局域网对端建立基线，区分局域网、互联网、代理与图形卡顿，不以理论 2.5Gbps 为强制门槛。研究可信 RTL8125、AX200 驱动，原生 Wi-Fi 优先，itlwm + HeliPort 兜底。更换驱动前确保救援及本地恢复路径，不切断唯一 SSH 通道。未验证功能不得标为通过。

GNU 工具链可提前后台安装：可信国内镜像优先（CERNET、中科大、清华按覆盖选择），Intel Bottle 优先，独立进程可临时 unset proxy，官方源兜底；保留下载校验、Apple 原生工具链和系统代理，不覆盖系统工具。

SMBIOS 外接显示器专项：用户希望改为 Mac mini，优先研究 Macmini8,1（2018，Sequoia），但它原生为 Intel UHD 630，不能假定 NootedRed 兼容或能解决 #36。依据 M 实测，以 N 或下一未使用字母候选隔离实验，保留 BIOS、AMD 补丁、NootedRed、L 内存映射修复及 M 自动启动策略；核对上游当前版本支持、AGDP/AGPM、SecureBootModel、USB 映射及设备身份一致性，私有保存身份字段，不公开序列号、不擅自登录或变更 Apple 账户。验证 DP 外接显示器识别、分辨率、刷新率、热插拔、关屏恢复、Metal、WindowServer、五应用至少30分钟及 GPU 日志；#36 正式通过前仍禁用自动息屏（受控测试除外）。若不兼容，回滚本轮备份，研究 MacPro7,1 作为无内置屏幕备选，不强行采用 Macmini8,1。仅实测通过后改变正式 SMBIOS；保持 Sequoia，不升级 Tahoe。

2026-12-16 用户明确终极目标：以 macOS Sequoia 为稳定宿主，通过 VMware Fusion 运行 Windows 11 x64 和 Ubuntu 24.04 LTS x64，形成多平台开发工作站，保留实体 Ubuntu 救援。当前 P0 图形稳定性优先，不打断现有实验。v0.8.0 研究 Ryzen 5 5600G 的 SVM/AMD-V、macOS 虚拟化接口及 Fusion 实际兼容性，依据可信上游资料和实机证据选择方案，不假定 AMD 硬件虚拟化可用。v0.9.0 验证两种来宾系统安装、启动、重启、挂起恢复、网络、磁盘、共享文件及真实开发构建；在宿主内存预算内验证长时间负载与可行的并行运行，记录宿主及来宾日志、性能和稳定性。v1.0.0 必须通过 Fusion 硬件虚拟化及两种来宾稳定运行验收；软件模拟、仅安装成功或其他虚拟机软件不能替代。若架构限制导致无法实现，记录证据并由用户决定后续路线，不擅自降低目标或更改 BIOS、购买硬件。

### 图形与日用回归

v0.4.0：同一候选、同次启动，微信、QQ、Edge、Safari、Codex、Finder 实际交互至少30分钟，含截图、实屏及 GPU 日志；任何花屏、挂起、重置、Watchdog、Panic 或异常重启判失败。VS Code 使用真实项目比较正常、禁用扩展、临时禁用 GPU，正式验收恢复硬件加速。Minecraft Java 可选，不替代 Metal。#36 独立验证自动息屏及键鼠唤醒后实屏恢复，修复前禁用自动息屏（受控测试除外）。

v0.8.0：远程桌面必须通过锁屏、解锁、重连、持续画面刷新、键鼠及常用快捷键实测；保留 SSH 救援。Apple ID 登录兼容性为可选功能，按 AGENTS 安全边界处理。

## 当前阶段与历史

依据用户最新全局授权及 account-governance v1.6.0（PR #2），本项目永久停用 Kody，直至用户明确重新授权。取消所有阶段的 Kody 审查及专属合并门禁，不触发、等待、重跑或以其他付费审查替代。保留三平台 CI、必要安全检查、真实实机验收及其他分支保护。核对并仅移除 Kody 专属 Required Checks 和自动化；历史记录保留。夜间研究范围与停止条件见任务书。

夜间无人值守为执行模式，不改变阶段目标、优先级及验收门禁；当前专项禁止整机重启，人工验收缺口不得记为通过。

当前执行范围以[任务书](任务书.md)为准；长期规则见 [AGENTS](AGENTS.md)。已发布及实验记录见 [首次桌面](Reports/首次桌面.md)、[内部引导](Reports/内部独立引导.md)、[Vega7-K](Reports/Vega7-K.md)、[启动恢复-L](Reports/启动恢复-L.md)、[自动启动-M](Reports/自动启动-M.md)、[Macmini-N](Reports/Macmini-N.md)、[P0-41](Reports/P0-41.md)。

整理前完整记录见 [V5.46 历史快照](https://github.com/OrekiDawson/Oreki-OpenCore/tree/f1f469a9c399730734a8c3c301dae20fb2731124)，实机证据见 Reports；历史指令不再作为当前授权。

夜间执行范围以当前黑苹果稳定化任务书为准：围绕异常重启、图形显示、睡眠唤醒、网络无线、外设、中文输入及双设备持续在线保障开展资料研究、上游源码分析、只读诊断、可逆修复和验收准备。不得自动转入软件项目开发、双机研发体系或 VMware Fusion 工作站建设；不得把路线图未来阶段自动视为当前授权。需要密码、物理操作、整机重启、EFI/BIOS/SMBIOS 高风险变更或账号操作时记录阻塞并等待授权。


## 当前执行范围修正：黑苹果日常稳定化

用户最新明确：当前不开展软件项目开发、不建设双机研发体系，也不以 VMware Fusion 开发工作站为当前目标。当前执行范围仅为 Oreki-Desktop 黑苹果的日常使用稳定化，包括异常重启溯源、图形显示、睡眠唤醒、网络无线、外设、输入法和系统维护。路线图中的开发、Fusion 等目标保留为历史/未来规划，不自动进入当前执行范围，须由用户重新授权。

## P0：Oreki-Laptop 与 Oreki-Desktop 持续在线保障

Oreki-Laptop（Ubuntu 26.04）与 Oreki-Desktop（macOS/OpenCore）在用户授权的持续任务期间尽可能保持开机、联网、SSH 可访问和后台任务连续运行。Ubuntu 分别检查 systemd-logind、合盖策略、systemd sleep、NetworkManager、SSH/DSH；macOS 分别检查 pmset、caffeinate、合盖睡眠、ACPI LID、OpenCore、SSH/网络。屏幕关闭、无人操作和合盖必须分开验收。caffeinate 不保证阻止合盖睡眠。持续在线不得牺牲散热、温控、风扇、电池和硬件保护；不满足安全条件时保持开盖或允许安全睡眠。断连恢复后先查询任务状态，避免重复执行。两台设备分别记录测试证据，不得互相推定通过。

## 2026-12-19 当前状态与下一轮计划

### 12-18 早期盘点与已做修改（后续见本页接续顺序）

- Oreki-Laptop 的 01:39:42 `systemd-logind` 日志确认接电合盖触发 `Suspending...`，15:18:31 开盖恢复；DSH 进程未退出但任务未持续运行。该证据将“合盖休眠”与“进程存活/端口监听”区分开。
- 已写入并重载 `/etc/systemd/logind.conf.d/90-oreki-continuous-online.conf`：接电源忽略合盖，电池保持 suspend，docked 忽略；日志确认 `Config file reloaded.`。实际物理接电合盖复测尚未完成，不标记通过。备份与恢复脚本：`/home/oreki/dsh-backups/oreki-laptop-lid-ac-fix-20261218-152932`。
- Oreki-Desktop：OpenCore 1.0.8 DEBUG、SMBIOS Macmini8,1、boot-args `-v keepsyms=1 debug=0x100 -NRedDPDelay`、12 个 kext、3 个 ACPI 已只读核对；EFI 备份与 115 个文件内容比对通过。当前启动未重启，但 2026-12-16 18:42 显示管道超时、WindowServer 看门狗和 GUI 注销使 #41 继续未通过；#36 未验证；`Sleep Count=0`。pmset 当前 `sleep=0`、`displaysleep=0`；SSH Remote Login 为 On；实际无 LID/合盖硬件。
- 已定位/未启用：Intel AX200（8086:2723）与 Intel Bluetooth HCI（8087:0029）已枚举；OpenCore Kernel.Add 中 itlwm、IntelBluetoothFirmware/IntelBTPatcher/BlueToolFixup、AppleALC 均 Enabled=false，当前无 Wi-Fi 接口、蓝牙 Off、无音频设备；启用需授权、EFI 修改与重启验证，当前未改。USB 独立键鼠仍需物理确认。Ethernet 仅 100baseTX、SMC 温度不可读、XCPM mode=0/C-state 0.00% 待解读、WowType 输入源选中/候选验收未完成。
- 新增 #41 失败证据：2026-12-18 15:37:56 当前启动内出现 GPU Reset（应用为 ChatGPT 的 Codex Aperitif，频道 19 GFX）；当前启动未整机重启不代表稳定。Kernel panic 10 个已分类（7 logd、2 WindowServer、1 watchdogd），gpuRestart 20 个，WindowServer spin 10 个、shutdownStall 9 个。
- gpuRestart 触发应用统计：Codex (Aperitif) 8、Microsoft Edge H 4、QQ Helper 2、Code Helper 1、WindowServer 1、iconservicesagent 1、字段缺失 3（共 20）。该分布用于 #41 关联分析，不能据此直接认定单因根因。
- 12-18 15:37:56 新 Reset 内核日志：channel 19 GFX event timeout、GFX channel hung、PerEngineReset（HangFlags 0x5，FullAsicReset 0），15:38:04 完成 GPU 重启；无同期 Kernel panic 或整机重启，仍判 #41 失败。IOHIDDevice 另有 Karabiner VirtualHIDKeyboard 1.8.0，独立物理键鼠 HID 仍未确认。
- 新证据：CoreGraphics 确认当前有 1 个在线主显示器，1920×1080、active=1、asleep=0；`system_profiler` 仍只列出 GPU。`powermetrics --samplers smc` 返回 `unable to get smc values`，`pmset -g therm` 无 thermal warning。
- 当前综合报告见[黑苹果稳定化验收-2026-12-18](Reports/黑苹果稳定化验收-2026-12-18.md)，持续在线专项证据见[双设备持续在线验收](Reports/双设备持续在线验收.md)。

### 下一轮计划（按优先级）

1. Oreki-Laptop 已于 15:32 完成 11 秒接电合盖短时复测且未触发 suspend；继续在散热安全且可恢复时做长时间、带负载的接电合盖、关屏、SSH（如启用）与后台任务推进实测；同时建立“进程存活、服务可达、任务实际推进”的三层检查，避免把 PID/端口当作在线。
2. 与用户明确授权后，配置 Oreki-Laptop 受信任局域网 OpenSSH（非 root、公钥认证、必要边界）；核对 DSH 是否由用户级 systemd 服务托管及会话退出/休眠恢复行为，不重复派发任务。
3. 继续完善 macOS 启动/重启/睡眠/唤醒/panic-full 时间线和 #41/#36 证据；在证据充分前不做大型 EFI 重构；Wi-Fi/蓝牙/音频驱动启用须先获得用户授权、备份 EFI 并受控重启验证；检查 USB 键鼠物理连接、Ethernet 100baseTX、CPU/GPU 温度读取（SMC 当前不可用）及 XCPM/C-state 平台预期。
4. 完成 P1 日常体验：WowType 0.7.18 已安装并通过官方校验与引擎自检；继续验证输入源选择、候选窗、快捷键和中文上屏，保留 Apple SCIM/WeType 数据，检查字体与桌面；继续微信/Edge 显示兼容性、网络性能和系统更新/备份验证。
5. 继续更新任务书、AGENTS、长期规则、ROADMAP 与报告并提交 PR；持续跟踪 PR #54 和 Ubuntu/Windows/macOS CI。GitHub 认证不可用时保留本地提交/Patch 并如实记录。

### 2026-12-19 新增进展

- Apple Account 已在 macOS 系统设置中成功登录。成功前用户移除了账户网页中的全部关联设备，并关闭 Clash、彻底移除 macOS 系统 HTTP/HTTPS/SOCKS 代理。两项操作同窗完成，根因不能单独归于其中一项；此前 12-18 的未登录报告保留为历史。
- 旧认证日志 trustedDeviceSecondaryAuth → -7027 → 约 30 秒后 -7019 继续作为历史证据；不退出账户、不重复登录、不修改设备身份或 NVRAM。后续只验证登录保持和必要服务。
- 2026-12-19 16:33/16:34 连续 WindowServer watchdog，16:35 因 no successful checkins from WindowServer 触发 kernel panic/强制重启。用户未主动重启，Codex 未执行重启/EFI 写入/NVRAM 重置，同一时间窗未见新 GPU reset；根因未定，与 Apple Account 无已证实关联，#41 仍未通过。
- 本轮主要 Harness 转为 DSH。用户可在同一 DSH 会话手动切换已配置模型并保留上下文；Agent 不自动切换模型或 Provider。KimiArena 模型配置目前只有录入界面证据，创建与连通尚待确认。
- 网络方向为 Apple 系统服务直连、DSH/开发工具独立 Provider 网络；未经用户授权不改系统代理、Clash 或 DNS。

### GPT × DSH 轻量适配与独立插件交付（2026-12-19）

适配成果以独立 DSH 插件交付，建议仓库 `OrekiDawson/dsh-gpt-compat`；黑苹果仓库只保留研究和验收报告。插件保持薄适配，复用 DSH 原生 Agent Loop、Provider、工具、MCP、Skills、Session、审批和沙箱。参考 Codex 仅限 GPT Instructions、Responses 和 Tool Calling 相关实现，不移植 Codex、不重写 Agent Loop。半天内完成最小实现与普通响应、一次工具闭环、连续两轮调用、DeepSeek 回归。真实声明 DSH API/版本兼容性，不以修改 engines 字段替代验证。新插件仓库不运行 Kody，保留必要 GitHub Actions CI。若创建仓库的工具不可用，准备初始化文件并如实报告，不宣称仓库已创建。
## 任务书版本号规则

任务书独立采用 Semantic Versioning 2.0.0（MAJOR.MINOR.PATCH），与上方软件/EFI 发布路线图版本完全分离。MAJOR 表示不兼容的目标或核心规则变更，MINOR 表示兼容地增加阶段目标或验收范围，PATCH 表示澄清、纠错、证据及状态更新。当前任务书基线为 5.55.0，接续 5.54.10。完成度只由 Reports 中的实际验收证据说明。


### 历史 GPT × DSH 专项：普通运行命令 Tool（2026-12-19）

历史故障为 GPT 无法使用普通运行命令 Tool；Laptop 已有真实调用验证，不推定 Desktop Web 通过。再次触发时才定位工具调用链，并针对该场景确认普通工具闭环；PTY 不替代普通 Tool。


### 历史 GPT × DSH 专项：交互表达（2026-12-19）

用户反馈 GPT 在 DSH 中不太爱说话，缺少自然交互与必要过程反馈。独立检查系统/开发者指令、GPT 专用提示、上下文裁剪、工具循环中的 assistant 可见消息、流式输出/最终消息合并及输出参数映射。目标是复杂任务适度说明理解和关键进展、工具调用前后有必要衔接、完成时总结结论与证据；简单问题仍简洁，不强制冗长、不刷屏。用简单问答、复杂任务接收、连续工具调用、完成总结验收，并确保 DeepSeek 无回归。优先在独立插件中最小修复，不以泛化长 Prompt 掩盖根因。


## 2026-12-19 状态更新

- Apple Account 已成功登录；关联设备清理与关闭 Clash/移除系统代理为组合操作，根因未单独归因。
- Oreki-Desktop 已部署 DSH Web 0.3.0-rc.4，报告监听 127.0.0.1:3080；dsh-gpt-compat 0.1.0 / 0ee7db6 已加载，离线契约测试 4/4。真实 Web 模型验收及 Laptop→Desktop 全量模型配置一致性仍待证据确认。
- DSH 本机认证/401 曾构成阻塞；改为 loopback 监听不自动等于认证已修复，需以当前浏览器实测为准。
- 用户决定自行观察 GPT 日常使用；发现实际异常再专项修复。不进行主动全量兼容性扫描。DSH/GPT 适配仅作运行保障，不改变 Oreki-OpenCore 唯一核心目标：黑苹果稳定化。
- P0 #41（Vega 7/NootedRed、WindowServer watchdog/GPU Reset）仍未通过；AX200 Wi-Fi、蓝牙实际连接与板载音频仍未通过完整验收。DSH 部署不改变这些硬件问题状态。

### 5.54.8 接续顺序

1. **P0 图形与连续性**：16:32:42 computeUQ3 超时及两轮 WindowServer 图形等待链已确认，见[实机证据](Reports/GPU重置与WindowServer等待链-2026-12-19.md)。分开查首次触发与重置后的显示恢复；保留 0.8.10 基线，不复跑失败候选。SSH 已用旧入口信任记录验证，#36 和后台连续性仍独立验收。
2. **P1 外设和日用**：维持 Ethernet，排除已失败的 itlwm 与 AirportItlwm 组合；蓝牙从实际设备连接继续，不重做已通过的控制器观察；DP 音频与板载模拟分开，WowType 从实际选中和候选上屏继续。应用与 GPT 只处理真实使用中出现的问题。
3. **P2 记录和检查**：按[接续取证报告](Reports/图形与外设稳定化接续-2026-12-19.md)归档证据，维护[任务书](任务书.md)、[AGENTS](AGENTS.md)与[长期规则](设备长期维护规则.md)；CI 或短时观察不替代实机稳定性。


## 2026-12-19：GPU 故障主动复现

用户授权在 Oreki-Desktop 上主动开展受控 GPU/WindowServer 复现；Oreki-Laptop 近期作为主力机，不施加测试负载。以 16:33–16:35 watchdog 强制重启及 21:15 GFX 17/显示管道超时为线索，DSH 自主选择低风险、可中止的图形/GPU 负载；出现花屏、卡顿、GPU Reset、WindowServer 无响应或温控异常立即停止。[首轮计算负载](Reports/Vega7受控Metal计算首轮-2026-12-19.md) 未复现，下一对照覆盖窗口合成和呈现。P0 #41 仍未通过；复现不包括 EFI/Kext/固件身份修改或整机重启。


## 新增日常兼容性研究：HEVC / AV1 与键盘指示灯（2026-12-19）

- HEVC（H.265）和 AV1：分别核验播放、硬件/软件解码路径；编码能力单独确认，不预设 Vega 7 支持特定硬件编解码。记录样本参数、媒体框架/播放器、CPU/GPU 负载、丢帧及稳定性。播放成功不等于硬件加速通过。
- 键盘状态指示灯：识别实际键盘型号和连接方式，核验其具备的 Caps Lock/Num Lock/Scroll Lock 指示及背光功能，比较按键/HID/macOS 状态与实体灯光是否同步。无此硬件能力时标记不适用。
- 两项均由 DSH 自主安排低风险实测，异常即停止并归档；不为测试修改 EFI/Kext/驱动。未取得实测证据不得标记完成。
- [首轮实机检查](Reports/HEVC-AV1与键盘灯首轮-2026-12-19.md)区分会话尝试、实际处理与实体观察；硬/软编码、解码及 1080p/4K 继续分开记证据。


## 2026-12-19 夜间优先级收敛：花屏问题

用户明确要求今晚主要研究 Oreki-Desktop 黑苹果花屏，其他兼容性问题当前影响较小。当前 P0 #41 为唯一首要研究方向：观察真实触发条件，区分应用绘制、GPU 渲染/合成、Metal、显示管道、WindowServer、GPU Reset、NootedRed/Vega 7 与 TigerVNC 捕获异常；关联既有 watchdog、computeUQ3、Radeon Reset 和 GFX 17 证据。优先真实日常交互及低风险短时实验，记录同次启动日志、实屏与 VNC 差异；离屏 Metal 和窗口合成未复现不代表实屏通过。异常即停止并保全证据，不关闭保护、不超频、不改电压。复现授权不包含 EFI/Kext/固件身份修改或整机重启。

HEVC/AV1 与键盘指示灯保留为次要项目，不取消，但暂不分散今晚的图形研究资源。用户手动切换 Bilibili 到 HEVC 只构成网页播放场景观察，尚非硬解证据。

DSH 时间线状态需证据驱动：任务要求未实际完成不得标完成；等待、暂缓或可继续推进不等于阻塞；阻塞须有明确不可绕过的外部依赖及解除条件。不得为百分比美化修改状态。


## DSH GPT 时间线适配（2026-12-19）

dsh-gpt-compat 已采用 DSH 原生 System Prompt Section 动态注入：`inject = ['systemPrompt']`，按精确 Provider/model ID 选择性返回指令，默认关闭并排除 DeepSeek。当前 timeline_read 指令仅覆盖单一查询模式与省略无关选择器，仍属初步适配。下一步以 DSH 0.3.0-rc.4 实际 schema 和返回结构为依据，补充查询模式、互斥参数、状态/事件语义及工具能力边界。提示词负责模型行为指导，不得代替 schema/Host/后端修复，也不得虚构时间线写入能力。保持插件独立、轻量、可启停、可回滚，不修改 DSH 核心。
