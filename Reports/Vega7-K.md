# K 版 Vega 7 图形初始化实验

2026 年 12 月 15 日，J 版在内盘启动，主板 DP 输出 1920 × 1080。核显位于 GP17@8,1 下的 VGA@0，设备号 1002:1638。当前帧缓冲为 IONDRVFramebuffer，显存 7 MB，Metal 枚举结果为 0。启动参数 -NRedOff 禁用了 NootedRed 的功能。见[同次启动记录](内部独立引导.md)。

[上游 0.8.10 源码](https://github.com/ChefKissInc/NootedRed/blob/63553f69307dc8abff1d5d64b1917a50332a2108/NootedRed/NRed.cpp)识别 0x1638。hwLateInit 需要取得 VBIOS，getVBIOS 优先检查 ATY,bin_image，随后才尝试 VFCT 等来源。本机旧 Recovery 曾在这一步崩溃。I 版的早期重启没有同轮调用栈，原因仍待确认。

K 沿用 J 版的 AX200 隔离、RTX 配置、USB、存储和选择器。在图形版移除 -NRedOff，并向核显提供本机校验过的 ATOMBIOS。相对 I 仅增加固件属性。相对 J 有两处变化，且安装阶段已经不同，不能单独归因。固件只在启动时传给驱动，不刷写显卡。文字救援保持 -NRedOff。

在干净合并提交按[构建指南](../Build/GoldenGate图形引导与文字备用EFI.md)准备双构建后，在私有目录运行以下命令。真实固件与身份禁止进入仓库和公开报告。

    python Build/生成图形引导.py 私有输出目录 --metal-vbios 本机固件路径

只在核对挂载目标、原有文件、整分区备份和盘外回读后，新增 EFI/OCK，放入 DEBUG 图形版 OC 目录的内容。先在副本演练，部署后回读整分区并核对全部既有文件、候选清单和 GPT。按 [OpenCore 1.0.8 文档](https://github.com/acidanthera/OpenCorePkg/blob/1.0.8/Docs/Configuration.tex)直接加载对应目录中的 OpenCore.efi。单次从固件菜单进入已有 GRUB 命令行，手动选择 K，保留默认 J 和 Ventoy 救援。若 K 无法开机，重启选原有 J；如需救援，选择已核验的 Ventoy J。勿重置 NVRAM。

验收时先核对新日志中的 EFI/OCK 路径及内核参数，再检查核显驱动、显存、Metal 渲染回读、WindowServer 合成方式和交互。观察壁纸、文字和窗口重绘，记录 Panic 或看门狗超时。遇到故障保留日志并回到 J，避免盲目重复。当前仅为实验方案，实机结果待采集。

在桌面执行下列命令，核实默认设备名称。探针先核实默认设备对应的 PCI 节点为 1002:1638，只在 GPU 完成绘制、缓冲区回读及 65,536 个像素全部匹配时报告成功。J 实测输出为 0 个设备，无默认 Metal 设备。还须核实渲染设备为本机 Vega 7，并检查真实桌面交互。

    xcrun swift Build/metal-probe.swift
