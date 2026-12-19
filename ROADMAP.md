# Oreki-OpenCore 路线图

## 当前目标
Oreki-Desktop 黑苹果日常稳定化。Oreki-Laptop 为近期主力机，Desktop 为测试机。优先处理真实影响日用的故障，按证据调整研究路线。

## 当前阶段：稳定性与图形故障定位

### P0：实机花屏 / GPU / WindowServer
- 以 Vega 7、NootedRed、GPU Reset、GFX 17、computeUQ3、Radeon Reset、WindowServer watchdog 和显示管道超时为线索。
- 找到真实触发条件，区分应用绘制、GPU 合成/Metal、显示输出、WindowServer 与 TigerVNC 捕获层。
- 优先真实交互及短时可中止实验；记录同次启动日志、实屏和 VNC 差异。
- 异常立即停止并保全证据；不关闭保护、不超频、不改电压。
- 用户授权的复现不包含 EFI/Kext/固件身份修改或整机重启。
- #41 未通过；离屏探针和 VNC 正常不代表实屏验收通过。

### P0：DSH GPT 时间线适配
- 在独立插件仓库 `OrekiDawson/dsh-gpt-compat` 轻量实现。
- 利用 DSH 原生 System Prompt Section 注入指导 GPT 正确选择 timeline 查询模式、构造参数、理解返回值和任务状态。
- 先研究当前 DSH 版本真实 schema、返回结构、状态枚举、事件类型和可用写入工具；区分提示词能解决的模型行为与 Host/schema/后端缺陷。
- GPT 前缀自动匹配 PR #3 待合并；目标是所有 Provider 下模型 ID 以 `gpt-` 开头时注入，其他模型不注入。
- 状态语义：完成须有验收证据；等待/暂缓不等于阻塞；阻塞须有明确不可绕过依赖；不确定时不擅自改状态。
- 不改 DSH 核心、Agent Loop、审批、沙箱或原生 schema。

### P1：保留的兼容性任务
- HEVC/AV1：确认实际格式和硬/软解码路径，编码与解码分开，记录性能；播放成功不等于硬解通过。
- 键盘指示灯：确认键盘硬件能力，核验 HID/macOS 状态与实体灯同步；不具备则标记不适用。
- WowType、Wi-Fi、蓝牙、音频及日常应用按实际影响择机处理。

## 双设备运行保障
任务期间保持可用网络、SSH 和后台任务连续性；温控、散热和硬件保护优先。进程存活不代表任务推进。Laptop 不承担 GPU 复现负载。

## 已知状态（2026-12-19）
- #41 图形稳定性未通过。
- 12 月 19 日出现 WindowServer watchdog 后强制重启；同一时间窗口没有新 GPU Reset 证据，直接根因仍待查。
- 历史存在 GFX 17、computeUQ3 超时、Radeon Reset、显示管道超时等独立证据，须逐事件关联，不先验合并。
- 首轮 Metal 计算未复现；未证明物理显示稳定。
- Apple Account 已登录，保护当前登录状态。
- DSH GPT 适配采用插件独立交付；全 GPT 前缀自动匹配 PR #3 待合并/验收。
- HEVC/AV1 和键盘指示灯仍未完成完整验收，不抢占当前 P0。

## 工作方式
Agent 自主安排研究方向和优先级，按实际证据动态调整。报告、离线测试、真实模型任务、UI/Session 归档分别记录。不得为时间线百分比美化任务状态；不满足验收条件不得标完成，等待/暂缓不等于阻塞。
