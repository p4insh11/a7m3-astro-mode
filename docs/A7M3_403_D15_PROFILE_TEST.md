# A7M3 4.03 D15 — LCD/EVF 原厂校准表来源（Windows）
只读探针，**不会变红，也不拍照**。目标：识别原厂为两块屏选择的上游校准表，寻找不新增 RTOS 控制流的 LCD-only 实现。不要叠加 D12/其他补丁。相机正常关机重启后，固定普通拍摄界面，电量充足，关闭自动休眠或保持相机可操作。确认固件 4.03。

## 1. 下载和传入
将 Mac 工作目录下 a7m3-astro-mode/tests/d15_profile/a7m3_d15_profile.ko 复制到 Windows 的 C:\A7M3。二进制尚未同步至 GitHub；如需在仓库下载，需明确授权上传。PowerShell：
```powershell
cd C:\A7M3
Get-FileHash .\a7m3_d15_profile.ko -Algorithm SHA256
```
应为 0DCFB0320A2BF2A4ADD2498435F4DFA83C890A5753145C65256AC9E4A5A5C7EE（17372 bytes）。不匹配停止。
```powershell
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
平台 >：
```
push a7m3_d15_profile.ko /tmp_network/a7m3_d15_profile.ko
shell
```
BusyBox /usr/share/app #：
```sh
ls -l /tmp_network/a7m3_d15_profile.ko
/sbin/insmod /tmp_network/a7m3_d15_profile.ko
dmesg | /bin/busybox grep a7m3_d15_profile
```
应有 MATCH / sources 两行，Operation canceled 是探针故意自卸载。SIGNATURE_MISMATCH、READ_FAIL 或 SNAPSHOT_FAIL_OR_UNSTABLE 停止并反馈；不得强行加载。此探针不修改目标 RAM、不访问 MMIO、不调用 RTOS 函数；仅 Linux 内核模块暂时执行读取。

## 2. 一次定时：正常 LCD → EVF → LCD
不用在每次测试之间重新插拔 USB。先在 BusyBox 执行以下整行：
```sh
(trap '' HUP; echo D15_START; cat /proc/uptime; /bin/busybox sleep 30; echo LCD1; cat /proc/uptime; /sbin/insmod /tmp_network/a7m3_d15_profile.ko; /bin/busybox sleep 25; echo EVF; cat /proc/uptime; /sbin/insmod /tmp_network/a7m3_d15_profile.ko; /bin/busybox sleep 25; echo LCD2; cat /proc/uptime; /sbin/insmod /tmp_network/a7m3_d15_profile.ko; echo D15_END) </dev/null >/tmp_network/d15_profile.txt 2>&1 &
```
按 Ctrl+C 退出 BusyBox，到 > 输入 exit 回 PowerShell。执行整行命令时启动手机秒表（注意不是从 exit 开始）：
- 0—40 秒：普通拍摄界面，LCD 实际点亮，EVF 不亮。
- 40—65 秒：切到 EVF，确保 EVF 实际点亮，LCD 不亮，保持至至少 65 秒。
- 65—90 秒：切回 LCD，保持至 90 秒。
- 90 秒后再进入 serviceshell。

若时间来不及或面板没切成功，注明实际情况，不要把不确定状态作为采样有效结果。此轮不需要亮度调整、MENU、回放或拍摄。

## 3. 取回结果
PowerShell：
```powershell
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
平台 > 输入 shell，BusyBox 执行：
```sh
cat /tmp_network/d15_profile.txt
dmesg | /bin/busybox grep a7m3_d15_profile
```
把所有输出复制给我，注明 LCD/EVF/LCD 三次实际点亮情况。无需 OFF；Ctrl+C → exit，正常关机。所有采样均不写目标 RAM 或 MMIO。

## 判据
- request 应为 01→02→01；与 D14 一致。
- 两个 sources 指向的地址、group、table，以及 gate_equal / ccm_equal / matrix_equal 标志用于比较原厂路径。
- equal=1 表示同一时刻字节相等，不能单独证明哪处被执行或源唯一；为 0 可能是后续变更、异步重载或预测不匹配。
- 只有上游矩阵确实分离、源生命周期与写入边界已查明，才考虑下一步 RAM-only 修改；目前不是红屏补丁。
