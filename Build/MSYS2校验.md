# 项目校验工具

使用现有 C:/msys64 的 MSYS 环境。通过 C:/msys64/usr/bin/bash.exe -lc 显式调用 /usr/bin/rsync。已完成 pacman -Syu 安全更新，rsync 来自 MSYS 仓库的预编译包。两个 mirrorlist 首选实测可用的 CERNET，再到 USTC、TUNA、NJU，保留官方备用。保留原有包签名策略。

Windows 下调用前可设置 MSYSTEM=MSYS、CHERE_INVOKING=1，仅作用于子进程。先用 cygpath -u 解释 Windows 路径。以下命令仅比较，不会删除或写入：

    /usr/bin/rsync -rcnvi --delete --out-format='%i|%n%L' '源目录/' '目标目录/'

除了确认退出码为 0，还要确认无文件差异行。U 盘只比较 Oreki-OpenCore 专用目录，重插后用磁盘身份匹配新的盘符。网盘挂载目录的 rsync 结果只证明当前目录回读一致；远端回读或独立校验才证明云备份。大文件和跨平台还以 SHA-256 清单补充核对。
