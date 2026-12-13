# Ventoy + OpenCore 多重启动 U 盘

按 2026-12-13 核对的 Ventoy 1.1.19 稳定版准备。Ventoy 由用户手动安装。方案只用官方 F6 扩展菜单，沿用现成的 Oreki-Desktop EFI 和 Apple 恢复镜像。Windows、Linux 等 ISO 继续走 Ventoy 主页。

## GPT 布局

| 分区 | 用途 | 建议文件系统与大小 |
|---|---|---|
| GPT 1 | Ventoy ISO 数据，以及 ventoy/ventoy_grub.cfg | 本机既有 NTFS，保留余量给多系统 ISO |
| GPT 2 | Ventoy 自己的 VTOYEFI | Ventoy 创建的 32 MiB，保留原样 |
| GPT 3 | OpenCore DEBUG、在线恢复镜像 | FAT32，卷标 OREKIOC，建议 4 GiB |
| GPT 4，可选 | 同盘制作 Apple 离线介质的独立空间 | 从右侧未分配区保留 32 GiB；只有在确认 Apple 工具的目标是这一独立卷后才制作 |

只做在线恢复时，Ventoy 安装窗口选 Option → Partition Style → GPT，再在 Option → Partition Configuration 预留磁盘尾部 **4096 MiB**。如果另计划同盘容纳离线介质，建议 128 GB 或更大 U 盘，尾部至少预留 **36864 MiB**。第 3 分区只使用其中 4096 MiB，其余保留给第 4 分区。不要改变 Ventoy 建好的第 1、2 分区的顺序、大小或位置。对已有 Ventoy 盘，先核对 GPT 和尾部空闲区，不能用 Update 来改变预留大小。

## 安装后的文件放置

1. 用磁盘管理确认你手动安装 Ventoy 的 USB 盘型号、容量和磁盘编号。确认后才在这个盘的尾部未分配区创建第 3 个 FAT32 分区。配置文件假定它是 GPT 第 3 分区；核对后再复制文件。
2. 把本目录 Part1 下的 ventoy/ventoy_grub.cfg 放到 Ventoy 数据分区根目录下的 ventoy 文件夹。已有同名菜单时先备份并手动合并 OpenCore 项，保留原有菜单。
3. 把交付目录 USB-Root 下的 EFI 和 com.apple.recovery.boot 复制到 OREKIOC 根目录。检查 EFI/BOOT/BOOTx64.efi、EFI/OC/OpenCore.efi、EFI/OC/config.plist、com.apple.recovery.boot/BaseSystem.dmg 和同名 chunklist。文件名使用标准布局。
4. 主板 F8 选择 UEFI Ventoy，先确认原有 ISO 列表，再按 F6 选择 OpenCore DEBUG。菜单按 Ventoy 官方提供的 vtoydev 定位**同一块 U 盘**的 GPT 第 3 分区，再用 GRUB 的 EFI chainloader 启动 BOOTx64.efi。它不会在其他盘上搜索同名路径。进入 OpenCore 后选 Recovery。恢复环境需接网线。
5. 单独测试至少一份原来正常的 ISO，再测试 OpenCore 和 Recovery。完成后用 F8 直接选 Windows Boot Manager，确认 Windows 独立启动。

## 在线与离线分开

- 在线恢复：同盘第 3 分区的 BaseSystem 已通过 Apple 签名 chunklist。镜像内部是 15.6.1 恢复环境，最终安装版本由 Apple 服务返回。要保证 15.8.3（24H241），使用完整离线路线。
- 完整离线：Apple-Installer 的 15.67 GB InstallAssistant.pkg 只是 Apple 的安装包，可运送于 exFAT，不能由 Ventoy 或 OpenCore 直接启动。要生成可启动安装器，在兼容 Mac 上验证签名、安装 pkg，再用 Apple createinstallmedia。优先用单独一支已确认的 U 盘，完成后把 OpenCore EFI 放入这一支盘的 EFI 分区。
- 同盘离线是待实测的选项。GPT 第 4 分区的预留空间可作目标，但前提是有 Mac 能明确选择这个独立卷，操作能限定在该卷，并且有 Ventoy 盘完整备份。任何界面若显示要抹掉整块盘或重建 GPT，应停止并改用单独的 U 盘。制作完成后由 OpenCore 识别苹果安装卷。保留离线介质和在线恢复的独立回退路径。

## 直接 UEFI 回退

另备一支已确认的 FAT32 U 盘，单独复制 USB-Root 的 EFI 与 com.apple.recovery.boot 到根目录，从 F8 直接选这支盘。它不依赖 Ventoy、GRUB 或固件能否列出同一块盘的第 3 分区。若 Ventoy 链式启动黑屏，先与直接启动对照。可尝试 Ventoy 的 F5 分辨率设置，或保存日志后单独调整 OpenCore 输出设置，不编辑 VTOYEFI 自带 grub.cfg。两条路径都失败时按安装手册的阶段检查。保存 U 盘根目录的 opencore-*.txt 与最后可见画面。

未写入物理磁盘。Ventoy 菜单已依据 1.1.19 对照官方接口，实际 F6 链式启动、ISO 回归与离线第 4 分区待物理 U 盘测试。

参考 [原始设计](https://nyac.at/posts/ventoy-opencore-multiboot)、[Ventoy 1.1.19](https://github.com/ventoy/Ventoy/releases/tag/v1.1.19)、[Ventoy GPT 布局](https://www.ventoy.net/en/doc_disk_layout_gpt.html)、[F6 扩展菜单](https://www.ventoy.net/en/plugin_grubmenu.html)、[Apple createinstallmedia](https://support.apple.com/101578)。

## 本支 SanDisk 的实际方案

磁盘 1 为 61,530,439,680 字节的 SanDisk 3.2 Gen 1。GPT 只有第 1 分区 E:（NTFS）和第 2 分区（32 MiB VTOYEFI），盘尾无可用空间。按前面的 GPT 分区 3 方案，需要移动 Ventoy 自己的分区。本盘保留原分区，使用 Ventoy 1.1.19 的通用 IMG 启动入口。把同目录 Oreki-OpenCore-Recovery.img 作为普通文件放入 Ventoy 数据分区的 Oreki-OpenCore 文件夹，Ventoy 主页可选中此 IMG。该 IMG 内有自己的 GPT 和 FAT32 ESP，存放 OpenCore DEBUG 与 Apple 在线恢复。F6 菜单模板只适用于将来确实存在 GPT 第 3 分区的盘，本盘无需复制它。

这是镜像里的独立分区。若必须要实体 GPT 第 3 分区，需用安装 Ventoy 时已预留尾部空间的盘。独立 FAT32 直引路径仍保留。64 GB 本盘的 NTFS 可以携带完整 pkg 或其分卷，但仍需 Mac 制作实际离线介质。选择 IMG、OpenCore Picker、Recovery 启动及 ISO 回归分别记录。
