# A7M3 固件 4.03：D1 红屏及 M1 延时测光只读实机验证
2026-12-26。当前仅验证静态分析的运行时地址及状态；不会改变画面或修复测光。两个探针独立。正常的 Operation canceled 表示模块自行退出，不是失败。没有任何目标 RAM 或 Flash 改写，但运行实验内核模块仍有崩溃风险。仅适用于本机已验证的 4.03 内核；不要在 4.04 或其他机型加载。

## 1. 准备（Mac -> Windows）
项目根目录：`~/Documents/Codex/2026-12-25/new-chat`。将以下文件复制到 Windows 的 C:\A7M3（和原 PMCA exe 同一文件夹）：
- work/a7m3-403/d1_display_probe/a7m3_d1_display.ko（4456 bytes）
- work/a7m3-403/m1_ae_probe/a7m3_m1_ae.ko（4676 bytes）

确保电池充足，完成所有拍摄和写卡，正常关机再开机以清除过去 R4/S3 实验；不要加载任何写入模块。本轮只保留两份探针。

打开 PowerShell：
```powershell
cd C:\A7M3
Get-FileHash .\a7m3_d1_display.ko -Algorithm SHA256
Get-FileHash .\a7m3_m1_ae.ko -Algorithm SHA256
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
期望 SHA256（不区分大小写）：
- D1: 4e3ecb35c15754e46b53cc1885323b8bf9f8895312c0bc3b0a11829960afbd60
- M1: b01cb82ade0a01a5edbde299ee8a62a0a257f9598bcc25f3bd12afb7a17ed3c8

如哈希不符，停止。若设备无法枚举，使用此前已按相机 service mode 安装的驱动；不要强制解绑设备。出现平台 `>` 提示符后输入：
```text
shell
```
出现相机 Linux `/usr/share/app #` 提示符后：
```sh
cat /proc/mounts | /bin/busybox grep tmp_network
cat /proc/uptime
```
必须看到 `none /tmp_network tmpfs ... size=1024k`。不符即停止。**禁止用 /tmp 替代**（其为 Flash）。
按 Ctrl+C 回到平台 `>`，输入（前面不要加 >）：
```text
push a7m3_d1_display.ko /tmp_network/a7m3_d1_display.ko
push a7m3_m1_ae.ko /tmp_network/a7m3_m1_ae.ko
pull /tmp_network/a7m3_d1_display.ko d1_verify.ko
pull /tmp_network/a7m3_m1_ae.ko m1_verify.ko
```
另开一个 PowerShell 窗口，确认回读副本：
```powershell
cd C:\A7M3
Get-FileHash .\d1_verify.ko -Algorithm SHA256
Get-FileHash .\m1_verify.ko -Algorithm SHA256
```
必须各自匹配上面哈希。回到原平台 shell，输入 `shell`，然后：
```sh
ls -l /tmp_network/a7m3_d1_display.ko /tmp_network/a7m3_m1_ae.ko
/sbin/insmod /tmp_network/a7m3_d1_display.ko
dmesg | /bin/busybox grep a7m3_d1_display
/sbin/insmod /tmp_network/a7m3_m1_ae.ko
dmesg | /bin/busybox grep a7m3_m1_ae
cat /proc/uptime
```
D1 正常输出：`MATCH selector=... ready=... default_ready=... ccm=...; source only, no MMIO, no write`。
M1 正常输出：`MATCH exec=... ae_lock=... s1_lock=... smoothing=... s1_override=... smooth_override=... Tv_latched=...; sample only, no write`。
如出现 SIGNATURE_MISMATCH、SIGNATURE_READ_FAIL、SNAPSHOT_FAIL、UNSTABLE 或设备异常，停止该轮，保留完整日志，不重复强制加载。MATCH 后 Operation canceled 正常。模块不驻留，不需要恢复模块。

## 2. D1（首选优先做）
初始只需上面的 D1 MATCH 完整日志，以及相机当前是否显示菜单/实时取景/USB 屏幕、显示器/取景器设置。此阶段不用拍照片。
可选：如果相机可以正常退出服务模式并在同一开机周期继续使用，依次尝试“仅显示器（LCD）”的实时取景、菜单、回放，再尝试仅取景器（EVF）。每次退出 Linux shell Ctrl+C，平台 `exit`，使用相机原厂功能切换状态；再次连接运行 serviceshell、shell、D1 insmod 和 dmesg。记录进入服务模式之前的画面与进入之后实际画面。若服务模式覆盖界面，记录为 USB/服务态，不能推断菜单或实时取景的实际模式。无需尝试绕过服务模式。
同一开机周期文件应仍在 tmpfs；重启后需重新 push 并校验。
目标是确定原厂选择值和矩阵源，不是测试红色效果。后续 D2 才考虑最小可逆红色、低亮度显示实验。

## 3. M1（延时测光）
先返回初始 M1 日志即可。如能开始拍摄，确认具体故障出现在内置间隔拍摄还是外部快门线；是恒定光照突然曝光异常、曝光跟随太慢、首张与后续不一致，还是其他。下面是恒光控制组，不保证复现尚未明确的现象。
- 普通 RAW（不压缩优先，保持全组相同）；固定三脚架，固定光圈、ISO、MF、白平衡、测光模式和曝光补偿。关闭防闪烁、长曝降噪，并使用稳定无频闪光源、静止构图；不拍暗场或星空。确保自动快门短于间隔且不要过曝。
- A 档固定 ISO 和光圈：普通单张每 5 秒拍 12 张；内置间隔 5 秒/12 张，AE 跟踪灵敏度高和低分别一组。
- M 档固定 ISO、光圈、快门：同样 5 秒/12 张作为对照。外部快门线若是实际问题的触发模式，额外同设置一组。
- 每一组拍完并确认写卡结束后才连接 service shell；在 Linux 提示符执行 M1 insmod、dmesg、cat /proc/uptime 上面的命令。记录组名，保留所有日志。不要在拍摄期间重新连接 USB。若相机必须重启，重传探针，记录此组采样为重启后而不是原会话。
- ARW 放 Mac 上已有的 Codex/a7m3 test 目录下，各建子目录 AE_NORMAL、AE_INTVL_HIGH、AE_INTVL_LOW、AE_FIXED_M，可选 AE_EXTERNAL。勿混入已做的 14bit 或吃星数据。

拍后 exec=0 或其他状态可能是拍完后清理后的值，而非曝光中的值；不据此判断 AE 是否被锁定。后续对比 EXIF 快门、ISO、光圈与线性 RAW 亮度，确定故障表现，再决定是否需要逐帧记录。

## 4. 结束
按 Ctrl+C 退出 BusyBox，再输入 exit 退出平台 shell；正常关闭相机（确保不在写卡）。tmpfs 文件在断电重启后消失。此次实验没有持久化修改。不要加载旧的写模块或用 rmmod --force。

## 5. D1b 后续测试（D1 实机结果之后）
LCD/EVF 两轮 D1 都为 selector=0，不能作为 LCD gate。新增 D1b，读取原厂 PNL 请求与模式、矩阵开关源；不读取 MMIO 或写内存。Mac 文件 work/a7m3-403/d1b_panel_probe/a7m3_d1b_panel.ko，3880 bytes，SHA256 d05a73c34d4471a8df6f5cbd59192862be2e3a85829500dd953a3362ebbf8d89。
复制至 C:\A7M3，PowerShell 校验：
```powershell
cd C:\A7M3
Get-FileHash .\a7m3_d1b_panel.ko -Algorithm SHA256
```
当前 Linux shell Ctrl+C 返回平台 >，输入：
```text
push a7m3_d1b_panel.ko /tmp_network/a7m3_d1b_panel.ko
pull /tmp_network/a7m3_d1b_panel.ko d1b_verify.ko
```
在另一 PowerShell 中校验回读副本 SHA256 匹配：
```powershell
Get-FileHash C:\A7M3\d1b_verify.ko -Algorithm SHA256
```
平台输入 shell，然后：
```sh
/sbin/insmod /tmp_network/a7m3_d1b_panel.ko
dmesg | /bin/busybox grep a7m3_d1b_panel
```
先测当前 EVF，随后退出服务模式切回 LCD，再进入服务模式重复。只有 MATCH 后才继续；其他输出停止并反馈。请求字段不等于实际点亮设备，务必报告服务模式中 LCD/EVF 实际显示情况。此次不需要恢复模块。
