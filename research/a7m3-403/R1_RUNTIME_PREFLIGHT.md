# R1 实机预检与只读探针（2026-12-25）

实机 ARM-CXD900X0，ARMv7 CPU part 0xc05，Linux 可见 4 CPU。/proc/iomem：物理 RAM 00000000-3fffffff、80000000-8fffffff；内核 text 00108000-00495023。/proc/modules 显示 dmm/upm 等原厂模块存在。/tmp 与 /etc 仍为 nflasha10；/tmp_network 为 tmpfs, size=1024k；/tmp_bt 存在但未挂载 tmpfs。BusyBox 无 df applet，空间尚未确认。不能将 /tmp 或 /tmp_bt 当 RAM 使用。

实机 kallsyms 与 4.03 stock vmlinux.bin 交叉验证（原始二进制加载基址候选 0x60108000；使用导出项 [symbol value, name pointer] 精确匹配而非仅 strings）：
| 符号 | 实机 VA | 导出项文件偏移 |
|---|---|---|
| on_each_cpu | 0x60113350 | 0x375f60 |
| kallsyms_lookup_name | 0x601664f4 | 0x3795d0 |
| stop_machine | 0x6017353c | 0x37a038 |
| probe_kernel_read | 0x60180538 | 0x379b60 |
printk 离线导出项 0x3766a0，对应地址 0x603cce74，仍需核对 live。
原厂 upm.ko: ARM EABI5、this_module 0x13c，init/cleanup R_ARM_ABS32 relocation offset 0xbc/0x134，无 __versions section。不是外部模块加载权限证明。

## R2 探针
tools/r1_probe/build.py 从 SHA256 确认过的原厂 av-cam 生成 expected.h（工作目录内），编译 a7m3_r1_probe.ko。只调用 probe_kernel_read 在固定候选 RTOS VA 0x6391c292 读取 96 字节并比较，不写目标地址，不读物理地址、不调用 stop_machine。三种结果 STOCK_MATCH / READ_FAILED / MISMATCH 后一律 init_module 返回 -125，设计为模块加载失败自动卸载。实际模块行为待验证。
已通过 ARM ELF REL、原厂同款 this_module 布局、vermagic、未定义符号仅 printk/probe_kernel_read，重定位仅 R_ARM_ABS32/R_ARM_CALL，反汇编核对。初次 ARMv7 编译发现 MOVW/MOVT 与 PREL31 重定位，改用 ARMv5TE 指令子集并剥离 unwind section 后通过检查。
生成 2160 bytes，SHA256 0a301851c45b91c8df6092dde0c16a079699ffaebf1135ecabb80656b394d787。
状态 OFFLINE_BUILD_ONLY：尚未确认 shell uid/capability、模块加载开关、RAM 空间、printk live 地址。尚未加载。即使只读探针，模块加载和 printk 也存在异常风险，不能保证日志守护进程不写 Flash；不进行直接 Flash 写入。

## 补充实机预检
/proc/self/status：Uid/Gid 均 0，CapEff 全置位；modules_disabled=0；tainted=1（已有原厂 proprietary 模块）。/sbin/insmod 与 /sbin/rmmod 均链接 BusyBox；/tmp_network 是 root 拥有的 1777 目录，df、stat applet 不存在。printk live 0x603cce74、probe_kernel_read live 0x60180538 与离线导出项一致。剩余：实际 RAM push 后回读哈希、加载策略及探针结果；暂存新文件仅限已经重新确认为 tmpfs 的 /tmp_network。模块加载不允许 -f。最初测试模块无持久化而通过 -125 自拒绝加载，错误提示需与 dmesg 成对核验。未测试运行时补丁。

## R2 实机成功（2026-12-25）
用户在原厂 4.03 Service Shell 执行 /sbin/insmod /tmp_network/a7m3_r1_probe.ko，返回：
```
[  665.079475] a7m3_r1_probe: STOCK_MATCH 96 bytes at 6391c292; no patch
insmod: can't insert '/tmp_network/a7m3_r1_probe.ko': Operation canceled
```
dmesg 独立查询重复确认同一日志。符合 -125 自拒绝设计。实机外部模块执行、probe_kernel_read 调用和 96 字节 stock 签名匹配 **PASS**。没有代码补丁；尚未复查 /proc/modules 是否不存在探针模块、未提供回读哈希输出、未验证会话退出至正常拍摄时 RAM 是否保存。此结果不证明 RTOS 可安全暂停、跨核缓存一致、LENR 语义或实际 14bit 读出。
下一阶段先利用既有 tmpfs 探针作为易失标记，记录 uptime、模块清单及探针文件存在性，从 Service Shell 正常退出并验证拍摄后重新进入比较 uptime 与文件。不得使用假设的 RTOS 暂停或写入指令。

## R2 会话交接
退出/重新进入后 uptime: 1554.75 -> 1696.88 秒（+142.13 秒）；/tmp_network/a7m3_r1_probe.ko 长度均为 2160 bytes、时间戳不变。退出前 /proc/modules grep 无探针模块，证实自拒绝完成。RAM 会话跨 USB 服务模式交接保持 PASS；用户尚未单独报告菜单/拍照结果。
## R3 Linux 同步干跑
编译 tools/r1_probe/sync_probe.c（build.py --sync），固定 96-byte no-fault 读签名在 stop_machine 回调内检查，随后 on_each_cpu 获取本 Linux CPU 的 MPIDR 低位标记，不触碰 RTOS 指令，不执行缓存刷新；退出始终 -125。ABI/未解析符号/重定位与反汇编离线核验通过。文件 2708 bytes，SHA256 136b73455cc20acb6bc935323c6ee44f15cbb3fb3e82196af37dbca071960361。期望 STOP_STOCK_MATCH Linux CPU mask=f；仍不代表独立 RTOS 处理器参与停止或缓存操作。未在实机执行。

## R3 实机成功（2026-12-25）
用户返回 log：
```
[ 1208.145347] a7m3_sync_probe: STOP_STOCK_MATCH Linux CPU mask=f; no patch, no RTOS pause proof
insmod: can't insert '/tmp_network/a7m3_sync_probe.ko': Operation canceled
```
stop_machine 中 probe_kernel_read 匹配；on_each_cpu 观察 MPIDR 低位 0..3，Linux CPU 同步干跑 PASS。模块 -125 自拒绝；没有目标内存写入。此次 uptime log 小于上一会话 1696.88 秒，但本来允许不同测试启动周期，不能将两个会话视为同一 boot。
