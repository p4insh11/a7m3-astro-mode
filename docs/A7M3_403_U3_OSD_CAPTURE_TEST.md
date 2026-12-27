# U3 — OSD 候选缓冲区只读捕获
先核对 PID 163 为 im.elf，并核对以下映射仍然完全一致：0d809000-0d89f000 rw-s 22a80000 ... /dev/stream，17e0c000-17ea2000 rw-s 22b16000 ... /dev/stream。若变化，不执行硬编码地址。只通过已有进程映射 /proc/163/mem 读，禁止 ptrace attach、重新 mmap /dev/stream、直接读未知 /dev/mem 或写入显存。若权限或 PFNMAP 不支持访问，停止并返回日志。先读 4 KiB；成功才进行 150 页完整只读复制。仅目标文件写入 1MiB tmpfs，一次保留一个 614400 字节文件。服务模式可能不显示 LCD，初次捕获验证访问和格式，不将空图误判否定。
```sh
cat /proc/163/comm
/bin/busybox grep -E '^0d809000-0d89f000 |^17e0c000-17ea2000 ' /proc/163/maps
/bin/busybox dd if=/proc/163/mem of=/tmp_network/u3_osd_a.raw bs=4096 skip=55305 count=1
ls -l /tmp_network/u3_osd_a.raw
```
仅明确 4096 bytes 后：
```sh
/bin/busybox dd if=/proc/163/mem of=/tmp_network/u3_osd_a.raw bs=4096 skip=55305 count=150
ls -l /tmp_network/u3_osd_a.raw
```
完整文件应 614400 字节。Ctrl+C 到平台 >，执行 `pull /tmp_network/u3_osd_a.raw u3_osd_a.raw`，复制到 Mac a7m3 test 目录。不要同时捕获 B，等待离线分析。如失败不强制访问；无相机状态写入，无 OFF。
