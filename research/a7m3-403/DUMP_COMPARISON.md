# A7M3 4.03 实机 Dump 与 4.04 比较（2026-12-25）

## 验证
- 19 个 Flash 文件，3,315,531,776 bytes；全部与 Windows 源端 SHA256 一致。
- 另有 bootrom 24,576 bytes，已计算本地 SHA256（没有源端哈希，不能独立验证传输）。
- 使用官方 4.04 的 partinf.conf 检查完整逻辑 Flash 对应偏移。16 个实际分区尺寸均匹配；15 个分区的 SHA256 与完整 Flash 切片相同。仅 nflasha2 设置区不同（16,112 字节、34 个 512-byte 扇区）。可能是两次读取之间的运行时变化；未证明原因，保留两个副本。
- BootROM、完整 Flash、设置、证书、校准等原始 dump 不放入仓库。完整逻辑备份并不等同已验证的救砖镜像。

## 核心结果
实机 nflasha3 的 FAT12 中 av-cam.bin 为 18,449,784 bytes，SHA256：
`e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7`。
与 4.04 原厂更新包提取的 av-cam.bin **逐字节完全一致**。
因此原先 4.04 的 RTOS 静态候选（VA 0x6391c292、offset 0x356292，六半字、九字节变化）适用于该 4.03 实机镜像的离线分析；4.03 专用清单及负面测试均通过。非运行时地址验证、非加载许可。
nflasha3 共 13 个常规文件，11 个相同。initrd.img 同长度、4512 字节差异；vmlinux.bin 同长度、371 字节差异。

## Linux 层差异
完整遍历两个 ext2 /usr 分区，均含 800 个常规文件，同路径 776 个内容相同、24 个不同。不存在仅一边有的常规文件（不包括目录/符号链接/元数据差异）。
变动文件：
- bin/adjstctl.elf、bin/bsa_server、bin/udtrbody.bin
- kmod/dmm.ko、kmod/osal_uipc.ko、kmod/osal_ulogio.ko
- lib/libInfraBGMMeta.so、lib/libInfraBluetoothCore.so、lib/libInfraBluetoothLowEnergy.so、lib/libInfraCacheMgr.so、lib/libInfraHighlight.so、lib/libInfraMakeScenario.so、lib/libInfraMediaCommon.so、lib/libJiritsu.so、lib/libMWF.so、lib/libObj.so、lib/libSysDef.so、lib/libbsa.so、lib/libmpr.so、lib/libmprctrl.so、lib/libosal_ulogio.so、lib/libsencore.so、lib/libtestcmd.so
- scenario/MPR_SCN_INSTALL_MAP_DEMOMOVIE.so

bin/im.elf、kmod/upm.ko 完全相同；upm.ko 为 ARM EABI5、this_module 0x13c、vermagic 3.0.27_nl-rt106+ SMP preempt mod_unload ARMv7。4.03 内核二进制字符串含 stop_machine、on_each_cpu、probe_kernel_read、kallsyms_lookup_name；字符串不证明运行时导出、访问许可或符号地址。
因为 libObj.so、libmpr.so 已变动，后续用户态偏移不能沿用 4.04；内核也不能宣称完全相同。没有证据证明 4.04 在拍摄质量上退化，亦不能证明完全无变化。

## 运行时阻塞点
用户实机 /tmp 与 /etc 均挂载 nflasha10（Flash），不能将它们作为 RAM staging。已见 /tmp_network 是 tmpfs（1 MiB），但需重新查询可用空间、挂载 flags 与权限；/tmp_bt 未见于当时列表。必须确认 RAM 路径和正常拍摄状态之间的无重启会话交接。
下一步只读采集 /proc/iomem、/proc/modules、目标内核符号、CPU 与挂载状态；不能盲目把 RTOS VA 当作物理地址读取或写入。未完成 RTOS 暂停与缓存一致性验证前，不生成相机可加载的写入模块。
