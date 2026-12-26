# A7M3 4.03 D3 VPH 显示输出寄存器只读验证
2026-12-26。D2 源矩阵覆盖/读回通过，退出至正常模式后源恢复原厂，菜单/拍摄界面/EVF均没有变红；回放未测。本次不再改原厂矩阵源。

仅对该台已验证的 4.03。D3 不是红屏补丁，不写 VPH、不写校准数据或 Flash。只读确切原厂 RMW 指令中的六个寄存器；Linux 映射使用从原厂驱动和内核导出验证的标准设备映射 ABI。相较 RAM 读取，MMIO 访问有额外风险：未知时钟/电源状态下可能总线阻塞或异步异常，即使有同步异常处理也不能完全避免。**只有相机在 service mode 下 LCD 或 EVF 实际正在显示画面（不是黑屏），相机空闲且没有写卡，才测试一次；否则停止。** 不要改变系统 USB 驱动，不要强制打开面板。电池充足。若异常，不重复执行，不强制解绑；正常关机重启时先确保没有写卡。

Mac: `~/Documents/Codex/2026-12-25/new-chat/work/a7m3-403/d3_vph_read/a7m3_d3_vph_read.ko`，4460 bytes，SHA256 18bae4391c64a218f876d464053e1d5c8a6952c3a8d1c7fad91981d50843d82c。

复制到 C:\A7M3，PowerShell：
```powershell
cd C:\A7M3
Get-FileHash .\a7m3_d3_vph_read.ko -Algorithm SHA256
```
相机 Linux shell 首先验证导出：
```sh
/bin/busybox grep -E ' (__arm_ioremap|__iounmap|probe_kernel_read|printk)$' /proc/kallsyms
cat /proc/mounts | /bin/busybox grep tmp_network
```
预期 __arm_ioremap 60117ea4，__iounmap 60117cc0，probe_kernel_read 60180538，printk 603cce74；tmp_network 必须 tmpfs。任何不符则停止。
Ctrl+C 返回平台 shell，输入：
```text
push a7m3_d3_vph_read.ko /tmp_network/a7m3_d3_vph_read.ko
pull /tmp_network/a7m3_d3_vph_read.ko d3_verify.ko
```
另开 PowerShell 校验回读哈希：
```powershell
Get-FileHash C:\A7M3\d3_verify.ko -Algorithm SHA256
```
匹配才进入平台 shell 输入 shell。确认实际当前至少一个显示设备有可见画面，执行一次：
```sh
/sbin/insmod /tmp_network/a7m3_d3_vph_read.ko
dmesg | /bin/busybox grep a7m3_d3_vph_read
```
预期 BEGIN 后 MATCH regs=... en=... ccm=...。Operation canceled 正常，模块主动退出。REFUSED、MAP_FAIL、BAD_BUS_OR_ZERO、UNSTABLE、MMIO_READ_FAULT、设备异常时停止。不要重复加载。无需恢复模块；不改变显示，不进行 D2 或其他写入实验。记录当时实际有画面的 LCD/EVF。任何 MATCH 仅代表两次稳定读取，不证明寄存器通道顺序或硬件显示路径已确认。
