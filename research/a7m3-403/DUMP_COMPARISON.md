# A7M3 4.03 实机 Dump 验证（2026-12-25）

## 验证
- 19 个 Flash 文件，3,315,531,776 bytes；全部与 Windows 源端 SHA256 一致。
- 另有 bootrom 24,576 bytes，已计算本地 SHA256（没有源端哈希，不能独立验证传输）。
- 历史完整逻辑 Flash 与分区切片对照：16 个实际分区尺寸均匹配；15 个分区的 SHA256 与完整 Flash 切片相同。仅 nflasha2 设置区不同（16,112 字节、34 个 512-byte 扇区）。可能是两次读取之间的运行时变化；未证明原因，保留两个副本。
- BootROM、完整 Flash、设置、证书、校准等原始 dump 不放入仓库。完整逻辑备份并不等同已验证的救砖镜像。

## 核心结果
实机 nflasha3 的 FAT12 中 av-cam.bin 为 18,449,784 bytes，SHA256：
`e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7`。

4.03 专用离线清单及负面测试已有通过记录；不代表运行时验证或加载许可。
nflasha3 共 13 个常规文件，11 个相同。initrd.img 同长度、4512 字节差异；vmlinux.bin 同长度、371 字节差异。

## 运行时阻塞点
用户实机 /tmp 与 /etc 均挂载 nflasha10（Flash），不能将它们作为 RAM staging。已见 /tmp_network 是 tmpfs（1 MiB），但需重新查询可用空间、挂载 flags 与权限；/tmp_bt 未见于当时列表。必须确认 RAM 路径和正常拍摄状态之间的无重启会话交接。
下一步只读采集 /proc/iomem、/proc/modules、目标内核符号、CPU 与挂载状态；不能盲目把 RTOS VA 当作物理地址读取或写入。未完成 RTOS 暂停与缓存一致性验证前，不生成相机可加载的写入模块。
