# A7M3 4.03 D8 — 正常拍摄模式一次性低亮度红屏验证
2026-12-26。D7 服务态实际字体变红与精确恢复通过；D6 背景任务在正常状态区间完成 D3，原厂驻留矩阵仍为单位矩阵、en=1。D8 复用 D7 模块，只有一次延迟写入，不常驻，不定时反复强刷，不修改 Flash。正常模式硬件写入尚未实机验证，屏幕关断时存在总线异常/卡死风险。仅限该台 4.03，同一开机周期，确保两份 D7 和 D3 模块在 /tmp_network tmpfs 中，且原厂状态已恢复。如果此前已重启，必须按 D7 手册重新传入、校验和预检。 

**仅在以下条件全部满足时开始：**相机空闲且没有写卡；电池充足；正常模式选 LCD-only，确认不会在短时间内自动关屏；能在延迟到期前退出服务，保持 LCD 实际点亮至少约60秒；期间不切换 EVF、不进入回放/睡眠、不接 HDMI、不拍摄。如无法保持实际显示，暂不做本测试。若手忙脚乱、尚在服务状态时无法退出，可在延迟结束前 kill 后台 shell PID；如果已退出服务且 LCD 无法保持点亮，在延迟到期前正常关机，不强制拔电。

## 1. 预检
相机 Linux #：
```sh
cat /proc/mounts | /bin/busybox grep tmp_network
ls -l /tmp_network/a7m3_d7_red_on.ko /tmp_network/a7m3_d7_red_off.ko /tmp_network/a7m3_d3_vph_read.ko
```
文件必须已校验，tmpfs 必须匹配。实际屏幕点亮时：
```sh
/sbin/insmod /tmp_network/a7m3_d3_vph_read.ko
dmesg | /bin/busybox grep a7m3_d3_vph_read
```
最后 MATCH 必须是 02000000,00000000,02000000,00000000,00000200,00000001，en=1。
## 2. 一次延迟启用
输入以下一行。35秒后仅执行一次 ON。不会自动重试、不会在未知屏幕状态下自动执行 OFF。
```sh
(trap '' HUP; echo D8_START; cat /proc/uptime; if /bin/busybox sleep 35; then echo D8_ON; cat /proc/uptime; /sbin/insmod /tmp_network/a7m3_d7_red_on.ko; echo D8_END; cat /proc/uptime; fi) </dev/null >/tmp_network/d8_normal_red.txt 2>&1 & echo $!
```
立即 Ctrl+C -> exit，正常操作进入 MENU 或拍摄参数界面二选一，保持 LCD 有画面不变至少60秒（不要触发休眠）。观察35秒左右是否低亮红色。先不切换界面；若正常模式红色成功，再记录普通菜单或返回拍摄界面时是否恢复颜色（仅正常界面切换、仍确保 LCD 点亮；不拍摄）。如果出现异常、黑屏、卡死，停止，不重试；可正常关机时正常关机重启，避免在黑屏未知电源状态继续访问 MMIO。
## 3. 恢复与记录
正常回 serviceshell -> shell，先读日志：
```sh
cat /tmp_network/d8_normal_red.txt
dmesg | /bin/busybox grep a7m3_d7_red
```
实际画面点亮且空闲时，执行：
```sh
/sbin/insmod /tmp_network/a7m3_d3_vph_read.ko
dmesg | /bin/busybox grep a7m3_d3_vph_read
```
若最后 D3 是 stock 或精确 D7 target 00360000,000000b7,00100000,00130000,00000010,00000001，再 OFF 并独立读回：
```sh
/sbin/insmod /tmp_network/a7m3_d7_red_off.ko
dmesg | /bin/busybox grep a7m3_d7_red
/sbin/insmod /tmp_network/a7m3_d3_vph_read.ko
dmesg | /bin/busybox grep a7m3_d3_vph_read
```
若 D3 不匹配/故障或当前屏幕黑屏，不再盲目访问/写硬件，正常关机重启。预期 RESTORE_OK changed 或 already，独立 D3 stock，关闭重启确认显示正常。报告延迟开启时实际颜色变化、界面状态、是否切换后重置，以及日志。此测试不证明持久化或 RAW 不受影响，后续需独立实拍。
