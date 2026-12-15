# M 版内盘自动启动

目标为在当前 BIOS 下无按键进入 macOS，并保留同一菜单中的 Ubuntu。使用 Build/生成图形引导.py 的 --macos-m 参数提供已核验的本机 ROM。以 [L 版](启动恢复-L.md)为基线，保留五秒倒计时、Ubuntu 名称和 shim 路径、12 段 MMIO 白名单及图形配置，只去掉 OpenCore 私有易失的 OCBt0090 和 OCBtNext。不改固件 BootOrder、BootNext、共享卷标或 GRUB。

L 日志先处理一次性 Ubuntu，再从 Boot0080 注册 MacintoshHD。13:23 的 K 日志在没有该一次性选择时先从 Boot0080 注册 MacintoshHD。按 [OpenCore 1.0.8 选择逻辑](https://github.com/acidanthera/OpenCorePkg/blob/1.0.8/Library/OcBootManagementLib/BootEntryManagement.c#L356)，首个符合条件的注册项成为默认项。菜单排序和 DEF 字段都不足以单独证明自动选择。实际结果须核对新日志、倒计时、无按键情况与当前系统。

部署只更新内盘 EFI/OC/config.plist。先核对本轮盘外完整镜像并在副本演练，写后比对整个分区、GPT、清单和配置。保留已验证的 Ubuntu 独立入口。失败后停止重试，从 Ubuntu 或其他可用救援入口取证，核对当轮备份和现状，在目标确认后仅恢复 L 配置并回读。禁止直接覆盖共享分区。自动返回 SSH 救援的能力未验证时，按任务书安排现场协助。

计划重启前保存原会话、Goal、累计计时和实验现场。重启后核对实际 EFI、SSH、网络、代理、自动登录、原会话恢复与模型门禁。启动验收与 [#41](P0-41.md) 五应用至少 30 分钟稳定性验收分开记录。

## 2026-12-15 写盘与回读

[PR #46](https://github.com/OrekiDawson/Oreki-OpenCore/pull/46) 合并提交 014bd00eba977aa5102a00f7385779c2ae258e23 通过三平台 CI。由干净提交和固定依赖重建，DEBUG 与 RELEASE 均在恢复四项私有身份后通过 ocvalidate 1.0.8。实盘沿用 DEBUG。通用构建包的回退加载器与共享 ESP 的 EFI/BOOT 不同，部署排除该目录。OC 文件及 Ubuntu 名称文件比对仅有配置变化。

| 核对对象 | SHA-256 |
| --- | --- |
| L 写前 ESP 及异机回读 | 7f612c175892bc026d0e4b6ce2b7e027ae353057b71699ba5dd0c3270efe17b3 |
| M 的 EFI/OC/config.plist | f37918168175297609919ae5d68480539de88e1a275a091d477dfe9abf8e897d |
| M 写后完整 ESP 及异机回读 | 67f3b4a9201a4885558ce635362c2742837baa6bcbc16345c7c8530828366065 |
| M 的 100 项 EFI 清单 | 42dd98520589b79e2b498886fdf0286f0b8a71a9379824b1c1e474162172f462 |

从分区根目录递归扫描，取相对路径以 EFI/ 开头的所有普通文件，包含隐藏文件和临时回滚配置。排除根目录的 8 份 OpenCore 日志与 shellx64.efi。清单按相对路径排序，每行用小写十六进制摘要、两个空格、相对路径和 LF 组成。实际分区共 109 个文件、49 个目录。写前后均以压缩包传至异机，重新下载、解压、只读挂载并核对文件。已在完整副本上演练从 L 切换到 M 再还原到 L。第一次暂存时本地回读文件归 root 所有，普通用户校验中止。核实暂存与原清单完全符合预期后以只读权限复核并继续。最终只改 EFI/OC/config.plist，GPT、Ubuntu、EFI/BOOT、原有临时文件和其余内容不变。未改固件启动项。

**M 尚待首次启动。** 写入配置时系统仍运行 L。macOS 已启用自动登录和 SSH，自动睡眠与息屏维持关闭。离线模拟覆盖网络未就绪、同次启动去重以及未确认的启动连续发生时暂停自动恢复。模拟无法验证失败后固件能否自动返回可用的 SSH 救援系统。首次验收须保证现场可救援，正常路径全程不按键，手选情况另记。

## 首次启动前的救援依据

回查同一主板 13:55 的 OpenCore 1.0.8 日志。Apple 引导器返回失败后，主板端停留在 OpenCore 的选择流程中，日志仅确认再次显示菜单。

    04:285 00:002 OCB: Should boot from 2. MacintoshHD (T:2|F:0|G:0|E:0|DEF:0)
    14:779 00:033 OCB: StartImage failed - Aborted
    18:134 00:002 OCB: Showing menu...

[选择器源代码](https://github.com/acidanthera/OpenCorePkg/blob/1.0.8/Library/OcBootManagementLib/OcBootManagementLib.c#L439)在做出选择后将倒计时清零，启动失败后可重新显示菜单。[L 的 SSH 基线](启动恢复-L.md#重启前的桌面与局域网基线)只覆盖 macOS 正常运行时的网络。没有证据表明引导失败后能自动进入 SSH 救援系统。正常验收全程不按键。若失败退回菜单，由在场人员选择 Ubuntu 进行恢复，并将人工恢复单独记录。
