# M 版内盘自动启动

目标为在当前 BIOS 下无按键进入 macOS，并保留同一菜单中的 Ubuntu。使用 Build/生成图形引导.py 的 --macos-m 参数提供已核验的本机 ROM。以 [L 版](启动恢复-L.md)为基线，保留五秒倒计时、Ubuntu 名称和 shim 路径、12 段 MMIO 白名单及图形配置，只去掉 OpenCore 私有易失的 OCBt0090 和 OCBtNext。不改固件 BootOrder、BootNext、共享卷标或 GRUB。

L 日志先处理一次性 Ubuntu，再从 Boot0080 注册 MacintoshHD。13:23 的 K 日志在没有该一次性选择时先从 Boot0080 注册 MacintoshHD。按 [OpenCore 1.0.8 选择逻辑](https://github.com/acidanthera/OpenCorePkg/blob/1.0.8/Library/OcBootManagementLib/BootEntryManagement.c#L356)，首个符合条件的注册项成为默认项。菜单排序和 DEF 字段都不足以单独证明自动选择。实际结果须核对新日志、倒计时、无按键情况与当前系统。

部署只更新内盘 EFI/OC/config.plist。先核对本轮盘外完整镜像并在副本演练，写后比对整个分区、GPT、清单和配置。保留已验证的 Ubuntu 独立入口。失败后停止重试，从 Ubuntu 或其他可用救援入口取证，核对当轮备份和现状，在目标确认后仅恢复 L 配置并回读。禁止直接覆盖共享分区。自动返回 SSH 救援的能力未验证时，按任务书安排现场协助。

计划重启前保存原会话、Goal、累计计时和实验现场。重启后核对实际 EFI、SSH、网络、代理、自动登录、原会话恢复与模型门禁。启动验收与 [#41](P0-41.md) 五应用至少 30 分钟稳定性验收分开记录。构建提交、实盘摘要与重启结果待实测。
