# D10 — A7M3 4.03 原厂显示加载红屏试验

D9 四组稳定值相同，不能区分拍摄、MENU 和回放。D10 在正常拍摄状态中一次性修改已知的工作 RAM 矩阵源，使用 D7 实际变红的系数，让原厂回放切换自行加载。没有 MMIO 写入、Flash 写入、原厂函数调用或持续重写，但 RTOS 并发、校准数据持久化路径尚未完全证明。只测试本机已验证的 4.03，电量充分，闲置状态，勿拍摄、写卡、改校准、升级或连接 HDMI。若异常停止，不强制操作。

## Windows 准备
从 Mac 项目 `work/a7m3-403/d10_red_source/` 复制：
- a7m3_d10_red_on.ko (5364 bytes) SHA256 2b13dcf1a9a9f8cbde395ea4dceb181e4eed72e414c0dc90fc17ec40d61f340a
- a7m3_d10_red_off.ko (5020 bytes) SHA256 ba8b5e1d6ddc1c5df86d68b099c5fadd23e9f9a5f527194ec0287e65cb98d616

同时需要已有的 a7m3_d1_display.ko（如 tmpfs 已存在，可沿用本次已验证文件）。Windows C:\A7M3:
```powershell
cd C:\A7M3
Get-FileHash .\a7m3_d10_red_on.ko -Algorithm SHA256
Get-FileHash .\a7m3_d10_red_off.ko -Algorithm SHA256
```
两个匹配才继续。当前 BusyBox # 时 Ctrl+C 回到平台 >；如果已经在 PowerShell，则先执行 .\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell。
```
push a7m3_d10_red_on.ko /tmp_network/a7m3_d10_red_on.ko
push a7m3_d10_red_off.ko /tmp_network/a7m3_d10_red_off.ko
pull /tmp_network/a7m3_d10_red_on.ko d10_on_verify.ko
pull /tmp_network/a7m3_d10_red_off.ko d10_off_verify.ko
```
另开 PowerShell 对回读文件 Get-FileHash 校验相同。平台输入 shell。
```sh
cat /proc/mounts | /bin/busybox grep tmp_network
ls -l /tmp_network/a7m3_d10_red_on.ko /tmp_network/a7m3_d10_red_off.ko /tmp_network/a7m3_d1_display.ko
/sbin/insmod /tmp_network/a7m3_d1_display.ko
dmesg | /bin/busybox grep a7m3_d1_display
```
确认 tmpfs 和原厂 selector=0、ready=1、default_ready=1、ccm=0200,0000,0000,0000,0200,0000,0000,0000,0200。缺失探针则先从 work/a7m3-403/d1_display_probe/ 复制 a7m3_d1_display.ko 到 Windows，退出 BusyBox 后在平台 > 执行 push a7m3_d1_display.ko /tmp_network/a7m3_d1_display.ko。大小 4456 bytes，SHA256 4e3ecb35c15754e46b53cc1885323b8bf9f8895312c0bc3b0a11829960afbd60。其他条件不满足不要运行。

## 正常模式测试
本次仅一次 ON，之后两次 D1 只读。先调好屏幕保持亮，准备一张已有回放照片，不拍新照片。执行下面一行，并从执行时开始计时：
```sh
if [ -s /tmp_network/a7m3_d1_display.ko ] && [ -s /tmp_network/a7m3_d10_red_on.ko ] && [ -s /tmp_network/a7m3_d10_red_off.ko ]; then (trap '' HUP; echo D10_START; cat /proc/uptime; /bin/busybox sleep 35; echo D10_ON; /sbin/insmod /tmp_network/a7m3_d10_red_on.ko; echo D10_BEFORE_PLAY; /sbin/insmod /tmp_network/a7m3_d1_display.ko; /bin/busybox sleep 30; echo D10_AFTER_PLAY; /sbin/insmod /tmp_network/a7m3_d1_display.ko; echo D10_END; cat /proc/uptime) </dev/null >/tmp_network/d10_native_red.txt 2>&1 & else echo STOP_MISSING_MODULE; fi
```
- Ctrl+C → exit 返回 Windows，立即停在正常拍摄界面。
- 35 秒到时观察是否变红。D10 不直接写硬件，未变色不代表失败。
- 从执行命令起 45–50 秒进入回放，保持到至少 75 秒，观察是否红、白或其他异常。
- 再尝试正常返回拍摄、MENU，记录颜色。不要拍摄新照片。
- 出现异常：不等待、不重复执行写入，能正常退出则尽快正常关机，待开机后复查原厂状态。

## 记录及恢复
PowerShell 重新执行 .\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell，平台输入 shell。BusyBox:
```sh
cat /tmp_network/d10_native_red.txt
dmesg | /bin/busybox grep a7m3_d10_red
dmesg | /bin/busybox grep a7m3_d1_display
/sbin/insmod /tmp_network/a7m3_d10_red_off.ko
dmesg | /bin/busybox grep a7m3_d10_red
/sbin/insmod /tmp_network/a7m3_d1_display.ko
dmesg | /bin/busybox grep a7m3_d1_display
```
预期 OVERRIDE_OK changed (或 already)、D1 target ccm=0036,0000,0000,00b7,0010,0000,0013,0000,0010；OFF RESTORE_OK changed/already；D1 原厂单位矩阵。Operation canceled 是模块主动返回。若 REFUSED/STOP/FAILED，不反复写入，正常关机重启。恢复源后硬件可能保留之前加载的矩阵，因此完成后 Ctrl+C → exit，正常关机再开机，确认显示正常。不要再运行 D7 ON。提供日志及各界面颜色。
