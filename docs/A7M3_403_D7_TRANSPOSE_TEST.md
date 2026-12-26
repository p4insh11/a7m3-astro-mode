# A7M3 4.03 D7 — 转置矩阵红屏验证 (2026-12-26)
D4 绿色、D5 row1/row2 低亮白，符合列输出模型：D4 列和 54,199,35，D5 列和分别 101,86,101 和 101,102,85。D7 转置 D4；若列为输出，白色字体将变为 256,16,16。非实测屏幕亮度。色彩通道/输入空间尚未最终证明。

D7 为一次性硬件寄存器试验，不写 RTOS RAM/code，不写 Flash、不常驻。只在实际屏幕点亮、无写卡、空闲、D3 stock MATCH时执行。预备成对恢复模块，任何异常停止，不强制写入。MMIO 可能总线阻塞或显示异常。不要在试验时切换显示设备，不拍摄。

Mac: ~/Documents/Codex/2026-12-25/new-chat/work/a7m3-403/d7_vph_transpose/
- a7m3_d7_red_on.ko 5484 bytes SHA256 33e0fbc1542acd32f79d1252284530f3cdaa526f82be718c6009ac16d5e79105
- a7m3_d7_red_off.ko 5172 bytes SHA256 e6791b4f0ec3b52c54ec10e34938d43a43c0865bfa750f70d9421401e2d28eab

复制到 C:\A7M3，PowerShell：
```powershell
cd C:\A7M3
Get-FileHash .\a7m3_d7_red_*.ko -Algorithm SHA256
```
相机 Linux shell 检查 tmpfs，再 Ctrl+C 返回平台：
```sh
cat /proc/mounts | /bin/busybox grep tmp_network
```
平台 >：
```text
push a7m3_d7_red_on.ko /tmp_network/a7m3_d7_red_on.ko
push a7m3_d7_red_off.ko /tmp_network/a7m3_d7_red_off.ko
pull /tmp_network/a7m3_d7_red_on.ko d7on_verify.ko
pull /tmp_network/a7m3_d7_red_off.ko d7off_verify.ko
```
另一 PowerShell 验证回读副本：
```powershell
Get-FileHash C:\A7M3\d7on_verify.ko -Algorithm SHA256
Get-FileHash C:\A7M3\d7off_verify.ko -Algorithm SHA256
```
匹配才继续。输入 shell，确认实际当前屏幕点亮，并确认原厂：
```sh
/sbin/insmod /tmp_network/a7m3_d3_vph_read.ko
dmesg | /bin/busybox grep a7m3_d3_vph_read
```
最后一条须 stock 02000000,00000000,02000000,00000000,00000200,00000001。执行 ON：
```sh
/sbin/insmod /tmp_network/a7m3_d7_red_on.ko
dmesg | /bin/busybox grep a7m3_d7_red
/sbin/insmod /tmp_network/a7m3_d3_vph_read.ko
dmesg | /bin/busybox grep a7m3_d3_vph_read
```
预期 PATCH_OK changed regs=00360000,000000b7,00100000,00130000,00000010,00000001，并由 D3 独立确认。观察字体实际颜色、亮度，能拍屏幕照片更好（外部手机，非相机拍照）。不要退出或切换显示设备，先观察、后恢复。如果失败或异常、黑屏，停止，不重复，不盲目 MMIO；正常关机重启。若屏幕正常且 D3 为 stock/target，执行：
```sh
/sbin/insmod /tmp_network/a7m3_d7_red_off.ko
dmesg | /bin/busybox grep a7m3_d7_red
/sbin/insmod /tmp_network/a7m3_d3_vph_read.ko
dmesg | /bin/busybox grep a7m3_d3_vph_read
```
预期 RESTORE_OK、D3 stock。其后可按 D5 手册第 D6 节进行正常模式下的延迟只读预检（不是延迟写入）。未确认持续点亮条件则跳过。
