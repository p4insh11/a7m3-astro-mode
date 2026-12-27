# U16 — 天文模式二快速组合验证（ILCE-7M3 4.03）

U15 已通过，仅 UI 红色、自动 LCD/EVF 切换及恢复。本轮保留同一颜色、目标对象和写入范围，只调整采样节奏和时间上限，不叠加 D12/D17 或其它补丁。先测快速切换与回放/放大对焦，不再重复长时间静态观察。

## 准备

- Windows C:\A7M3 放入项目 tools/u12_panel_state/u16_fast_ui.sh，保持 LF。
- 镜头盖打开，选择普通彩色场景；关闭自动休眠或延至 30 分钟。
- 必须是 U13 验证后的同一次开机，U15 已恢复原厂。若已关机/重启，先重做 U13 面板映射只读验证，不能伪造旧日志或复用未验证地址。
- 使用已验证的 4.03；本轮不改 Flash。

PowerShell:
```powershell
cd C:\A7M3
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```

平台 shell 的 > 提示符：
```text
push u16_fast_ui.sh /tmp_network/u16_fast_ui.sh
shell
```

BusyBox 的 # 提示符：
```sh
ls -l /tmp_network/u13.sig /tmp_network/u13.log /tmp_network/u16_fast_ui.sh
/bin/busybox sh /tmp_network/u16_fast_ui.sh </dev/null >/tmp_network/u16.log 2>&1 &
```

若任一文件缺失则停止，不运行测试。启动只执行一次。立即开始计时，Ctrl+C 返回 >，输入 exit，正常回到拍摄界面。

| 时间（启动后约） | 操作 | 观察 |
|---|---|---|
| 0–35s | 退出 service mode，保持 LCD | 30s 后自行变红，取景原色 |
| 40–50s | EVF | UI 恢复白色，估计所需时间 |
| 50–60s | LCD | UI 变红，估计所需时间 |
| 60–70s | MENU，返回拍摄界面 | UI 红 |
| 70–85s | 回放照片，退出回放 | 分别观察文字和照片颜色 |
| 85–95s | 放大对焦，退出放大 | UI 红，取景原色 |
| 95–105s | EVF | UI 白，取景原色 |
| 105–115s | LCD | UI 红 |
| 115–140s | 保持 LCD，勿操作 | 约 120s 自动恢复，140s 前确认 |

上述观察均是验收目标，不是假定结果；可记录异常或无法完成的项目。不要同时开启其他实验，不要关机或休眠至测试结束。

140s 后重新连接 serviceshell，输入 shell：
```sh
cat /tmp_network/u16.log
ls -l /tmp_network/u16.samples
```
应有 POLL_INTERVAL（0.25 或回退 1）、PRECHECK_OK、APPLIED LCD/EVF、RESTORE_OK 或 RESTORE_ALREADY、STOCK_PAIR_OK、U16_END。样本按实际切换次数变化，每条 20 字节。STOP、RESTORE_UNCONFIRMED 或 STOCK_PAIR_NOT_CONFIRMED 均不算通过。若显示异常，先收回日志，确认没有正在写卡后正常关机重启，不连续重复注入。

Ctrl+C 返回 >：
```text
pull /tmp_network/u16.log u16.log
pull /tmp_network/u16.samples u16.samples
exit
```

将日志和样本放入 A7M3 test，反馈最快/最慢切换时间和回放/放大时颜色。不必为此次测试拍新 RAW。

## 实现说明

保留 U15 的对象、映射、原厂字节、非截断 IO 自测、面板复查、允许值、恢复保护；仍需要连续两次同面板，轮询目标 250ms（启动前确认实际 sleep 至少 150ms，不支持则 1s）。更快轮询会增加读取频率，实际延迟和 CPU 负载尚未验证。90s 活动窗口基于 uptime，不按轮询次数计时。只在状态变化时更新，不高频覆写颜色。遇未知面板状态停止并尝试恢复；不写有效缓存、全局引擎旗标、MMIO 或 Flash。用户态改 dirty 位仍存在 native 并发竞态，不是持久化版本。脚本本地语法检查通过，未实机执行。
