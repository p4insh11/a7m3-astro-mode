# A7M3 4.03 D17 — LCD 全红、EVF 原色（实验）
D16 已验证 LCD/EVF 上游源表独立、RAM 工作矩阵按设备切换，并在切回 LCD 时实际变黄。OFF 后源表已恢复，工作矩阵曾滞留标记；用户确认相机后来恢复正常。D17 用 D12 实测全红的转置矩阵修改 LCD 表，保留 EVF 原值。非持久固件、非 UI-only；仅 4.03，不能叠加其他补丁。五处对齐半字，按受限亮度的已知中间状态逐一修改；没有 Flash、备份 API、RTOS 指令或 MMIO 写操作。读探针读取既有六个 VPH 寄存器；访问仅限已验证的稳定 LCD/EVF 请求态且面板需实际点亮。Linux stop_machine 不暂停独立 RTOS，五次写不是原子操作；校准缓存间接写回未完全排除，保留备份，不在实验中改设置、保存校准、更新固件或拍摄，遇异常停止。

## 1. 传入
Mac 工作目录 a7m3-astro-mode/tests/d17_lcd_red 内三个 .ko 复制至 C:\A7M3；对照 SHA256.txt，大小 on 19452 / off 18364 / read 19848。
```powershell
cd C:\A7M3
Get-FileHash .\a7m3_d17_lcd_*.ko -Algorithm SHA256
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
平台 >：
```
push a7m3_d17_lcd_read.ko /tmp_network/a7m3_d17_lcd_read.ko
push a7m3_d17_lcd_on.ko /tmp_network/a7m3_d17_lcd_on.ko
push a7m3_d17_lcd_off.ko /tmp_network/a7m3_d17_lcd_off.ko
shell
```
## 2. 原厂检查及 ON
BusyBox：
```sh
ls -l /tmp_network/a7m3_d17_lcd_*.ko
/sbin/insmod /tmp_network/a7m3_d17_lcd_read.ko
dmesg | /bin/busybox grep a7m3_d17_lcd
```
必须匹配 LCD request=01 gate=00 mode=0 idx=14 selector=0，stages lcd=0 evf=0 work=0，VPH stage=0 en=1。模块打印 Operation canceled 是主动返回 ECANCELED；只相信明确日志。其他值停止。
```sh
/sbin/insmod /tmp_network/a7m3_d17_lcd_on.ko
/sbin/insmod /tmp_network/a7m3_d17_lcd_read.ko
dmesg | /bin/busybox grep a7m3_d17_lcd
```
PATCH_OK stage=5，RAM lcd=5 evf=0；工作矩阵、VPH 仍可能 0。未知或中间状态、签名不符、MMIO 故障等停止，不重复 ON。OFF 可恢复确切已知的 0..5 阶段；如 OFF 拒绝，停止并反馈。

## 3. 一次 90 秒采样
保持屏幕点亮，避免休眠，先仅用眼感应器切换；不要拍照、回放或改设置。
```sh
(trap '' HUP; echo START; /bin/busybox sleep 30; echo LCD1; /sbin/insmod /tmp_network/a7m3_d17_lcd_read.ko; /bin/busybox sleep 25; echo EVF; /sbin/insmod /tmp_network/a7m3_d17_lcd_read.ko; /bin/busybox sleep 25; echo LCD2; /sbin/insmod /tmp_network/a7m3_d17_lcd_read.ko; echo END) </dev/null >/tmp_network/d17_test.txt 2>&1 &
```
运行时即开始手机计时。Ctrl+C 回到 >，exit 退出。0–40s LCD，40–65s EVF（确认实际从取景器中看到的颜色），65–90s 切回 LCD。分别记录实际色彩；30/55/80s 自动采样。90s 后可以在普通模式快速观察 MENU / 回放 / 放大对焦是否保持 LCD 红，返回拍摄界面；不要改参数。若 EVF 也红或任意异常立即停止进一步交互，恢复优先。不测休眠，本次 MMIO 读取要求显示保持点亮。
重新进入 serviceshell -> shell：
```sh
cat /tmp_network/d17_test.txt
dmesg | /bin/busybox grep a7m3_d17_lcd
```
理想 RAM 阶段：5,0,5 / 5,0,0 / 5,0,5；理想 VPH 阶段分别 5/0/5，en=1。注意 source != work != VPH 允许用来诊断；不能说源表成功等于实际显示成功。

## 4. 恢复
```sh
/sbin/insmod /tmp_network/a7m3_d17_lcd_off.ko
/sbin/insmod /tmp_network/a7m3_d17_lcd_read.ko
dmesg | /bin/busybox grep a7m3_d17_lcd
```
RESTORE_OK stage=0，RAM lcd=0 evf=0，工作和 VPH 可能暂时为 5。Ctrl+C -> exit，正常切 EVF 再回 LCD，确认原色，正常关机重启再确认。如果恢复拒绝或颜色重启后仍异常，停止实验并保留日志。不要追加其他补丁。D17 还不是永久安装版本。
