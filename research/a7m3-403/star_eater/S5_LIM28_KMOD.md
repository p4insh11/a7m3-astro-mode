# S5 Lim28 单字节测试内核模块（A7M3 4.03，离线）

2026-12-31。**状态：源码、构建链、ON/OFF `.ko` 产物与主机离线检查已完成；未连接相机、未加载模块、未执行任何实机写入、未写 Flash、未发布。** 这些模块是后续经审查实验的离线候选，**不是已获准实机加载的工具**：S4 的 CamShadow 写回排除、空闲窗口、跨核/RTOS 同步、恢复路径门槛仍未闭合。Linux 回读只证明 Linux 侧读到的 RAM 字节，不证明 RTOS 采纳，也不证明无写回风险。

## 产物与哈希

构建命令（只读取本机已有 4.03 镜像，纯离线）：

```sh
python3 tools/lim28_kmod/build.py --experimental \
  ../work/a7m3-403/extracted/nflasha3/av-cam.bin /tmp/lim28_kmod_build
cp /tmp/lim28_kmod_build/a7m3_lim28_on.ko /tmp/lim28_kmod_build/a7m3_lim28_off.ko tests/lim28_kmod/
```

| 文件 | 大小 | SHA-256 |
| --- | ---: | --- |
| `tests/lim28_kmod/a7m3_lim28_on.ko` | 3908 B | `443b6b951be68c958e6662c829dbd8b3d9c954fe2947d26079c346f45ec4b7a7` |
| `tests/lim28_kmod/a7m3_lim28_off.ko` | 3924 B | `8b5d4834f62b331f42b2c90ca3e162d7e377fdcf9244b7b518e5fa55856e4ea3` |

`tests/lim28_kmod/SHA256.txt` 记录上述两项；`tests/lim28_kmod/test_lim28_kmod.py` 校验文件大小、SHA256 与记录一致。构建两次（`/tmp/lim28_kmod_build` 与 `/tmp/lim28_kmod_rebuild`）得到相同 SHA256。工具链为 `/opt/homebrew/opt/llvm/bin/clang`（Homebrew clang 23.1.6）、`/opt/homebrew/opt/lld/bin/ld.lld`、`llvm-objcopy`；与 R4 相同，不需要内核头文件，采用 freestanding 目标 `arm-linux-gnueabi`、`-march=armv5te -marm -mfloat-abi=soft`。若其他机器复现：使用同一 LLVM/LLD，传入同一 SHA256 的 `av-cam.bin`，按上面命令构建即可；任何镜像大小或 SHA256 不符均拒绝构建，无覆盖参数。

源码与测试文件：

| 文件 | SHA-256 |
| --- | --- |
| `tools/lim28_kmod/patch.c` | `5fdce961eafd12d4283f21b57604cea6f9d2dfeeb9aeb7ea1a3fed0e13a02a21` |
| `tools/lim28_kmod/store.S` | `14394b93a4b2f5dd42ee01081303ca7f4ccda9e485d236f9c511c833261086fb` |
| `tools/lim28_kmod/build.py` | `bb10e73a440123f38bdd04e48dff3e3246d91565ab7dc2e446e573a46d4534ff` |
| `tools/lim28_kmod/README.md` | `d21beb33a7883b3e22ab873f9cbadc51c8901080acbde95575e50bd9aad5586e` |
| `tests/lim28_kmod/test_lim28_kmod.py` | `127f11685279bfae88b61595380a3a577d5c59530468c3689f5fdac653efc1b3` |
| `tests/lim28_kmod/README.md` | `b968b53ccb40185d806d2b4ff4ad720cae4000659e74b3a97b857c5707c865ed` |

生成文件：`patch_data.h` 由 `build.py` 在输出目录生成（与 R4 相同，源码目录不预置）；`r1_probe/meta.S` 被复制并替换模块名，生成每模块的 meta `.S`；`patch.o`、`store.o`、`meta.o` 均在 `/tmp` 构建目录。`.ko` 仅复制到 `tests/lim28_kmod/`。

## 目标地址依据与守卫窗口

- 镜像：`av-cam.bin`，18,449,784 B，SHA-256 `e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7`（本地 `../work/a7m3-403/extracted/nflasha3/av-cam.bin`，与 S4 记录一致）。平坦基址 `0x635c6000`。
- 源选项窗口：VA `0x64689e00`，文件偏移 `0x010c3e00`，8 字节；目标 Lim28 字节为偏移 +1：VA `0x64689e01`，文件偏移 `0x010c3e01`。镜像中 8 字节全 `00`，目标 stock `0x00`；模块写入 `0x01`。依据 [S4 主机侧补证](S4_HOST_VERIFICATION_CODEX.md) 与 [S4 CamShadow 补证 2](S4_CAMSHADOW_FULL_STATIC_2.md)：源 GOT 槽 `0x6475ae00 → 0x64689e00`；`0x639c99e0` 将源 8 B 复制至副本 `0x64689db7`（字节 +1 = `0x64689db8`），任务 `+0x34` 取副本 +1；`0x639cbd20`/`0x639cbedc` 取低半字节，1 返回零模式。
- 不写副本：副本 `0x64689db7`/`0x64689db8` 会被复制覆盖；模块字面量和写函数只使用 `0x64689e00`/`0x64689e01`，测试确认 `.text`/`.rodata` 中不存在副本地址、独立结构 `0x64689dc6` 或 SHD `0x64689e03` 常量。
- 邻近窗口：8 字节源选项块 `0x64689e00..0x64689e07`（含相邻 LGA 源 +0、SHD 源 +3）。ON 期望整个窗口等于镜像常量全零；OFF 期望整个窗口等于仅 +1 为 `01` 的 patched 常量。`probe_kernel_read` 读失败或窗口任一字节与常量不符即自拒绝、不写。**运行期该 8 字节窗口是否始终全零尚未实测**；若 LGA/SHD 等邻字节在运行时非零，模块会按设计拒绝（fail-closed），需先用 M3 只读探针确认现场窗口。

## 与 R4 的异同

相同（照 `tools/r4_bulb14/` 与 `docs/A7M3_403_R4_EXPERIMENT.md`）：

- ON/OFF 两个独立模块，自拒绝 `return -125`（不驻留，`cleanup_module` 为空）；无文件/设备 IO；未定义符号严格为 `{printk, probe_kernel_read, stop_machine, on_each_cpu}`。
- 自校验：写入前用 `probe_kernel_read` 核对完整期望窗口；已等于目标则 `already` 不写；既非 FROM 也非 TO 则 `REFUSED` 不写；写入后读回校验，不符进入 `FAILED`/临界路径，不在未知状态强写。
- 同一个 guarded 写机制：独立 `store.S` 目标文件 + `.fixup` + `__ex_table`，异常表格式沿用对照 stock `scsi_mod.ko` 的 R4 格式；写异常 fixup `mvn r0,#13` 返回 `-14 (-EFAULT)`。
- 同步与缓存：`stop_machine(run,0,0)`，`on_each_cpu(flush_local,0,1)`；写后 DSB、目标缓存行 `mcr p15,0,a,c7,c10,1`（DCCMVAC clean by MVA）、ICIALLUIS `c7,c1,0`、DSB+ISB；每 CPU `flush_local` 做 ICIALLU `c7,c5,0` 及 DSB+ISB。
- 模块布局：`r1_probe/meta.S` 复制替换名；`.modinfo` 含 `license=GPL`、`depends=`、`vermagic=3.0.27_nl-rt106+ SMP preempt mod_unload ARMv7 `；`.gnu.linkonce.this_module` 大小 `0x13c`，偏移 `0xbc`→`init_module`、`0x134`→`cleanup_module`；移除 `.ARM.exidx`/`.rel.ARM.exidx`/`.ARM.extab`/`.rel.ARM.extab`；重定位类型限于 R4 允许集合 `{R_ARM_ABS32, R_ARM_CALL, R_ARM_JUMP24, R_ARM_V4BX}`。
- 日志前缀 `a7m3_lim28:`，`PATCH_OK` / `RESTORE_OK` / `already` / `REFUSED` / `FAILED` 标记。

不同：

| 项目 | R4（`a7m3_bulb14`） | Lim28（`a7m3_lim28`） |
| --- | --- | --- |
| 目标 | 代码块 VA `0x6391c292` 内 6 个半字，96 B 签名 | 数据源选项窗口 `0x64689e00` 内 1 字节，8 B 签名；目标为奇数地址 `0x64689e01` |
| 写指令 | `guarded_store16`：对齐 `strh r1,[r0]` | `guarded_store8`：单字节 `strb r1,[r0]`（编码 `e5c01000`） |
| 对齐/RMW | 半字写，目标半字对齐 | 字节地址天然字节对齐；`strb` 仅写目标字节，**不做读改写**，不会触碰相邻 LGA +0/SHD +3；不需要半字对齐或未对齐半字写假设 |
| 写序/回退 | ON `[4,3,5,2,1,0]`，OFF 反序；按精确部分前缀逐步回退 | 单字节 `order={0}`，ON/OFF 顺序自逆；保留 `index_for` 反序结构与中间态回退框架，但 `COUNT=1` 无真正部分前缀，写后校验不符直接 `result=4` 临界、不再重写（仅写异常/未变时 `result=3`） |
| 签名常量 | 96 B stock/patched 由 manifest 生成 | 8 B stock（全 `00`）/patched（仅 +1=`01`）由精确镜像生成；`build.py` 校验窗口与源/副本偏移 |
| 日志 | 96-byte verified；`PATCH_CRITICAL` | 8-byte window verified，输出前后目标字节 `target 00->01`；失败标记为 `PATCH_FAILED`/`RESTORE_FAILED`（临界路径带 critical 字样） |
| 产物大小 | ON 4068 B / OFF 4084 B | ON 3908 B / OFF 3924 B |

## 已知风险与阻塞门槛（不得宣称可安全实机写入）

1. **Linux 读回 ≠ RTOS 采纳。** `probe_kernel_read` 读回只证明 Linux 映射读到的字节；RTOS 是否采用、任务 `+0x34`/DFE/HEAD 是否改变、副本复制时点与频率均未实测。源还可能被初始化或请求处理覆盖。
2. **CamShadow 写回未排除。** S4 静态复核显示：在记录长度上界 `0xffff` 下，CamShadow 168 项中 38 项、73 项路径中 39 项、独立 9 项末项 `0xd0040` 仍可能覆盖源/副本/独立结构所在区间；真实记录长度和运行期别名未闭合。若在保存/写卡/曝光时加载，存在被写回或持久化风险。**禁止在曝光、写卡或任何拍摄活动期间加载；当前整体状态仍是离线未授权。**
3. **跨核/RTOS 同步未证。** Linux `stop_machine` 不停止 RTOS 处理器；`on_each_cpu` 只覆盖 Linux 核；DCCMVAC 到 PoC、ICIALLU 等不能证明 RTOS 核看到更新或 RTOS 自身缓存一致；模块也没有 RTOS 静止契约。
4. **运行期窗口未实测。** 8 字节窗口在镜像中全零，但运行时 LGA(+0)、SHD(+3) 等字节可能非零；严格全窗口校验会把此类状态判为 `REFUSED`（安全但不保证可用）。需只读探针先测现场窗口。
5. **仅 RAM，断电恢复。** 不改 Flash/BootROM；正常恢复依赖 OFF 或断电，但“冷启后原厂”与完整恢复能力未证实；相机挂起/异常拍摄/日志可能持久化等风险仍存在。
6. **异常表与模块加载未实机验证。** ARM Linux 3.0.27 模块加载、`__ex_table` 写异常 fixup、目标页映射/可写权限、`probe_kernel_read` 运行行为在本机仅做静态/模拟验证；模块 struct/vermagic 布局沿用 R4，但这两个新 `.ko` 未在相机上加载过。
7. **已离线接入 E25。** 新 ELF 内嵌经复核的两模块。阶段 C 仍受上述实机门槛约束。参见 [E25 离线报告](../E25_DUAL_BACKEND_OFFLINE.md)。

## 离线验证结果

构建：`python3 tools/lim28_kmod/build.py --experimental ...` 成功；脚本内完成镜像 SHA/大小门控、窗口 stock 全零校验、单字节 ON/OFF 有序前缀回退模拟、重定位类型/未定义符号/`.rel__ex_table` 断言，并打印 `ordered prefix rollback: PASS`。两次独立构建 SHA256 完全一致。

测试：`python3 -B -m unittest discover -s tests/lim28_kmod -v`：**16/16 通过**。覆盖：

- SHA256/大小记录与 `SHA256.txt` 一致；构建脚本精确镜像/目标常量门控。
- ELF32 little-endian ARM 头；必需节齐全，`.ARM.exidx/.extab` 已移除；`.modinfo` 的 GPL/depends/4.03 vermagic；`.gnu.linkonce.this_module` 大小 `0x13c`、名称 `a7m3_lim28_on/off`、偏移 `0xbc/0x134` 重定位到 `init_module/cleanup_module`。
- 重定位类型仅允许集合；未定义符号精确为 `printk, probe_kernel_read, stop_machine, on_each_cpu`；全局定义仅 `__this_module, init_module, cleanup_module, guarded_store8`；无文件/设备 IO 符号。
- `.rel__ex_table` 恰为两条 `R_ARM_ABS32`（`.text`、`.fixup`），`__ex_table` 内容指向 `guarded_store8` 的 `strb` 与 `.fixup` 偏移；`.fixup` 字节为 `mvn r0,#13`（-14）后 `bx lr`；`guarded_store8` 恰 3 条指令：`strb r1,[r0]`（`e5c01000`）、`mov r0,#0`、`bx lr`；反汇编无 `strh`。
- 对 `guarded_store8` 的调用恰 2 处且都在 `run`（stop_machine 回调）内；`init_module` 含 `mvn r0,#124`（返回 -125）；`cleanup_module` 仅 `bx lr`。
- `.rodata` 中 `stock`/`patched` 符号各 8 B，字节分别为全零与仅偏移 1=`01`；`.text` 镜像范围字面量只有 `0x64689e00` 与 `0x64689e01`，不存在副本 `0x64689db7/db8`、`0x64689dc6`、`0x64689e03` 常量。
- ON 模块前两次 `compare` 参数解析为 `patched, stock`；OFF 为 `stock, patched`；日志串 ON 只有 `PATCH_*`、OFF 只有 `RESTORE_*`，均含 `already`/`changed`。
- 源码接口/IO 守卫：仅 5 个 extern（含 `guarded_store8`），无文件/设备 IO 调用，`return -125`，`stop_machine`/`on_each_cpu`/DSB/D-cache/I-cache 维护存在，`cleanup_module` 为空；`store.S` 为单 `strb` + `.fixup` + `__ex_table` 且无 `ldrb`/`strh` RMW。
- 主机状态机模拟：ON `00→01` 仅写偏移 1，OFF `01→00` 恢复且逐字节回到原 stock；`already` 零写零缓存操作；未知窗口/邻字节变化/探测失败一字节也不写并 `REFUSED`；写异常只尝试一次并 `FAILED`；写后竞态/丢失只 `FAILED critical`、绝不二次写；stop_machine 未执行回调也 `FAILED critical`；多次 ON/OFF 往返逐字节一致。

## 仍缺的实机证据

- 真实 4.03 `insmod` 是否接受这两个新模块（预期仍返回 `Operation canceled`/非零自拒绝且不驻留）、加载时完整 dmesg 标记。
- 实际运行期 8 B 窗口值、写前/写后目标字节、`probe_kernel_read` 行为、`__ex_table` 写异常路径、目标页映射权限。
- 写入后 RTOS 复制/任务消费是否实际发生；源/副本各 8 B、任务 `+0x34`、DFE/HEAD 的实际变化；复制频率与覆盖时点。
- CamShadow 38 项/73 项/9 项真实记录长度与运行期写回行为；空闲状态与跨核/RTOS 同步证明；缓存一致性证明。
- 正常 OFF 恢复、幂等重复加载、冷启动原厂核对、异常/临界后的恢复路径；4 s/3.2 s/30 s 暗场与星场 A/B/A 影像验证（见 S4 A/B/A 包）；E25 后续受控调用与长期稳定性。

## E25/宿主调用方式（仅在门槛闭合并经另行批准后）

E25 离线构建已按 `tests/lim28_kmod/SHA256.txt` 核对模块并内嵌。以下是宿主 worker 内部的固定命令，实机须经另行批准：

```sh
# 平台 shell 将经核验文件放入 /tmp_network 后，BusyBox # 中：
/sbin/insmod /tmp_network/a7m3_lim28_on.ko
dmesg | /bin/busybox grep a7m3_lim28
# 恢复：
/sbin/insmod /tmp_network/a7m3_lim28_off.ko
dmesg | /bin/busybox grep a7m3_lim28
```

调用契约：加载前确认 `/tmp_network` 为 tmpfs、文件不存在/哈希正确、相机稳定空闲且未曝光/未写卡；不要使用 `force`/`modprobe` 强载。两个模块都按设计在 `init_module` 返回 `-125`，所以 `insmod` 非零/`Operation canceled` 是预期，不是驻留成功。以最新 dmesg 行判定：

- ON：`<6>a7m3_lim28: PATCH_OK changed target 00->01 8-byte window verified; experimental`（或 `PATCH_OK already target 01->01 ...`）。
- OFF：`<6>a7m3_lim28: RESTORE_OK changed target 01->00 8-byte window verified; experimental`（或 `RESTORE_OK already target 00->00 ...`）。
- 拒绝：`<4>a7m3_lim28: PATCH_REFUSED window/byte signature mismatch rc=... target=...; no write`（OFF 为 `RESTORE_REFUSED`）。
- 失败：`<3>a7m3_lim28: PATCH_FAILED store error or unchanged input; STOP` 或 `<2>a7m3_lim28: PATCH_FAILED critical rc=... state=... target=...; STOP, do not shoot`（OFF 为 `RESTORE_FAILED`）。

任何 `REFUSED`/`FAILED`/无日志均停止后续阶段与拍摄、保留日志；`critical` 不重复写。`OK` 后仍不能把 Linux 回读当作 RTOS 采纳或恢复证明。模块仅改 RAM，断电清除；正常恢复与冷启原厂验证仍需另行取证。

## 本轮文件范围

- 新增：`tools/lim28_kmod/{patch.c,store.S,build.py,README.md}`
- 新增：`tests/lim28_kmod/{a7m3_lim28_on.ko,a7m3_lim28_off.ko,SHA256.txt,test_lim28_kmod.py,README.md}`
- 新增：`research/a7m3-403/star_eater/S5_LIM28_KMOD.md`
- 临时构建：`/tmp/lim28_kmod_build/`、`/tmp/lim28_kmod_rebuild/`（未触碰相机、Flash、推送或其他目录）。
