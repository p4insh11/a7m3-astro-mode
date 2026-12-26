# A7M3 4.03 D4 — 最终显示输出矩阵一次性红屏实验（2026-12-26）
D3 实机读出 en=1，六寄存器原厂值与静态分析一致。D4 只修改这 6 个字中的 4 个，不改变 enable/reserved，不改固件代码、矩阵源或 Flash，不驻留，不采用定时强刷。用户接受 LCD/EVF 一起红。HDMI 未验证，先不连接。本轮仅验证显示，禁止拍摄及写卡时执行。D4 尚未在相机运行；MMIO 写入可能造成画面异常、相机卡死、总线故障；RTOS 不受 Linux 控制，可能重置或同时访问，无法保证安全。务必准备 ON/OFF，电量足够，只有 LCD 或 EVF 实际点亮时才运行。D2 不要再加载。

## 文件及校验
Mac: ~/Documents/Codex/2026-12-25/new-chat/work/a7m3-403/d4_vph_red/
- a7m3_d4_red_on.ko 5588 bytes SHA256 52b66ec013f4a9c045f0780785de903f8819cec5aaec70d41ec77c849dacd86d
- a7m3_d4_red_off.ko 5276 bytes SHA256 40ba3c02d61bc1d2fa36b145db3ab5fbf2f321433a6df11887f28b6d35d84098

两个文件复制至 C:\A7M3。PowerShell：
```powershell
cd C:\A7M3
Get-FileHash .\a7m3_d4_red_on.ko -Algorithm SHA256
Get-FileHash .\a7m3_d4_red_off.ko -Algorithm SHA256
```
在相机当前 Linux shell 验证 tmpfs，Ctrl+C 返回平台：
```sh
cat /proc/mounts | /bin/busybox grep tmp_network
```
必须 tmpfs。平台 >：
```text
push a7m3_d4_red_on.ko /tmp_network/a7m3_d4_red_on.ko
push a7m3_d4_red_off.ko /tmp_network/a7m3_d4_red_off.ko
pull /tmp_network/a7m3_d4_red_on.ko d4_on_verify.ko
pull /tmp_network/a7m3_d4_red_off.ko d4_off_verify.ko
```
另开 PS 验证回读：
```powershell
Get-FileHash C:\A7M3\d4_on_verify.ko -Algorithm SHA256
Get-FileHash C:\A7M3\d4_off_verify.ko -Algorithm SHA256
```
匹配才继续。保持同一开机周期，否则重新传入 D3 并执行 D3 手册预检。平台 > shell 进入 Linux。
## 第一阶段：Service Mode 内实际点亮屏幕
再次运行 D3，确认实际当前屏幕点亮，并取得 stock MATCH：
```sh
/sbin/insmod /tmp_network/a7m3_d3_vph_read.ko
dmesg | /bin/busybox grep a7m3_d3_vph_read
```
最后一条必须为 regs=02000000,00000000,02000000,00000000,00000200,00000001 en=1。若实际无画面或任何数据不同，停止。
```sh
/sbin/insmod /tmp_network/a7m3_d4_red_on.ko
dmesg | /bin/busybox grep a7m3_d4_red
```
期望 PATCH_OK changed regs=003600b7,00130000,00100000,00000000,00000010,00000001。Operation canceled 为主动退出。先看当前服务状态的实际画面有无变色、变暗，记录。若出现异常、PATCH_REFUSED、PATCH_FAILED、PATCH_STOP，不重复加载，正常停止；若屏幕突然全黑且无法判断硬件仍有电，不再执行 MMIO，正常关机重启。不要强制写任意地址。

若正常、有可见画面，可以再执行一次 D3 并记录（不是连续轮询），然后按 Ctrl+C -> exit 返回正常拍摄界面。不要关机或拍摄。观察拍摄参数、MENU、回放已有照片、实时取景，记录各自红色范围、亮度及何时消失。如果切换正常后没有红色，仍记录。服务模式切换可能重置硬件值。
## 第二阶段：恢复
回到 serviceshell -> shell，在实际屏幕点亮且无写卡时，执行 D3，记录最新 MATCH 后才决定：若当前已是 stock，OFF 会报告 already；若当前正是 D4 target，可恢复。
```sh
/sbin/insmod /tmp_network/a7m3_d3_vph_read.ko
dmesg | /bin/busybox grep a7m3_d3_vph_read
/sbin/insmod /tmp_network/a7m3_d4_red_off.ko
dmesg | /bin/busybox grep a7m3_d4_red
/sbin/insmod /tmp_network/a7m3_d3_vph_read.ko
dmesg | /bin/busybox grep a7m3_d3_vph_read
```
预期 RESTORE_OK changed 或 already，D3 最后 stock MATCH。如果不是 stock/target，或 D3 失败、画面黑屏、RESET/异常，则不执行 OFF，避免盲目 MMIO；正常关机重启，保留日志。正常退出、关机重启后确认显示恢复。反馈所有 D3/D4 日志和实际视觉效果。
