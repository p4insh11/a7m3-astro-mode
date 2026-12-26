# A7M3 4.03 D5 — 红色通道识别与正常状态交接预检
日期 2026-12-26。D4 修改 VPH 成功且独立读回稳定约 27 秒，界面字体变绿；退出 service mode 颜色恢复正常。当前尚未验证真正红色，也未实现正常拍摄状态持续红屏。

D5 仍是短时一次性 MMIO 实验，只有屏幕实际点亮、相机空闲、无写卡且 D3 原厂矩阵匹配才执行。不要重试失败操作；硬件访问存在总线/显示异常风险。无需关闭 EVF。准备成对还原模块，逐组恢复，禁止叠加。若黑屏或异常，不盲目访问 MMIO，正常关机重启。不要拍摄，不更改校准/Flash，不接 HDMI。

## 1. 传入
Mac `~/Documents/Codex/2026-12-25/new-chat/work/a7m3-403/d5_vph_channel/`，复制四份到 C:\A7M3（先做 row1，row2 备用）。
| File | bytes | SHA256 |
|---|---:|---|
| a7m3_d5_r1_on.ko | 5652 | 92019b5172698408df8c9cee2d7fa74bbd3f4bb56e4ff83ef3f99471babdfbd6 |
| a7m3_d5_r1_off.ko | 5324 | 115f24050b5426b17ae2b4c66515f2ae69c47f9c929851e33b30d27b4b17251b |
| a7m3_d5_r2_on.ko | 5652 | 07a3d365eddad1c6bf8d8952b875828acc7394617807bc2d7d567d02fa1b52ee |
| a7m3_d5_r2_off.ko | 5324 | c49ad86f6ac9ac18080ee8af2145c38e99012730c9b795c5dd64a8cc5850da0d |

PowerShell:
```powershell
cd C:\A7M3
Get-FileHash .\a7m3_d5_r*.ko -Algorithm SHA256
```
相机 Linux # 确认 /tmp_network 的 tmpfs，Ctrl+C 回平台 >：
```text
push a7m3_d5_r1_on.ko /tmp_network/a7m3_d5_r1_on.ko
push a7m3_d5_r1_off.ko /tmp_network/a7m3_d5_r1_off.ko
pull /tmp_network/a7m3_d5_r1_on.ko r1on_verify.ko
pull /tmp_network/a7m3_d5_r1_off.ko r1off_verify.ko
```
另开 PowerShell 校验 r1on_verify.ko、r1off_verify.ko 对应 SHA256。输入 shell。
## 2. 测第二行（row1）
先 D3：
```sh
/sbin/insmod /tmp_network/a7m3_d3_vph_read.ko
dmesg | /bin/busybox grep a7m3_d3_vph_read
```
最后一条 D3 必须为 stock regs=02000000,00000000,02000000,00000000,00000200,00000001 en=1。实际有画面才继续：
```sh
/sbin/insmod /tmp_network/a7m3_d5_r1_on.ko
dmesg | /bin/busybox grep a7m3_d5_channel
```
预期 row1 PATCH_OK，目标 00100000,00000055,00560055,00000000,00000010,00000001。Operation canceled 正常。先不退出 service mode，观察字体颜色（红/蓝/其他），执行 D3 独立读回：
```sh
/sbin/insmod /tmp_network/a7m3_d3_vph_read.ko
dmesg | /bin/busybox grep a7m3_d3_vph_read
```
若有可见画面且 D3 读到 target 或 stock，立即恢复：
```sh
/sbin/insmod /tmp_network/a7m3_d5_r1_off.ko
dmesg | /bin/busybox grep a7m3_d5_channel
/sbin/insmod /tmp_network/a7m3_d3_vph_read.ko
dmesg | /bin/busybox grep a7m3_d3_vph_read
```
需 RESTORE_OK 且最后 D3 stock。有红色则不必做 row2。若出现任何错误/未知状态或黑屏则停止，不做后续组。
## 3. 可选：若 row1 不是红色
已确认 row1 恢复 stock 才操作。回平台 > 传入 row2 on/off，同样 pull 回上位机校验 SHA256。
```text
push a7m3_d5_r2_on.ko /tmp_network/a7m3_d5_r2_on.ko
push a7m3_d5_r2_off.ko /tmp_network/a7m3_d5_r2_off.ko
pull /tmp_network/a7m3_d5_r2_on.ko r2on_verify.ko
pull /tmp_network/a7m3_d5_r2_off.ko r2off_verify.ko
```
校验两份，输入 shell，实际屏幕点亮且 D3 stock 才执行。
```sh
/sbin/insmod /tmp_network/a7m3_d5_r2_on.ko
dmesg | /bin/busybox grep a7m3_d5_channel
/sbin/insmod /tmp_network/a7m3_d3_vph_read.ko
dmesg | /bin/busybox grep a7m3_d3_vph_read
```
预期 row2 PATCH_OK，目标 00100000,00000000,00100000,00550056,00000055,00000001。观察颜色并在仍有正常可见画面、D3 target/stock的情况下恢复：
```sh
/sbin/insmod /tmp_network/a7m3_d5_r2_off.ko
dmesg | /bin/busybox grep a7m3_d5_channel
/sbin/insmod /tmp_network/a7m3_d3_vph_read.ko
dmesg | /bin/busybox grep a7m3_d3_vph_read
```
## 4. 正常拍摄状态交接只读预检（所有矩阵已经恢复原厂后）
此测试只写 tmpfs 日志，不读取 MMIO，不加载模块。确认 sleep 可用（`/bin/busybox sleep 1`），然后在 Linux 输入：
```sh
(trap '' HUP; echo START; cat /proc/uptime; /bin/busybox sleep 25; echo END; cat /proc/uptime) </dev/null >/tmp_network/d5_handoff.txt 2>&1 &
```
马上 Ctrl+C，平台 exit，正常状态停留至少 30 秒，不重启。再进入 serviceshell -> shell：
```sh
cat /tmp_network/d5_handoff.txt
cat /proc/uptime
```
若 START/END 都存在、uptime 跨 exit，证明一次非交互任务可在正常模式延续。若仅 START 或文件不在，保留结果，不重试强制常驻。此预检并非定时写入实验。

## 后续：D5 row1 结果及 D6 正常模式只读预检
row1 已确认写入，用户观察低亮度白字，疑似 EVF 切换后恢复；OFF already。row2 仍需执行第3节的对照。后台 tmpfs 标记 START/END 均存在，当前可以验证正常模式下硬件读路径；不能据此直接安排自动 MMIO 写入。

D6 仅在 D5 row2 已恢复原厂、D3 stock MATCH、摄像机空闲的条件下测试。仍使用原 D3 文件，不改动模块。不重启，使用原厂正常 LCD-only 设置，确保省电/自动关屏不会在短时间内触发，且离开 service 后直接使 LCD 持续点亮，在约25秒后的测试时刻不进行切换、按快门、重连 USB。若无法确保物理画面持续可见，跳过 D6。MMIO 即使只读也可能因电源/时钟关闭而异常。
```sh
(trap '' HUP; echo D6_START; cat /proc/uptime; /bin/busybox sleep 25; echo D6_READ; cat /proc/uptime; /sbin/insmod /tmp_network/a7m3_d3_vph_read.ko; echo D6_END; cat /proc/uptime) </dev/null >/tmp_network/d6_normal_read.txt 2>&1 &
```
立即 Ctrl+C -> exit。保持实际可见的 LCD 画面至至少40秒，期间不切换。随后进入 serviceshell -> shell：
```sh
cat /tmp_network/d6_normal_read.txt
dmesg | /bin/busybox grep a7m3_d3_vph_read
cat /proc/uptime
```
D6_READ 与 D6_END 用于确定位于退出与重新进入之间的采样；如果不能确认当时已经正常模式，不能作为正常模式证据。如果探针错误或卡死，不重复执行。D6 不作寄存器写入，也不需要还原模块。
