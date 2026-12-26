# D13 — D12 天文红屏实拍隔离验证（A7M3 4.03）

D12 拍摄界面、MENU、回放、返回拍摄及 EVF 切换实机通过，亮度够用，字体略有断续感。先保留原方案，检验红屏是否影响 RAW。使用已经验证的 D12 三个模块和原厂 D3，无需新模块，不叠加 R4（14bit B门）、S3（DFENR）等试验。本次只验证该独立补丁与指定曝光条件，暂不做持久化。

## 1. 设置
正常关机重启，确保 D11/D12 等全部 RAM 修改已清空，显示恢复。电池足够、存储卡空间足够，无 HDMI，三脚架固定。
- M 档、固定 ISO（建议 1600，亦可选常用 ISO 800，全部组一致）、固定光圈、手动对焦、单张拍摄、固定 WB。
- 无压缩 RAW；若希望同步检查 JPEG，全程使用无压缩 RAW+JPEG，固定创意风格和相同 JPEG 质量，勿中途切换。
- 关闭长曝光降噪、自动 ISO、DRO、静音拍摄，固定电子前帘设置。勿改变取景画面或手动曝光。
- Flat：稳定、均匀、漫射光照明的墙或白纸，避免灯光闪烁和屏幕光投射到场景；快门可选 1 秒，调光到中等曝光无任何通道过曝。测试三组均不改变光源、快门、光圈、ISO、取景。
- Dark：镜头盖完全遮光，避免漏光；30 秒，其它设置不变。注意机身温度和拍摄间隔，三组尽量连续且相近。勿在 Service Mode 或传输文件时拍摄。

## 2. A 原厂组
正常拍 4 张 flat 和 4 张 30s dark，原始文件名不要修改，按相机顺序记录。等待写卡完成。

## 3. B 红屏组
进入 service mode，按 D12 手册上传已校验的 ON/OFF/read/D3 模块。
```powershell
cd C:\A7M3
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
平台 >（重启后 tmpfs 已空，重新上传）：
```
push a7m3_d12_red_on.ko /tmp_network/a7m3_d12_red_on.ko
push a7m3_d12_red_off.ko /tmp_network/a7m3_d12_red_off.ko
push a7m3_d12_native_read.ko /tmp_network/a7m3_d12_native_read.ko
push a7m3_d3_vph_read.ko /tmp_network/a7m3_d3_vph_read.ko
shell
```
按 D12 手册校验原始文件/回读 SHA。确认四文件存在、tmpfs，面板可见且相机空闲：
```sh
ls -l /tmp_network/a7m3_d12_red_on.ko /tmp_network/a7m3_d12_red_off.ko /tmp_network/a7m3_d12_native_read.ko /tmp_network/a7m3_d3_vph_read.ko
/sbin/insmod /tmp_network/a7m3_d3_vph_read.ko
dmesg | /bin/busybox grep a7m3_d3_vph_read
```
仅 MATCH 原厂矩阵才继续：
```sh
/sbin/insmod /tmp_network/a7m3_d12_red_on.ko
dmesg | /bin/busybox grep a7m3_d12_red
```
必须 PATCH_OK；Operation canceled 为主动退出。Ctrl+C → exit，确认红屏实际出现。正常拍 4 张 flat 和 4 张 30s dark，中途检查红屏和写卡正常。出现崩溃、卡死、异常提示或意外图像表现则停止，待写卡结束后恢复/正常关机。完成后待写卡结束，重新进入 serviceshell → shell，面板确实点亮且空闲时：
```sh
/sbin/insmod /tmp_network/a7m3_d12_native_read.ko
dmesg | /bin/busybox grep a7m3_d12_native_read
/sbin/insmod /tmp_network/a7m3_d12_red_off.ko
dmesg | /bin/busybox grep a7m3_d12_red
```
目标读回 00360000,000000b7,00100000,00130000,00000010,00000001；OFF RESTORE_OK。Ctrl+C → exit，正常关机再开机，确认原色。

## 4. A2 恢复组
同样拍 4 张 flat、4 张 30s dark，所有参数和光源同 A/B。不要叠加其他补丁或改变相机设置。

## 5. 文件放置
将全部原始 ARW（若选择 RAW+JPEG，保留对应 JPEG）放在 Mac 的 Codex/a7m3 test/D13 下，按下列目录分类：
```
D13/
  A_stock/flat/
  A_stock/dark/
  B_red/flat/
  B_red/dark/
  A2_restored/flat/
  A2_restored/dark/
```
每个底层目录 4 ARW，共 24 张。记录 ISO、实际 flat 曝光时间、是否拍 JPEG、光源是否改变、异常现象、红屏是否全程保持与 ON/read/OFF 日志。无需用户自己分析 RAW。独立曝光的光子噪声、读出噪声和温度会导致不同像素值，不能以文件哈希是否一致判断是否受红屏影响。
