# Oreki-OpenCore

本仓库存放 Oreki-Desktop 的 OpenCore 配置、构建和验收记录。目标是 Ryzen 5 5600G、iMacPro1,1 和 macOS Sequoia 15。设备标识及 Apple 安装介质不进入 Git。

在 Windows 中从仓库根目录准备并核验两套 EFI：

    python Build/prepare-inputs.py rebuild-inputs
    python Build/build-efi.py rebuild-inputs
    python Build/build-efi.py rebuild-inputs --release
    python Build/check-efi.py

首次安装使用 DEBUG。CI 在独立 Windows runner 上验证固定依赖并生成独立测试身份。CI 与 Kody 的结果不能代替物理机验收。完整 EFI 和原始 ACPI 表由私有云备份恢复；测试 EFI 不包含本机身份。

操作步骤和回退方法见 [安装手册](安装手册.md)、[Ventoy 方案](Ventoy/Ventoy-OpenCore-方案.md) 和 [长期维护规则](长期维护规则.md)。
