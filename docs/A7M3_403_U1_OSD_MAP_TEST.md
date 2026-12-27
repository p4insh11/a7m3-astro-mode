# Mode 2 U1 — UI 进程映射，只读
固件 4.03；D17/D18 已恢复原厂。不需要任何新 .ko，不需要修改或读取任意物理内存。仅查询 Linux 进程映射，定位实际 UI 进程并记录 libObj、dataflowInfraFramework、libmintx 的加载位置。service 流程如前，从平台 > 输入 shell。
在 BusyBox 下执行整行：
```sh
for p in /proc/[0-9]*/maps; do if /bin/busybox grep -q 'libObj.so' "$p" 2>/dev/null; then echo "$p"; cat "${p%/maps}/comm"; /bin/busybox grep -E 'libObj.so|dataflowInfraFramework.so|libmintx.so|/dev/(grm|dmm|mem)' "$p"; fi; done
```
若没有输出，执行 `/bin/busybox ps`，并回传输出；不需要强行修改进程、暂停进程或使用 /dev/mem。无写入，无需 OFF。用户态映射并不等于 OSD 缓冲区地址；后续需要独立识别。
