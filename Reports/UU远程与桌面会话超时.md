# J 版桌面反复退回登录窗口与 UU 远程自启

2026 年 12 月 14 日，macOS Sequoia 15.8.3（24H241），以下均为北京时间。安装 UU 远程 4.51.0 并授予录屏权限后，桌面多次卡住并退回登录窗口。卸载后重新进入用户桌面，处置期间 SSH 保持连接。

**直接原因**　五份 WindowServer 诊断报告的启动会话标识相同。每次都是 WindowServer 主线程无响应，距离上次成功向看门狗报到已过 40 秒，系统终止并重建图形会话。五次进程号不同，内核运行时间递增。该时段未发现新的内核 Panic、loginwindow 或 UU 独立崩溃报告。

**为什么 UU 会反复出现**　登录窗口既会恢复上次打开的应用，也会启动独立登录项。移除恢复列表中的 UU 后，独立登录项仍启动了主程序。随后 UURemoteHelper 调用 launchctl 重新启用了登录代理和系统守护进程。两个服务的配置均包含 RunAtLoad 和 KeepAlive。因此仅停进程、禁用后台服务或移除一处恢复记录，都不能阻止它再次运行。

**仍待确认**　五份采样均有 UU 主程序在场。撤销辅助功能与录屏权限后仍发生三次超时，第三次采样可见 UU 主程序，未见 UURemoteDaemon、UURemoteService 或 UURemoteServer。现有证据支持 UU 随登录启动与复发相关，无法把卡死单独归因于录屏授权、某次捕获调用或某个驱动。未重新安装 UU 做复现测试。

**五次故障的实机记录**

| 时间 | WindowServer PID | 内核运行秒数（报告值） | 同期观察 |
|---|---:|---:|---|
| 20:27:04 | 135 | 8500 | 20:25:21 系统记录 UU 录屏授权，首次超时采样有主程序及后台组件。 |
| 20:28:44 | 9881 | 8600 | 登录窗口从恢复列表第 1 项启动 UU。 |
| 20:40:54 | 10262 | 9300 | 20:38 系统守护进程被标记为禁用，随后守护进程和登录代理均转为非活动状态，20:39 撤销两项授权。20:40:01 登录窗口再次恢复 UU 主程序。 |
| 20:44:14 | 11195 | 9500 | 从恢复列表移除 UU 后，独立登录项仍拉起 UU，Helper 重新启用两个服务。 |
| 20:45:24 | 11885 | 9600 | UU 已重新进入恢复列表，位于第 7 项。主程序及后台组件再次出现。 |

**图形环境与脱敏日志**

沿用 [J 版首次桌面](首次桌面.md) 的 OpenCore 1.0.8 DEBUG、iMacPro1,1、Ryzen 5 5600G、Vega 7、主板 DP。已核验的复现提交为 PR #20 的 `2597b6870726c62ecf6e8f2f9e9a95692f07ad2f`，最初构建提交未核实。同次启动的 OpenCore、内核及持久日志见该报告。该基线启用 `-NRedOff`，显存报告 7 MB，Metal 设备数为 0。

五份 IPS 均记录 `WATCHDOG`、代码 1 和 `unresponsive work processor(s): WindowServer main thread`。五份 spin 中，WindowServer 均有涉及 QuartzCore、CoreImage、OpenCL 与 libcldcpuengine 的采样。下列偏移量来自未完全符号化的调用栈，省略中间帧。第一份主线程在等待，第二份主线程进入图像处理路径。采样只能说明当时的执行位置。

```text
20:27:04  ws_main_thread  SkyLight +1035260 → libdispatch.dylib +12690 → libsystem_kernel.dylib +8982
20:28:44  ws_main_thread  SkyLight +1035229 → QuartzCore +1915514 → CoreImage +303104 → OpenCL +12942 → libcldcpuengine.dylib +17021
```

统一日志摘录保留事件时间和关键字段，省略主机、账户与连接信息。

```text
20:25:21.529  tccd  Update Access Record: kTCCServiceScreenCapture for com.netease.uuremote to Allowed
20:38:33.760  launchd  Setting service com.netease.uuremote.daemon to disabled
20:38:33.773  launchd  service inactive: com.netease.uuremote.daemon
20:38:33.781  launchd  service inactive: com.netease.uuremote.agent
20:38:34.019  UURemoteServer  Termination complete. Exiting without sudden termination.
20:39:40.516  tccd  type=Delete, service=kTCCServiceAccessibility, identifier=com.netease.uuremote
20:39:41.843  tccd  type=Delete, service=kTCCServiceScreenCapture, identifier=com.netease.uuremote
20:40:01.317  loginwindow  persistentAppPreLaunch | Index:0, bundleID:com.netease.uuremote
20:43:03.231  loginwindow  LaunchItemsInSharedFileListRef | performAutolaunch, launching: /Applications/UURemote.app
20:43:17.296  launchd  Setting service com.netease.uuremote.agent to enabled (launchctl ← UURemoteHelper)
20:43:17.613  launchd  Setting service com.netease.uuremote.daemon to enabled (launchctl ← UURemoteHelper)
20:44:27.230  loginwindow  persistentAppPreLaunch | Index:6, bundleID:com.netease.uuremote
20:45:25.089  WindowServer  Software compositor activated.
```

**处置和验证**

通过 SSH 停止 UU，撤销其辅助功能与屏幕录制授权，移除恢复列表中的 UU，卸载应用、登录代理、系统守护进程、专属麦克风驱动和命令行链接。独立登录项原先指向的 /Applications/UURemote.app 已移除。通过 SSH 查询登录项时系统未授予读取权限，未能验证该条目本身是否已删除。复查时辅助功能为拒绝，录屏无授权记录。原始诊断及相关日志保存在本机私有目录，五组 IPS 和 spin 均通过 SHA-256 校验。

截至 20:50:49，控制台已归属登录用户，Finder 和 Dock 连续运行 2 分 20 秒，WindowServer PID 12330 连续运行 5 分 25 秒。未见 UU 进程或新的超时报告，原 SSH 会话仍在。此结果仅覆盖短时观察，图形加速和长期稳定性仍需单独验证。Metal 修复前以 SSH 为主要控制通道。

本次处置未重启整机，未重置 NVRAM，未改动 J 版引导、SMBIOS、共享 ESP 或 Ubuntu。
