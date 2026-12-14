# Oreki-OpenCore

本仓库存放 Oreki 的 OpenCore 配置、构建和验收记录。目标是 macOS Sequoia 15。设备标识及 Apple 安装介质不进入 Git。

在 Windows、Linux 或 macOS x86_64 中，从仓库根目录用 Python 3.11 及以上版本准备并核验两套 EFI。若系统使用 python3，请替换下面的 python。

    python Build/prepare-inputs.py rebuild-inputs
    python Build/build-efi.py rebuild-inputs
    python Build/build-efi.py rebuild-inputs --release
    python Build/check-efi.py

下载与 ZIP 解包使用 Python 标准库。构建从已固定的 OpenCore 包选择对应系统的 macserial 和 ocvalidate。从双平台 CI 通过的 main 合并提交新建干净的隔离检出，空目录构建生成的身份只供测试。实机写盘前，在最终 DEBUG 和 RELEASE 各副本的 PlatformInfo/Generic 中用已核验的私有备份逐项替换 MLB、ROM、SystemSerialNumber、SystemUUID，仅允许这四项变化。逐项回读比对原值，重新运行对应的 ocvalidate 并生成最终清单。缺少原件或核验失败时停止部署。首次安装使用 DEBUG。CI 在 Windows 和 Linux 上使用独立测试身份，复用同一套快照及双构建校验。完整 EFI 和原始 ACPI 表由私有备份恢复。

需要复核 DSL 时运行 `python Build/host_tools.py acpi`，使用 PATH 中的 ACPICA iasl 并将编译结果写入临时目录。EFI 继续使用固定 AML。

使用 `python Build/host_tools.py compare 源目录 目标目录` 做只读校验，文件差异或执行失败会返回非零状态。Linux 和 macOS 使用原生 rsync，Windows 使用 [MSYS2 官方 rsync](Build/MSYS2校验.md)，默认安装目录 C:/msys64，可用 MSYS2_ROOT 指定。

当前唯一执行依据为[任务书](任务书.md)，已使用 [J 版](Reports/首次桌面.md)进入桌面，当前优先验证内部 ESP 独立引导，随后推进 Vega 7 的 Metal 加速。参见[安装手册](安装手册.md)、[Ventoy 方案](Ventoy/Ventoy-OpenCore-方案.md)和[长期维护规则](AGENTS.md)。新实机 EFI 必须先通过 PR 门禁再部署。
