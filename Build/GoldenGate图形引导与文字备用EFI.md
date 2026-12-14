# 生成 GoldenGate 图形引导与文字备用 EFI

在本机私有目录构建，Windows 使用支持私有目录权限的 Python 3.12.4 或更高版本和 NTFS。按[构建与校验](构建与校验.md)准备图形版时，在准备依赖命令末尾加 --canopy，随后构建 DEBUG 和 RELEASE，运行 check-efi.py。只生成文字救援时无需该参数和图形资源。使用同一份 OREKI_REPORT_DIR 和独立的新输出目录。

仅生成安装用文字救援 EFI 时，按[构建与校验](构建与校验.md)准备普通依赖并完成双构建与检查，跳过图形引导命令。以下示例生成 DEBUG，发布版将 DEBUG 改为 RELEASE 并选择另一个新目录。

    python Build/生成NRed单变量测试EFI.py DEBUG Picker-EFI/RescueDebug --off

同时生成图形与文字版本时，按上文带 --canopy 的方式准备依赖，完成双构建与检查后运行以下命令。

    python Build/生成图形引导.py Picker-EFI/Install

每个版本在 GoldenGate/EFI 和 Text/EFI 中分别输出图形、文字选择器。安装模式沿用可进入 Recovery 的 -NRedOff，保留所有硬件配置。用相同版本的 ocvalidate 校验各副本。CI 使用独立身份，不写盘。禁止把含真实机器身份的 EFI 提交到仓库。

- 从固定版 OpenCore 的相应 X64 归档读取 OpenCanopy 和 ResetNvramEntry，并比较实际 OpenCore.efi。维护入口使用 --preserve-boot 仅保留固件启动项，仍会清除其他安装状态。续装时选择 macOS Installer，切勿选择 Reset NVRAM。
- 根据 [1.0.8 配置说明](https://github.com/acidanthera/OpenCorePkg/blob/1.0.8/Docs/Configuration.tex)，0x91 启用卷图标、指针和按类型选图标。保留 KeySupport、内置 AppleEvent 及现有 GOP 设置。B550 不启用面向旧 ASUS 主板的 PointerSupport。指针能力需实机确认。图形菜单可用方向键和回车操作。
- 从固定的 [OcBinaryData](https://github.com/acidanthera/OcBinaryData/tree/c97da35bc2e0f3905c70a99c9e0ff22435cbf0a7) 归档提取 GoldenGate 图标、字体与标签。语音辅助关闭，省略音频文件。缺少专用图标的项目可能使用官方通用磁盘图标，以项目名称辨认。
- 使用 BlessOverride 扫描已存在的 Ubuntu shimx64.efi。F8 的 Ubuntu 入口仍可直接启动。图形选择器异常时，重启并选已验证的 A 版。

日常版只在已验证本机 VBIOS 注入和 Metal 后用下列命令生成。安装期间不要部署该版。

    python Build/生成图形引导.py Picker-EFI/Daily --daily-vbios 本机固件路径

日常图形菜单倒计时 5 秒，空格显示隐藏的辅助项。在系统安装完成且已验证 NVRAM 持久化后，用 Ctrl+Enter 选择 macOS 为默认项，重启验证。如采用其他已验证的核显方案，应先更新当前硬件基线。
