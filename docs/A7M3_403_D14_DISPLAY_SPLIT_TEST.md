# D14 精简：原厂状态 LCD/EVF 识别先行
D13 已覆盖约10分钟拍摄和 30s 暗场，不重复。用户要求全屏红仅 LCD，EVF 正常。目前共享矩阵不能独立，先测试已有 D1b RAM 只读探针，绝不靠猜测改写未知硬件。此轮不需要 D12 红屏，避免 EVF 难以观察。

## 文件
Mac work/a7m3-403/d1b_panel_probe/a7m3_d1b_panel.ko（3880 bytes）复制到 C:\A7M3。正常关机重启确保原厂色彩。PowerShell：
```powershell
cd C:\A7M3
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
平台 >：
```
push a7m3_d1b_panel.ko /tmp_network/a7m3_d1b_panel.ko
shell
```
BusyBox：
```sh
/sbin/insmod /tmp_network/a7m3_d1b_panel.ko
dmesg | /bin/busybox grep a7m3_d1b_panel
```
应 MATCH；Operation canceled 正常。其他结果停止。
 
## 正常 LCD / EVF 采样
以下任务仅一次 RAM 读取，无 MMIO。执行后 Ctrl+C → exit，立即回普通拍摄界面，通过原厂 Finder/Monitor 手动选择 LCD（或保持眼传感器未遮挡），确认实际 LCD 亮，保持至少40秒。25秒后采样。
```sh
(trap '' HUP; echo LCD_START; /bin/busybox sleep 25; /sbin/insmod /tmp_network/a7m3_d1b_panel.ko; echo LCD_END) </dev/null >/tmp_network/d14_lcd.txt 2>&1 &
```
重新进入 serviceshell → shell：
```sh
cat /tmp_network/d14_lcd.txt
dmesg | /bin/busybox grep a7m3_d1b_panel
```
再次在 BusyBox 执行：
```sh
(trap '' HUP; echo EVF_START; /bin/busybox sleep 25; /sbin/insmod /tmp_network/a7m3_d1b_panel.ko; echo EVF_END) </dev/null >/tmp_network/d14_evf.txt 2>&1 &
```
Ctrl+C → exit，立即保持原厂 EVF 实际亮，LCD 不亮，持续40秒。重新连接 serviceshell → shell：
```sh
cat /tmp_network/d14_evf.txt
dmesg | /bin/busybox grep a7m3_d1b_panel
```
报告两组读数及实际 lit panel。若手动选择无法确认，注明；不将申请状态当作物理面板已激活证明。两组相同则停止用这几个字段作为判定，继续追 VDF 内部状态。只读不需 OFF。

## D14 剩余红屏功能
后续另一次启动 D12 按 D12 手册（不叠加其他实验），在实际 LCD 屏幕变红时执行放大对焦、退出放大；等待原厂自动休眠，唤醒后观察两次。测试完成按 D12 手册在实际有可见画面时读回、OFF、正常关机重启。无需重复 D13 拍摄。EVF 独立尚未实现，勿用红屏 EVF 强行测试。

## LCD/EVF 采样结果（2026-12-26）
已通过：正常 LCD 在 149.617400 时 request=01、gate_cfg=01,01,00；正常 EVF 在 256.308464 时 request=02、gate_cfg=01,01,01。两个定时任务均完成。selector 与面板 mode 字段不变。当前只读，不需 OFF；可以正常退出并关机。无需重复这两组测试。两个字段是请求/配置而非物理面板电源状态，下一阶段静态追踪原厂切换和矩阵重载顺序，EVF/未知状态必须保留原厂矩阵，暂不发放新的写入模块。
