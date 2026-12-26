# A7M3 4.03 — D2 共用低亮度红屏实验（2026-12-26）

D1/D1b 在同一开机周期 LCD/EVF 选择状态下均读到同一套原厂数据。用户接受两者同时变红。此次只做短时显示效果试验，不拍摄，不使用其他实验模块。仅适用于该台已验证的 4.03。模块修改原厂工作 RAM 的九系数矩阵源（5 个半字实际变化），不调用 RTOS 函数，不写代码、MMIO 或 Flash；原厂是否重新加载、是否涉及其他屏幕和实际色彩通道仍待实机验证。对 RTOS 并发及持久化路径的证明不完整。实验期间不要操作校准、恢复出厂、升级、备份写入等功能；完成后务必还原并正常关机重启确认。不要在写卡时执行或重连 USB。需电池充足。

## 1. 文件准备
Mac 项目目录 `~/Documents/Codex/2026-12-25/new-chat/work/a7m3-403/d2_red_source/`，两个文件均复制到 Windows C:\A7M3。
- a7m3_d2_red_on.ko (5348 bytes), SHA256 cc766aeef66547cbf748efbfb70fa8cf41d60687a582e4675415bdcc34af0a87
- a7m3_d2_red_off.ko (5020 bytes), SHA256 71bbb4cbaaf08b7469c3e721a25c5ca9bd91cb7fe33de248b6426fdaefa814fe

```powershell
cd C:\A7M3
Get-FileHash .\a7m3_d2_red_on.ko -Algorithm SHA256
Get-FileHash .\a7m3_d2_red_off.ko -Algorithm SHA256
```

如果当前相机仍在 Linux # 提示符，按 Ctrl+C 返回 PMCA 平台 >。否则先执行 ` .\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell`，平台输入 shell，确认 `cat /proc/mounts | /bin/busybox grep tmp_network` 显示 tmpfs，再 Ctrl+C 返回平台。两份文件一起传入（禁止用 /tmp）：
```text
push a7m3_d2_red_on.ko /tmp_network/a7m3_d2_red_on.ko
push a7m3_d2_red_off.ko /tmp_network/a7m3_d2_red_off.ko
pull /tmp_network/a7m3_d2_red_on.ko d2_on_verify.ko
pull /tmp_network/a7m3_d2_red_off.ko d2_off_verify.ko
```
另开 PowerShell 校验回读副本：
```powershell
cd C:\A7M3
Get-FileHash .\d2_on_verify.ko -Algorithm SHA256
Get-FileHash .\d2_off_verify.ko -Algorithm SHA256
```
两份均须匹配。平台输入 shell，Linux 下确认：
```sh
ls -l /tmp_network/a7m3_d2_red_on.ko /tmp_network/a7m3_d2_red_off.ko
/sbin/insmod /tmp_network/a7m3_d1_display.ko
dmesg | /bin/busybox grep a7m3_d1_display
/sbin/insmod /tmp_network/a7m3_d1b_panel.ko
dmesg | /bin/busybox grep a7m3_d1b_panel
```
需同此前 D1/D1b 原厂数据。若重启，探针须重新传入校验。此轮不同时加载 R4/S3。

## 2. 启用并观察
```sh
/sbin/insmod /tmp_network/a7m3_d2_red_on.ko
dmesg | /bin/busybox grep a7m3_d2_red
/sbin/insmod /tmp_network/a7m3_d1_display.ko
dmesg | /bin/busybox grep a7m3_d1_display
```
只在 OVERRIDE_OK 后继续。D1 期望 `0036,00b7,0013,0000,0010,0000,0000,0000,0010`。Operation canceled 是主动卸载，不是失败。若 REFUSED / FAILED / STOP、黑屏、卡死或其他异常，不反复加载、不强制写入；能正常使用 shell 时优先还原，然后正常关机（等待写卡完成）。STOP 状态的混合矩阵会拒绝 OFF，不能用强制命令，正常关机重启后复查。

观察当前实际亮着的显示设备。Ctrl+C -> exit 退出 service mode，不重启、不拍照，正常原厂操作进入/退出菜单、回放已有照片、实时取景；有需要可用原厂 LCD/EVF 切换，记录是否变色（及变化发生时机、能否看清、亮度、色调）。不要更改校准或备份配置，不连接 HDMI。若画面未变色，不说明数据修改失败，可能原厂没有重新加载或重新加载了别的矩阵。不要尝试人为调用 RTOS 或写寄存器。

## 3. 必须还原
回到 serviceshell -> shell，若同一开机周期，模块应仍在 tmpfs。再次执行 D1 记录当前源，再执行 OFF：
```sh
/sbin/insmod /tmp_network/a7m3_d1_display.ko
dmesg | /bin/busybox grep a7m3_d1_display
/sbin/insmod /tmp_network/a7m3_d2_red_off.ko
dmesg | /bin/busybox grep a7m3_d2_red
/sbin/insmod /tmp_network/a7m3_d1_display.ko
dmesg | /bin/busybox grep a7m3_d1_display
```
期望 RESTORE_OK changed 或 already，D1 恢复原厂单位矩阵 `0200,0000,0000,0000,0200,0000,0000,0000,0200`。还原源不保证已加载到硬件的矩阵立即复原，正常退出服务模式并关机重启确认正常显示。若相机异常或 OFF 不匹配，停止，保留日志，不写 Flash。请反馈屏幕效果、全部日志，以及重启恢复结果。
