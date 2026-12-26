# D11 — A7M3 4.03 原厂显示加载标记

D10 已确认矩阵源在正常模式回放前后被原厂恢复，且没有红色。D11 是更小的原厂调用路径实验：将原厂显示输出函数的一条 Thumb16 取系数指令替换成固定值 128，仅影响最后一个矩阵系数。如果实际调用此函数，原厂硬件值 0x200 将变为 0x080。并非完整红屏。此实验涉及 RAM 中执行代码，Linux stop_machine 不证明 RTOS 停机与 I-cache 一致，可能失效或挂起；仅适用本机 4.03，空闲且电池充足。不要拍摄、写卡、接 HDMI 或同时使用其他补丁。禁止持久化写入。出现异常或 STOP/REFUSED 不反复执行。

## 文件
Mac:
- work/a7m3-403/d11_ccm_marker/a7m3_d11_marker_on.ko, 3844 bytes, SHA256 cb43e0bb224229bc672baa74ee6067c102fff10c890682e8ddcc03e52b5957a4
- work/a7m3-403/d11_ccm_marker/a7m3_d11_marker_off.ko, 3860 bytes, SHA256 8fca5226ec0a9369e132d44feb308434da32b0f9e9d35daa2ebf51553b68b5cb
- work/a7m3-403/d11_marker_read/a7m3_d11_marker_read.ko, 4492 bytes, SHA256 cd116c623bdc8235991493c04b49215081aee0be79000115c076718f1ec9fd13
- work/a7m3-403/d3_vph_read/a7m3_d3_vph_read.ko (已有), SHA256 18bae4391c64a218f876d464053e1d5c8a6952c3a8d1c7fad91981d50843d82c

D10 已 OFF 后正常重启相机，确保正常显示。文件复制到 Windows C:\A7M3，用 Get-FileHash 核对各文件。
```powershell
cd C:\A7M3
Get-FileHash .\a7m3_d11_marker_on.ko, .\a7m3_d11_marker_off.ko, .\a7m3_d11_marker_read.ko, .\a7m3_d3_vph_read.ko -Algorithm SHA256
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
平台 >:
```
push a7m3_d11_marker_on.ko /tmp_network/a7m3_d11_marker_on.ko
push a7m3_d11_marker_off.ko /tmp_network/a7m3_d11_marker_off.ko
push a7m3_d11_marker_read.ko /tmp_network/a7m3_d11_marker_read.ko
push a7m3_d3_vph_read.ko /tmp_network/a7m3_d3_vph_read.ko
pull /tmp_network/a7m3_d11_marker_on.ko verify_d11_on.ko
pull /tmp_network/a7m3_d11_marker_off.ko verify_d11_off.ko
pull /tmp_network/a7m3_d11_marker_read.ko verify_d11_read.ko
pull /tmp_network/a7m3_d3_vph_read.ko verify_d3.ko
```
另开 PowerShell，对回读文件核对上述 SHA。平台 > 输入 shell。确认 tmpfs 与模块齐备：
```sh
cat /proc/mounts | /bin/busybox grep tmp_network
ls -l /tmp_network/a7m3_d11_marker_on.ko /tmp_network/a7m3_d11_marker_off.ko /tmp_network/a7m3_d11_marker_read.ko /tmp_network/a7m3_d3_vph_read.ko
```
实际 LCD 或 EVF 有可见画面、相机空闲才读 D3：
```sh
/sbin/insmod /tmp_network/a7m3_d3_vph_read.ko
dmesg | /bin/busybox grep a7m3_d3_vph_read
```
必须 MATCH 原厂 02000000,00000000,02000000,00000000,00000200,00000001。否则停止。

## 启动
```sh
/sbin/insmod /tmp_network/a7m3_d11_marker_on.ko
dmesg | /bin/busybox grep a7m3_d11_marker
```
只有 PATCH_OK 才继续。Operation canceled 是模块主动退出；若异常，不重复执行。Ctrl+C → exit 正常回到拍摄状态，记录拍摄界面颜色、MENU、回放颜色。不是红色实验，只观察是否发生色调变化。若有异常，停止测试并正常关机重启。

## 读取与恢复
重新进入 serviceshell，平台 > 输入 shell。只有实际 LCD 或 EVF 正显示画面且空闲时：
```sh
/sbin/insmod /tmp_network/a7m3_d11_marker_read.ko
dmesg | /bin/busybox grep a7m3_d11_marker_read
```
若原厂加载了 marker，预期 regs=02000000,00000000,02000000,00000000,00000080,00000001。其他值也如实记录，不重复尝试。
```sh
/sbin/insmod /tmp_network/a7m3_d11_marker_off.ko
dmesg | /bin/busybox grep a7m3_d11_marker
```
RESTORE_OK 表示原厂指令已恢复，不保证硬件已经立即恢复。Ctrl+C → exit，正常关机重启，检查原厂显示正常。正常情况下无需再做其他修改。
