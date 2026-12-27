# U17 — Mode 2 三档红色强度（ILCE-7M3 4.03）

U16 已完成五次面板状态切换、原厂恢复；本轮只改变已验证 UI 局部 RGBA 过滤器的数值，不改变 LCD 背光、图像处理或 EVF。低/中/高红色数字系数约 25/50/75%，不是测量到的屏幕亮度。中档是 U15/U16 已验证值，新低高档待实机验证。此前 U16 实测从首次检测面板变化到写入后采样 1.28–1.61 秒，不是瞬时切换。

## 单轮验证

复制 tools/u12_panel_state/u17_ui_brightness.sh 至 Windows C:\A7M3。保持 U13 验证后同一次开机、U16 已完成恢复，镜头盖打开。关掉自动休眠，先不使用其他补丁。重启后必须重新做 U13 且不能伪造标记。

PowerShell:
```powershell
cd C:\A7M3
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```

平台 shell:
```text
push u17_ui_brightness.sh /tmp_network/u17_ui_brightness.sh
shell
```

BusyBox:
```sh
ls -l /tmp_network/u13.sig /tmp_network/u13.log /tmp_network/u17_ui_brightness.sh
```
全部存在才继续。
```sh
/bin/busybox sh /tmp_network/u17_ui_brightness.sh </dev/null >/tmp_network/u17.log 2>&1 &
```
立即计时，Ctrl+C，返回 > 后 exit。时间从启动算起：

| 时间 | 观察 |
|---|---|
| 0–30s | 正常 LCD，退出服务模式 |
| 35–55s | 低档，拍摄 UI 及 MENU，可读性 |
| 58–80s | 中档，观察差异 |
| 83–100s | 高档，观察差异，回放照片/放大对焦 |
| 100–110s | EVF，UI 和取景原色 |
| 110–116s | LCD，高档红色恢复 |
| 120–140s | LCD 自动恢复原色 |

记录哪档适合真实暗环境；分别确认回放中照片内容跟文字、放大取景跟文字是否都红。不要只观察镜头盖黑场，也不需要拍摄新 RAW。

140s 后重新进入 serviceshell 和 shell：
```sh
cat /tmp_network/u17.log
ls -l /tmp_network/u17.samples
```
要求 APPLIED LCD_LOW / LCD_MED / LCD_HIGH / EVF，恢复 RESTORE_OK 或 RESTORE_ALREADY，STOCK_PAIR_OK, U17_END。若 STOP 或恢复未确认，不继续注入，先取回日志、确认没有写卡，正常关机重启以恢复 RAM。脚本只读面板请求，写入同一个已验证的局部 RGBA 和原厂 dirty 位，保留 U16 签名、映射、对象身份、允许值、IO 自测和自动恢复保护，仍有并发竞态，不属于持久化方案。

Ctrl+C 返回 >：
```text
pull /tmp_network/u17.log u17.log
pull /tmp_network/u17.samples u17.samples
exit
```

放入 A7M3 test 后反馈强度和可读性。不必重复 U16 验证项目。
