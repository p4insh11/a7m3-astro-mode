# D18 — Mode 1 全屏红高档（4.03）
D17 已实测 LCD 全屏红、EVF 原色（红色数字系数合计 256/512）。D18 只将同一 LCD 源矩阵的五处半字比例提高至 384/512，其余路径与 D17 相同。目标是证明较高红色强度，同非实际背光亮度。保留原 D17 作为较低档，不叠加 U17、D17 或其他补丁。本轮仅高档首次验证；中间档预留。必须使用 D18 自己的 OFF 和 READ，不能混用 D17。

## Windows
将 tests/d18_lcd_brightness 内三个 .ko 复制到 C:\A7M3（SHA256.txt 验证）；相机 4.03，U17 已完成 RESTORE_OK/STOCK_PAIR_OK，保持正常拍摄界面，避免休眠、改设置、拍摄、写卡、更新固件。开启镜头盖。

PowerShell:
```powershell
cd C:\A7M3
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
平台 >:
```text
push a7m3_d18_high_read.ko /tmp_network/a7m3_d18_high_read.ko
push a7m3_d18_high_on.ko /tmp_network/a7m3_d18_high_on.ko
push a7m3_d18_high_off.ko /tmp_network/a7m3_d18_high_off.ko
shell
```
BusyBox:
```sh
/sbin/insmod /tmp_network/a7m3_d18_high_read.ko
dmesg | /bin/busybox grep a7m3_d18_high
```
只在 RAM lcd=0 evf=0 work=0、LCD request=01 gate=00 mode=0 idx=14 selector=0 以及 VPH stage=0 en=1 都匹配时运行 ON:
```sh
/sbin/insmod /tmp_network/a7m3_d18_high_on.ko
dmesg | /bin/busybox grep a7m3_d18_high
```
预期 PATCH_OK stage=5。Operation canceled 是特意让模块不常驻。出现 REFUSED/STOP/其他异常停止。

保持实际面板点亮：
```sh
(trap '' HUP; echo D18_START; /bin/busybox sleep 30; echo EVF; /sbin/insmod /tmp_network/a7m3_d18_high_read.ko; /bin/busybox sleep 25; echo LCD; /sbin/insmod /tmp_network/a7m3_d18_high_read.ko; echo D18_END) </dev/null >/tmp_network/d18_test.txt 2>&1 &
```
立刻 Ctrl+C，exit。0–20s LCD，20–40s EVF（保持实际显示），40–65s LCD（应变为高档全屏红）。比较之前 D17 亮度，可快速观察菜单字体，再回拍摄界面，不改设置。65s 后重新进 serviceshell -> shell。
```sh
cat /tmp_network/d18_test.txt
dmesg | /bin/busybox grep a7m3_d18_high
/sbin/insmod /tmp_network/a7m3_d18_high_off.ko
/sbin/insmod /tmp_network/a7m3_d18_high_read.ko
dmesg | /bin/busybox grep a7m3_d18_high
```
要求 RESTORE_OK stage=0，LCD/EVF 源恢复 0；允许工作矩阵/VPH 仍临时 stage=5。退回正常拍摄，切 EVF 再回 LCD 确认恢复；随后正常关机重启。若恢复拒绝、显示异常、读探针未知/故障，不重复注入或继续其它实验；保留日志，确认没有写卡后正常关机重启。

日志保存（恢复操作后）：
```sh
dmesg | /bin/busybox grep a7m3_d18_high > /tmp_network/d18.log
```
Ctrl+C 回 >：
```text
pull /tmp_network/d18.log d18.log
pull /tmp_network/d18_test.txt d18_test.txt
exit
```

限制：与 D17 相同，五次半字写和读回非 RTOS 原子操作，不写 Flash、RTOS 指令、MMIO（READ 仅在已验证活跃状态读取 VPH 寄存器）；尚不能排除间接校准写回。模块独立恢复确切的 D18 前缀，不支持 D17 红矩阵。离线编译和重定位/符号/阶段检查通过，尚未实机测试。
