# Oreki-OpenCore

本仓库存放 Oreki-Desktop 的 OpenCore 配置、构建和验收记录。目标是 Ryzen 5 5600G、iMacPro1,1 和 macOS Sequoia 15。设备标识及 Apple 安装介质不进入 Git。

在 Windows、Linux 或 macOS x86_64 中，从仓库根目录用 Python 3.11 及以上版本准备并核验两套 EFI。若系统使用 python3，请替换下面的 python。

    python Build/prepare-inputs.py rebuild-inputs
    python Build/build-efi.py rebuild-inputs
    python Build/build-efi.py rebuild-inputs --release
    python Build/check-efi.py

下载与 ZIP 解包使用 Python 标准库。构建从已固定的 OpenCore 包选择对应系统的 macserial 和 ocvalidate。空目录首次构建会生成新身份，恢复实机时须先在独立目录还原同一份原始身份。首次安装使用 DEBUG。CI 在 Windows 和 Linux 上使用独立测试身份，复用同一套快照及双构建校验。完整 EFI 和原始 ACPI 表由私有备份恢复。

需要复核 DSL 时运行 `python Build/host_tools.py acpi`，使用 PATH 中的 ACPICA iasl 并将编译结果写入临时目录。EFI 继续使用固定 AML。

使用 `python Build/host_tools.py compare 源目录 目标目录` 做只读校验，文件差异或执行失败会返回非零状态。Linux 和 macOS 使用原生 rsync，Windows 使用 [MSYS2 官方 rsync](Build/MSYS2校验.md)，默认安装目录 C:/msys64，可用 MSYS2_ROOT 指定。

当前按[任务书 V4.3](任务书-V4.3.md)通过已生成的 macOS Installer 继续第三次安装。操作步骤和回退方法见 [安装手册](安装手册.md)、[Ventoy 方案](Ventoy/Ventoy-OpenCore-方案.md) 和 [长期维护规则](长期维护规则.md)。
