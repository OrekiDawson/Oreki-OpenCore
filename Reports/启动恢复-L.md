# L 版实验记录

L 是 BIOS 2803 启用 D.O.C.P.、DDR4-3200 与 UMA 2GB 后的首个候选。两项设置同时变化，尚无法归因。保留原设置、AMD 补丁、ACPI、NootedRed 与本机核显固件。目标是让 Apple 引导器重新获得可用的内核加载位置。

## 证据与假设

2026-12-15 北京时间，K 的两份 DEBUG 日志显示以下差异。

| 时间 | 加载位置 | 最后证据 |
| --- | --- | --- |
| 13:23 | 88 至 255 共 168 个 | 05:589 到达 EXITBS:START |
| 13:55 | 可用数为 0，只能尝试 88，最大 0x0F6B7000 字节 | 04:534 出现 EB.MM.AKMR、Err(0xE)、EB.M.BAPr2 2 2 91075 0xb100000，14:779 返回 StartImage failed - Aborted |

OpenCore 1.0.8 的 [CustomSlide.c](https://github.com/acidanthera/OpenCorePkg/blob/1.0.8/Library/OcAfterBootCompatLib/CustomSlide.c) 将运行时页计入所需空间。[ServiceOverrides.c](https://github.com/acidanthera/OpenCorePkg/blob/1.0.8/Library/OcAfterBootCompatLib/ServiceOverrides.c) 可在估算前去除未列入白名单的 MMIO 区间的运行时属性。当前 13 段运行时 MMIO 中，PCIe ECAM 从 0xF0000000 起，占 0x8000 页。L 启用 DevirtualiseMmio，保留其余 12 段，预期减少 128 MiB 的映射需求。固件可能依赖这些映射，若布局变化、日志显示额外区间被排除或运行时服务异常，应停止并回滚。不得仅凭估算宣布启动成功。

## Ubuntu 救援与回滚

14:06 的 NO NAME 实际启动了 EFI/ubuntu/shimx64.efi。原目录缺少自定义名称，L 在旁边新增 .contentDetails，内容为 Ubuntu。由共享 ESP 的 sfdisk 布局和原始 Ubuntu 变量快照交叉核对设备路径。本机原记录无附加参数。由于 [OpenCore 1.0.8](https://github.com/acidanthera/OpenCorePkg/blob/1.0.8/Library/OcBootManagementLib/BootEntryManagement.c#L1262) 会丢弃加载参数，若遇带参数的记录则拒绝构建。仅在 RequestBootVarRouting 开启、WriteFlash 关闭时向 OpenCore 私有命名空间添加易失的 OCBt0090 和 OCBtNext，显示选择器 5 秒。部署前核对分区号、起点、长度、启动路径、完整映射和私有变量空位，遇到已有一次性启动请求则停止。禁止写固件 BootOrder 或 BootNext。L 每次启动都会重新选择 Ubuntu。先验证无按键进入 Ubuntu 并恢复 SSH、网络和会话。后续测试同一份 L 时须在倒计时内手选 macOS 并记录人工参与。手选 macOS 仅用于诊断内存分配和目标卷启动，不计入无按键启动验收。若改为无人值守测试 macOS，则先按下一字母提交撤掉临时选择的配置并验证回退路径。仅在日志和系统均确认进入目标卷后计入 macOS 实测。

## 选择器演练

隔离的 QEMU/OVMF 使用共享 ESP 副本和 OpenCore 的虚拟机回退入口。没有接入主机磁盘，未发送按键。第一次 KVM 演练停在处理器识别，改用 TCG 后，00:854 注册 Ubuntu，05:977 调用 Ubuntu shim。虚拟机没有 APFS 和 Ubuntu 根卷，未验证多系统竞争、实际系统启动或本机内存映射。

## 进度

- 构建入口为 Build/生成图形引导.py 的 --rescue-l。DEBUG 和 RELEASE 本地预演通过 ocvalidate 1.0.8。DEBUG 相对实盘 OC 只改 config.plist。私有分区标识及固件仅在本机使用。
- 目标为内盘 EFI/OC/config.plist 和 EFI/ubuntu/.contentDetails。合并构建提交、实盘 SHA-256 和实机结果待填。当前未部署、无本版启动或失败记录。
- 以[清理后完整 ESP](ESP清理.md)为参照，写前再次核对最新盘外备份。失败时从独立 Ubuntu 入口恢复上轮配置，仅移除本次新增且摘要一致的名称文件，完整只读回读并核对。成功须记录实际加载的路径、MMIO 跳过列表、可用位置数量、Apple 内存分配与内核交接、系统启动及运行时服务结果。
