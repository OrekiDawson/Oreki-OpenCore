# AGENTS.md

- 任务书.md 为唯一现行目标；自主研究和快速迭代，技术路线由 Codex 决定。任务书与规则同步更新，历史留 Git 和 Reports。以真实证据判断，匹配对照实验条件，不重复无效测试或过度审计，不以关闭 Watchdog、核心服务或安全验证冒充修复。
- 保护 Ubuntu、APFS、Ventoy、OREKISRC、用户数据和独立引导。未经授权不抹盘、重装、重分区、Reset NVRAM、修改 BIOS 安全设置或覆盖其他引导。内部硬件由用户关机断电后操作；不擅自切换模型、Provider、推理强度或网络配置。
- 新实机 EFI（含诊断版）先提交脱敏配置、脚本和方案，经 PR、Ubuntu/Windows CI、Kody 通过并合并；默认分支禁止删除、强推及常规旁路，零人工审批、解决审查对话。核对 main 合并 SHA 及其 CI，从干净隔离检出和固定校验依赖构建，仅恢复已核验私有 MLB、ROM、SystemSerialNumber、SystemUUID，核对受控文件并通过对应 ocvalidate，写盘回读。通知重启前提供 PR、完整 SHA、产物摘要、变更、目的和回滚路径。未修改的已验收 EFI 无需重复门禁。随时 PR，中文提交，不重复本地审查。
- 保留可用救援及回滚版本，写盘前核对设备，rsync -rcnvi --delete 仅预演。内部 ESP 部署前完整备份至目标盘外并逐项核对 SHA-256，保留其他引导，拔 U 盘验证双系统。首次桌面和完整加速基线永久归档。
- GitHub 仅保存脱敏可复现内容；真实身份、凭据、原始日志、私有 EFI、Apple 安装资源仅私有保存。Google Drive、OneDrive、小米云盘归档同 SHA-256 并验证，不可用如实记录。保护未提交成果，不重复备份未变化内容。使用可信上游及官方 Apple 资源。
