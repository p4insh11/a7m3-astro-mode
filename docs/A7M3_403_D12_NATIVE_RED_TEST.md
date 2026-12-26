# D12 — A7M3 4.03 原厂加载完整红屏

D11 实机变黄且回放/MENU 切换保持，硬件最后系数精确匹配 0x080，原厂指令恢复通过。D12 在同一原厂函数中替换九条 16 位取系数指令，保持所有分支、栈、调用不变，加载 D7 已验证的低亮度红色矩阵。无直接 MMIO 写入、后台强制刷新、Flash 写入。仍属 RAM 实验，Linux stop_machine 不能证明 RTOS 停机，九次半字写并非整体原子，缓存一致性和图像管线隔离未完全证明。相机仅限本机 4.03，电量充足且闲置，不拍摄、不写卡、不接 HDMI，不与其他补丁同时测试。出现异常立即停止，不重复强制加载。
 
## Windows 文件
从 Mac 项目目录复制到 C:\A7M3:
- work/a7m3-403/d12_native_red/a7m3_d12_red_on.ko (4116 bytes), SHA256 e4e9d39e210cad93d4a258e151b11b4ece0e3ec0830e1606cc6ee9a6b672d30d
- work/a7m3-403/d12_native_red/a7m3_d12_red_off.ko (4132 bytes), SHA256 a62bd5cb999c0bbbbec6a10cff525f921626fbaa2fc1872e5a3ce6919e3ade94
- work/a7m3-403/d12_native_read/a7m3_d12_native_read.ko (4492 bytes), SHA256 61446311db941675336aec42b6648e33c70e50159b0d7d2fb0bc5a4f4c054c51
- work/a7m3-403/d3_vph_read/a7m3_d3_vph_read.ko (已有), SHA256 18bae4391c64a218f876d464053e1d5c8a6952c3a8d1c7fad91981d50843d82c

D11 OFF 已完成，先正常关机再开机确认原色。
```powershell
cd C:\A7M3
Get-FileHash .\a7m3_d12_red_on.ko, .\a7m3_d12_red_off.ko, .\a7m3_d12_native_read.ko, .\a7m3_d3_vph_read.ko -Algorithm SHA256
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
各 SHA 必须匹配。平台 >:
```
push a7m3_d12_red_on.ko /tmp_network/a7m3_d12_red_on.ko
push a7m3_d12_red_off.ko /tmp_network/a7m3_d12_red_off.ko
push a7m3_d12_native_read.ko /tmp_network/a7m3_d12_native_read.ko
push a7m3_d3_vph_read.ko /tmp_network/a7m3_d3_vph_read.ko
pull /tmp_network/a7m3_d12_red_on.ko verify_d12_on.ko
pull /tmp_network/a7m3_d12_red_off.ko verify_d12_off.ko
pull /tmp_network/a7m3_d12_native_read.ko verify_d12_read.ko
pull /tmp_network/a7m3_d3_vph_read.ko verify_d3.ko
```
另开 PowerShell 校验回读文件 SHA 与上述一致。平台输入 shell。
```sh
cat /proc/mounts | /bin/busybox grep tmp_network
ls -l /tmp_network/a7m3_d12_red_on.ko /tmp_network/a7m3_d12_red_off.ko /tmp_network/a7m3_d12_native_read.ko /tmp_network/a7m3_d3_vph_read.ko
```
确认四个模块齐备、tmpfs。仅在 LCD 或 EVF 实际有可见画面且空闲时执行：
```sh
/sbin/insmod /tmp_network/a7m3_d3_vph_read.ko
dmesg | /bin/busybox grep a7m3_d3_vph_read
```
必须 MATCH 原厂 02000000,00000000,02000000,00000000,00000200,00000001。
 
## 启用和观察
```sh
/sbin/insmod /tmp_network/a7m3_d12_red_on.ko
dmesg | /bin/busybox grep a7m3_d12_red
```
必须 PATCH_OK。Operation canceled 是主动退出。若拒绝或异常，不继续。Ctrl+C → exit 返回正常操作，观察拍摄界面、MENU、回放、再次回到拍摄界面的颜色。可观察 LCD/EVF 切换。不实际拍摄，不测试休眠或 HDMI。不要使用延迟任务。
 
## 读回、恢复
重新进入 serviceshell，平台输入 shell。实际显示亮且空闲时执行：
```sh
/sbin/insmod /tmp_network/a7m3_d12_native_read.ko
dmesg | /bin/busybox grep a7m3_d12_native_read
```
目标 regs=00360000,000000b7,00100000,00130000,00000010,00000001 en=1。普通 D3 此时会因修改过的 wrapper 拒绝。
```sh
/sbin/insmod /tmp_network/a7m3_d12_red_off.ko
dmesg | /bin/busybox grep a7m3_d12_red
```
RESTORE_OK 表示恢复原厂指令，不保证当下硬件矩阵已经刷新。Ctrl+C → exit，正常关机重启确认颜色正常。若 OFF 拒绝，勿强制，正常关机重启。反馈各界面颜色、亮度、读回和恢复日志。
