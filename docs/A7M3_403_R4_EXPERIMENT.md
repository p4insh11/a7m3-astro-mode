# A7M3 4.03 R4 实验性 14bit BULB RAM 模块
2026-12-25，机主选择实验实现路线。不是稳定发布，不是刷机包。R2 R3 已实机通过；RTOS 独立处理器停止及缓存一致性尚未证实，完整 Flash/BootROM 尚未验证恢复。存在相机挂起、异常拍摄与不可预期风险。无直接 Flash IO，但系统日志可能持久化。仅目标 4.03、单独 14bit，禁止 A7R3 套用、force、空间滤波混入。

## 产物
- a7m3_bulb14_on.ko (4068 bytes), SHA256 8b159d5d893492adb3ebe0341d1b662baad245a58eaeef9c19b2f9b2c221a1cf
- a7m3_bulb14_off.ko (4084 bytes), SHA256 53e05fe9f3fab489bcd1557ce6f3298f2084edf8aae19ddcfd802780064a2ac3
- 生成目录：work/a7m3-403/r4_bulb14/，源文件 tools/r4_bulb14/。相机原厂签名仅由本地镜像导出。
- 两模块都自拒绝 -125，不驻留，patch 状态由 96 字节签名判定。OFF 仅接受 exact patched 或 exact stock，未知状态拒绝。
- 依据 R4 风险分析，ON 按 offset [90,88,94,22,12,0] 顺序写入，OFF 反序。每次对齐 STRH，异常表格式比对原厂 scsi_mod.ko，DSB，最后 Linux 数据缓存 clean + ICIALLUIS 及 on_each_cpu 本地 I-cache invalidate。这里仍不是 RTOS 相互同步的证明。精确确认部分序列才尝试回退；不在未知签名下强写。
- 离线完成 7 个中间状态双向回退模拟、SHA、ELF REL/ARM、0x13c module struct、stock kmod 重定位类型、导出符号及 STRH 反汇编检查。异常表在本机内核实际处理写异常尚未验证。

## 第一次实验
0. 先确认 4.03 且相机空闲，M、机械快门、单张、未压缩 RAW、ISO100、LENR OFF、静音 OFF。备份已完成，使用无重要数据的卡；禁止在曝光或写卡时执行模块。
1. 将 ON/OFF 两文件复制到 PC，核对 SHA。Linux shell 确认 /tmp_network 仍为 tmpfs 且新目标文件不存在；Ctrl+C 返回平台 shell >（若退出到 PowerShell，正常重新进入并重查 tmpfs）。
2. 平台 shell：
```
push a7m3_bulb14_off.ko /tmp_network/a7m3_bulb14_off.ko
push a7m3_bulb14_on.ko /tmp_network/a7m3_bulb14_on.ko
pull /tmp_network/a7m3_bulb14_off.ko off_verify.ko
pull /tmp_network/a7m3_bulb14_on.ko on_verify.ko
```
3. 在另一个 PowerShell 运行 Get-FileHash .\off_verify.ko,.\on_verify.ko -Algorithm SHA256。与以上哈希逐一相同才继续。
4. 输入 shell，确认 /tmp_network 仍 tmpfs、相机空闲。执行 ON：
```sh
/sbin/insmod /tmp_network/a7m3_bulb14_on.ko
dmesg | /bin/busybox grep a7m3_bulb14
```
Operation canceled 是预期，以最新日志 PATCH_OK changed 96-byte verified 为准。REFUSED/FAILED/CRITICAL/无日志一律停止且保留日志，不继续拍摄，不强制加载。CRITICAL 不重复写；正常关机若可行、等待活动结束，再冷启动并验证 stock（恢复未证实，不保证可恢复）。
5. PATCH_OK 后退出服务 Shell，正常拔 USB，不关闭电源。确认 UI、快门正常。先拍 ISO100 未压缩 RAW 普通 30s 与实际约31s BULB 各一张，成功再扩为各8张暗场；出现异常停止。不要开启 LENR、不要长曝 120/300s，先做短 B 门。
6. 在相机空闲时重新接 USB，正常进入 service shell，确认原 session RAM 文件仍在，执行：
```sh
/sbin/insmod /tmp_network/a7m3_bulb14_off.ko
dmesg | /bin/busybox grep a7m3_bulb14
```
最新日志 RESTORE_OK changed 96-byte verified 表示 Linux readback 恢复；already 表示本次启动内存已原厂，不能证明拍摄期曾启用。需要独立 stock B 门对照或完全关机后原厂 probe。若异常终止不可假定恢复；不强制写。用户拍摄 ARW 本地交给分析工具。
