# A7M3 4.03 D16 — LCD 独立色彩标记（Windows）
D15 实机确认 LCD 与 EVF 原厂上游表不同。D16 只测试 LCD 表的最后一个矩阵系数 0x0200 → 0x0080（预期偏黄，不是正式红屏）。固件 4.03 专用。不可叠加 D12 或其他补丁。保留已有整机备份。只修改一处对齐的 RAM 半字，不直接写 Flash、备份属性、MMIO 或 RTOS 指令；LCD 表来自原厂校准属性，间接写回尚不能排除，Linux stop_machine 也不等于暂停 RTOS。此轮不拍照、不改设置、不进入回放、菜单与校准功能。仅作短时间实验，完成后恢复。未知状态时停止，不反复重试。

## 1. 准备
从 Mac 工作目录 a7m3-astro-mode/tests/d16_lcd_marker 复制三份 .ko 到 C:\A7M3。SHA256.txt 带预期哈希。
PowerShell：
```powershell
cd C:\A7M3
Get-FileHash .\a7m3_d16_lcd_*.ko -Algorithm SHA256
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
如果已在 BusyBox，Ctrl+C 返回平台 >，无需再次运行 serviceshell。
平台 >：
```
push a7m3_d16_lcd_read.ko /tmp_network/a7m3_d16_lcd_read.ko
push a7m3_d16_lcd_on.ko /tmp_network/a7m3_d16_lcd_on.ko
push a7m3_d16_lcd_off.ko /tmp_network/a7m3_d16_lcd_off.ko
shell
```
确认三份文件存在且与本地大小一致（read 17440、on 18344、off 17344）：
```sh
ls -l /tmp_network/a7m3_d16_lcd_*.ko
/sbin/insmod /tmp_network/a7m3_d16_lcd_read.ko
dmesg | /bin/busybox grep a7m3_d16_lcd
```
必须见 request=01 gate=00 mode=0 idx=14 selector=0 classes lcd=0 evf=0 work=0 last=0200,0200,0200。否则停止。Operation canceled 是模块主动返回 ECANCELED；只凭日志中的明确结果判断。

## 2. 开启标记
```sh
/sbin/insmod /tmp_network/a7m3_d16_lcd_on.ko
/sbin/insmod /tmp_network/a7m3_d16_lcd_read.ko
dmesg | /bin/busybox grep a7m3_d16_lcd
```
只有 MARKER_OK 且 lcd=1 evf=0 时继续，work 可能为 0 或 1。REFUSED/STOP/FAILED 或类 2 均停止；若 ON 已成功且状态未知，保留日志，不重复 ON。

## 3. 一轮 LCD → EVF → LCD
BusyBox 执行：
```sh
(trap '' HUP; echo D16_START; /bin/busybox sleep 30; echo LCD1; /sbin/insmod /tmp_network/a7m3_d16_lcd_read.ko; /bin/busybox sleep 25; echo EVF; /sbin/insmod /tmp_network/a7m3_d16_lcd_read.ko; /bin/busybox sleep 25; echo LCD2; /sbin/insmod /tmp_network/a7m3_d16_lcd_read.ko; echo D16_END) </dev/null >/tmp_network/d16_lcd.txt 2>&1 &
```
从执行命令开始计时，随后 Ctrl+C 回到 >，输入 exit 回 PowerShell。0–40s LCD，40–65s EVF，65–90s LCD；每段保持实际点亮，观察颜色。只用眼感应器切换，不改菜单设置。90 秒后重新进入 serviceshell，输入 shell。
```sh
cat /tmp_network/d16_lcd.txt
dmesg | /bin/busybox grep a7m3_d16_lcd
```
预期稳定采样：LCD request=01 work=1，EVF request=02 work=0，LCD2 request=01 work=1；三个采样都保持 lcd=1 evf=0。实际上游可能被重新加载，若标记消失也有研究价值，不再 ON。

## 4. 恢复（必须）
BusyBox：
```sh
/sbin/insmod /tmp_network/a7m3_d16_lcd_off.ko
/sbin/insmod /tmp_network/a7m3_d16_lcd_read.ko
dmesg | /bin/busybox grep a7m3_d16_lcd
```
RESTORE_OK changed 或 already 且 lcd=0 evf=0 为源表恢复；work 可能须正常切换才恢复。若 OFF 拒绝或异常，停止并反馈，不执行其他写入。正常退出后观察 LCD/EVF 恢复原色，然后正常关机重启，确认颜色正常。未验证间接校准属性持久化路径，不能宣称没有任何永久影响。返回全部日志和三次颜色观察。尚未实机验证 D16。
