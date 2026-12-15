# O 版 Macmini8,1 DP 接收端延时实验

用途是验证 NootedRed 0.8.10 的 `-NRedDPDelay` 能否修复 N 的物理显示未枚举问题。N 使用 Macmini8,1 后，19:50 的启动快照已经同时出现两个 AMD 帧缓冲 `display-type=NONE`、`IOFB0Hz=Yes` 和空 `IODisplayConnect`；恢复 M 后实体 1920×1080 显示立即重新出现。O 因此只评估这一项启动参数，不把显示器无信号归因于空闲息屏或 GPU 重置。

## 单一变量

固定版 NootedRed 的[延时处理](https://github.com/ChefKissInc/NootedRed/blob/63553f69307dc8abff1d5d64b1917a50332a2108/NootedRed/Hotfixes/X6000FB.cpp#L51)由 `-NRedDPDelay` 启用：调用原 `dp_receiver_power_ctrl` 后执行 `IOSleep(250)`。O 保留 N 的 Macmini8,1、私有身份、M 的平台与引导策略、BIOS 2803、AMD 补丁、NootedRed 0.8.10、L 的内存映射、五秒菜单、Ubuntu 入口和 CoreMedia 偏好，只在图形版 `boot-args` 末尾增加 `-NRedDPDelay`。

O 原样复制私有 N 的完整双版本候选树，复用其中一致的 `SystemProductName`、`SystemSerialNumber`、`MLB`、`SystemUUID` 和 `ROM`。生成器拒绝重新生成身份、错误机型、损坏字段、与核验 ROM 不同的固件字节，以及 GoldenGate 配置和启动参数之外的任何文件差异。构建命令见[构建与校验](../Build/构建与校验.md)。

## 构建与验收

1. 先通过 PR、三平台 CI、Kody 和合并核验，再从 main 合并 SHA 的干净检出使用固定依赖构建 DEBUG 与 RELEASE。核对两个版本均只相对 N 增加 `-NRedDPDelay`，并使用对应 OpenCore `ocvalidate`。
2. 默认路径和回滚材料保持 M。写盘前单独记录源磁盘的 `GPT`、逻辑扇区大小、逻辑扇区总数以及共享 ESP 的起始 LBA 和扇区数；将完整 ESP 备份到目标盘外并回读逐文件 SHA-256。随后把该盘外 ESP 备份恢复到独立的临时分区镜像或隔离卷，核对恢复后的文件系统布局、完整文件清单与逐文件摘要和源 ESP 一致，以证明盘中数据可恢复。若还要演练恢复 `GPT`，须另行备份 `LBA 0` 的保护性 MBR、主、备 GPT 表头与分区项数组，并在逻辑扇区大小和总数均与源盘一致的隔离整盘镜像中恢复，回读确认 `LBA 0` 与源盘逐字节一致且包含有效的保护性 MBR，同时核对主、备表头位置、分区项及各自校验和；ESP 分区镜像不能用于验证其所在磁盘的 GPT。只有相应恢复演练全部通过后才允许写盘。只写 macOS 侧图形候选的受控文件，保留 EFI/BOOT、Ubuntu、其他引导、固件启动项和顺序。写后只读回读整个分区与清单，不得整盘覆盖。
3. 正常启动后核对菜单五秒倒计时、实际 Macmini8,1、NootedRed 加载和启动日志。首先确认 CoreGraphics 是否出现非内建的实体显示，并记录 framebuffer、连接器、当前像素时钟和显示器识别。VNC 可用不能代替物理显示恢复。
4. 物理输出恢复后，分别检查分辨率、刷新率、DP 热插拔、显示器电源关闭再开和 Metal 回读；再验证微信、Edge、Safari、Codex、Finder 的同轮实际交互及至少 30 分钟 GPU 日志。任何新的花屏、GPU 挂起、重置、卡死、Panic 或异常重启都判失败。
5. 未枚举物理输出、进入图形故障或无法可靠恢复时停止升载，不复用一种已经阻塞内核的 `IOServiceRequestProbe`。保留日志，经过当前救援和回滚边界恢复 M，再从实盘回读核对完整配置。

O 只判断 DP 接收端上电延时是否能改善启动时的物理输出枚举，不替代 #36 的空闲息屏后键鼠唤醒验收，也不改变 #41 的五应用稳定性标准。正式构建提交、产物摘要、部署路径、实验结论和回滚结果在实机执行后补录。
