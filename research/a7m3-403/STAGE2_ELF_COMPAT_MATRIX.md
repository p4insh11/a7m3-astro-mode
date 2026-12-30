# 阶段二第一批 · A7M3 4.03 本地 ELF 兼容矩阵

## 结论

- **已证实**：`tests/` 中 20 个动态可执行文件均请求 `/lib/ld-linux.so.3`，直接依赖仅为 `libc.so.6` 或 `libdl.so.2` 加 `libc.so.6`。逐个核对后，每个动态未定义符号均为强引用，均在对应的 `rootfs_lib` 原厂提供者中找到同名 `GLIBC_2.4` 导出。加载器的 SONAME 和本地 initrd 中的链接目标也对应。
- **已证实**：`im.elf` 的依赖更广。以原厂提取文件和 initrd 的 `libgcc_s.so.1` 建立候选依赖图后，`im.elf` 尚缺 `libSTMcmdexecute.so`、`libm.so.6`、`librt.so.1` 三个提供者。菜单库另有大量未版本化的私有 C++ 引用，远多于其声明的依赖所能覆盖的范围。
- **推断**：实验加载器适合作为 M3 4.03 最小加载验证基线。原厂菜单库很可能依赖宿主或其他已加载对象提供私有符号。实机绑定、私有 ABI 和跨机型兼容仍缺证据。

## 范围与判定方式

- 按 ELF magic 扫描 `tests/` 的全部 42 个常规 ELF，包括 23 个 EXEC、3 个 DYN、10 个内核模块和 6 个链接中间件。另扫描提取目录下 228 个独立用户态 ELF（`rootfs_lib` 4 个，`usr_verified` 224 个），矩阵展开关键对象。固件容器和原厂内核模块不计入 228。R3 对照覆盖参考仓库 `prebuilt/` 与 `sd_card/` 的 7 个 ELF。
- 本机用 LLVM 23.1.6 的 `llvm-readelf -WhldAV --dyn-syms`，对可重定位对象补查 `-s`，对 DYN 样本补查 `-r`。用 `file` 识别 ext2 initrd，再用默认只读的 `debugfs` 查链接并把三个文件导出到 `/tmp`。镜像内 `/lib/ld-linux.so.3 → ld-2.11.2.so`、`/lib/libc.so.6 → libc-2.11.2.so`，两份目标与 `rootfs_lib` 对应文件逐字节一致。镜像内另有 `/lib/libgcc_s.so.1`。分析未运行 ELF 或连接相机。
- 「已证实」指 ELF 元数据、镜像目录项，或可逐项核对的静态符号覆盖。「推断」指从静态结果推测的加载行为。「缺失证据」指当前样本、观察记录或依赖图无法回答的问题。候选依赖图按文件名或 SONAME 递归收集 `DT_NEEDED`，核对可见导出、符号名与版本，并单列弱引用。候选图不模拟搜索路径、装载顺序、已有全局符号、`dlopen/dlsym`、重定位或符号插桩。计数排除符号表的空条目。
- 表中 **A5** 为 ARM ELF32 小端 EABI5，**A4** 为同架构与字节序的 EABI4。**I** 为 `/lib/ld-linux.so.3`，**II** 为原始字符串 `//lib/ld-linux.so.3`。**—** 表示无该项。NEEDED 列在所列对象中为完整直接依赖；`C`、`D`、`P`、`G`、`M`、`RT`、`C++` 分别代表 `libc.so.6`、`libdl.so.2`、`libpthread.so.0`、`libgcc_s.so.1`、`libm.so.6`、`librt.so.1`、`libstdc++.so.6`。

## 兼容矩阵

| 对象 | 来源 | 架构 / EABI | PT_INTERP | DT_NEEDED | 符号版本与 UND | ELF 类型 / PIC 或 PIE 证据 | 证据等级 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| e10_loader.elf, e10b_loader.elf | tests/ | A5 / v7 | I | D, C | D GLIBC_2.4；C GLIBC_2.4；UND 9 | EXEC，非 PIE | 已证实直接符号覆盖 |
| e11_native_tree.elf, e11b_native_tree.elf | tests/ | A5 / v7 | I | D, C | D GLIBC_2.4；C GLIBC_2.4；UND 11 | EXEC，非 PIE | 已证实直接符号覆盖 |
| e12_child_loader.elf | tests/ | A5 / v7 | I | D, C | D GLIBC_2.4；C GLIBC_2.4；UND 15 | EXEC，非 PIE | 已证实直接符号覆盖 |
| e13_callback.elf, e14_preview.elf, e15_preview.elf, e18_preview.elf, e19_preview.elf, e20_preview.elf, e21_preview.elf | tests/ | A5 / v7 | I | C | C GLIBC_2.4；UND 22 | EXEC，非 PIE | 已证实直接符号覆盖 |
| e16_owner_probe.elf, e17_lifecycle.elf | tests/ | A5 / v7 | I | C | C GLIBC_2.4；UND 14 | EXEC，非 PIE | 已证实直接符号覆盖 |
| e22_preview.elf, e24_preview.elf, e24b_preview.elf | tests/ | A5 / v7 | I | C | C GLIBC_2.4；UND 23 | EXEC，非 PIE | 已证实直接符号覆盖 |
| e23_preview.elf, e23b_preview.elf, e25_preview.elf | tests/ | A5 / v7 | I | C | C GLIBC_2.4；UND 24 | EXEC，非 PIE | 已证实直接符号覆盖 |
| a7m3_u5_osd_marker.elf, a7m3_u7b_backend.elf, a7m3_u7b_scalar.elf | tests/ | A5 / v7 | — | — | —；UND 0 | EXEC，非 PIE | 已证实无动态加载依赖 |
| D15 profile、D16 LCD、D17 red、D18 high（共 10 个 .ko） | tests/ | A5 / v5TE | — | — | —；UND 2 / 3 / 3 / 2 / 3 / 3 / 4 / 3 / 3 / 4 | REL，PIC 未判定 | 已证实元数据；最终重定位待证 |
| e10_model.so, e10b_model.so, e12_model.so | tests/ | A5 / v7 | — | — | —；UND 0 | DYN，无 TEXTREL/PIE 标志 | 已证实无动态导入；装载上下文待证 |
| assets.o, end.o, entry.o, installer.o, preview.o, start.o | tests/ | A5 / v7 | — | — | —；UND 0 / 0 / 2 / 37 / 1 / 2 | REL，PIC 未判定 | 已证实元数据；最终重定位待证 |
| ld-2.11.2.so | rootfs_lib | A5 / v7 | — | — | —；定义 GLIBC_2.4, GLIBC_PRIVATE；UND 0 | DYN，无 TEXTREL/PIE 标志 | 已证实候选覆盖 |
| libc-2.11.2.so | rootfs_lib | A5 / v7 | II | ld-linux.so.3 | ld-linux.so.3 GLIBC_2.4, GLIBC_PRIVATE；定义 GLIBC_2.4～2.12, GLIBC_PRIVATE；UND 6 | DYN，无 TEXTREL/PIE 标志 | 已证实候选覆盖 |
| libdl-2.11.2.so | rootfs_lib | A5 / v7 | II | C, ld-linux.so.3 | ld-linux.so.3 GLIBC_PRIVATE；C GLIBC_PRIVATE, GLIBC_2.4；定义 GLIBC_2.4, GLIBC_PRIVATE；UND 30 | DYN，无 TEXTREL/PIE 标志 | 已证实候选覆盖 |
| libpthread-2.11.2.so | rootfs_lib | A5 / v7 | II | C, ld-linux.so.3 | ld-linux.so.3 GLIBC_2.4, GLIBC_PRIVATE；C GLIBC_PRIVATE, GLIBC_2.4；定义 GLIBC_2.4, GLIBC_2.11, GLIBC_PRIVATE；UND 78 | DYN，无 TEXTREL/PIE 标志 | 已证实候选覆盖 |
| libgcc_s.so.1 | initrd /lib | A5 / v7 | — | C | C GLIBC_2.4；定义 GLIBC_2.0, GCC_3.0, GCC_3.3, GCC_3.3.1, GCC_3.3.4, GCC_3.4, GCC_3.4.2, GCC_4.0.0, GCC_4.2.0, GCC_4.3.0, GCC_3.5；UND 22 | DYN，无 TEXTREL/PIE 标志 | 已证实候选覆盖 |
| bsa_server | usr_verified/bin | A5 / v7 | II | P, RT, G, C | G GCC_3.5；RT GLIBC_2.4；C GLIBC_2.7, GLIBC_2.8, GLIBC_2.4；P GLIBC_2.4；UND 124 | EXEC，非 PIE | 已证实元数据；缺 RT；2 强 UND 无候选 |
| im.elf | usr_verified/bin | A5 / v7 | II | libjemalloc_ds.so.1, libIMDB.so, libosal_uipc.so, libosal_utm.so, libbackup.so, D, P, libSTMcmdexecute.so, libssl.so.3, C++, M, G, C, RT, libcrypto.so.3 | G GCC_3.5；libcrypto.so.3 OPENSSL_3.0.0；P GLIBC_2.4；D GLIBC_2.4；C GLIBC_2.4；UND 64 | EXEC，非 PIE | 已证实元数据；缺 libSTMcmdexecute.so, M, RT；1 强 UND 无候选 |
| launch_shell.elf | usr_verified/bin | A5 / v7 | II | P, C++, M, D, G, C, RT | G GCC_3.5；C GLIBC_2.4；P GLIBC_2.4；UND 24 | EXEC，非 PIE | 已证实元数据；缺 M, RT |
| orb-server | usr_verified/bin | A5 / v7 | II | libcrypto.so.3, RT, P, C++, M, G, C | M GLIBC_2.4；RT GLIBC_2.4；P GLIBC_2.4；G GCC_3.5；libcrypto.so.3 OPENSSL_3.0.0；C++ CXXABI_ARM_1.3.3, GLIBCXX_3.4.5, GLIBCXX_3.4.11, GLIBCXX_3.4.9, GLIBCXX_3.4.14, CXXABI_1.3, GLIBCXX_3.4；C GLIBC_2.7, GLIBC_2.6, GLIBC_2.9, GLIBC_2.4；UND 361 | EXEC，非 PIE | 已证实元数据；缺 M, RT；2 强 UND 无候选 |
| CautionConfig.so | usr_verified/lib | A5 / v7 | — | P, C++, M, D, G, C, RT | C GLIBC_2.4；P GLIBC_2.4；C++ CXXABI_ARM_1.3.3, CXXABI_1.3, GLIBCXX_3.4；G GCC_3.5；UND 19 | DYN，无 TEXTREL/PIE 标志 | 已证实元数据；缺 M, RT；3 强 UND 无候选 |
| libIMDB.so | usr_verified/lib | A5 / v7 | — | P, C++, M, D, G, C, RT | C GLIBC_2.4；G GCC_3.5；UND 6 | DYN，无 TEXTREL/PIE 标志 | 已证实元数据；缺 M, RT |
| libstdc++.so.6.0.14 | usr_verified/lib | A5 / v7 | — | M, C, ld-linux.so.3, G | ld-linux.so.3 GLIBC_2.4；G GCC_3.3, GCC_3.5, GCC_3.0；M GLIBC_2.4；C GLIBC_2.4；定义 GLIBCXX_3.4～3.4.14, CXXABI_1.3～1.3.4, CXXABI_ARM_1.3.3；UND 140 | DYN，无 TEXTREL/PIE 标志 | 已证实元数据；缺 M；18 强 UND 无候选 |
| viewUnified2.so | usr_verified/lib | A5 / v7 | — | CautionConfig.so, G, C | G GCC_3.5；C GLIBC_2.4；UND 1581 | DYN，无 TEXTREL/PIE 标志 | 已证实元数据；缺 M、RT；1165 强 UND 无候选 |
| viewUnified3.so 至 viewUnified8.so（按序） | usr_verified/lib | A5 / v7 | — | G, C | C GLIBC_2.4；G GCC_3.5；UND 628 / 1647 / 485 / 349 / 718 / 315 | DYN，无 TEXTREL/PIE 标志 | 已证实 C/G 版本覆盖；强 UND 无候选数 612 / 1625 / 471 / 336 / 706 / 302 |
| a7r3_fl4.ko | prebuilt | A5 / v5TE | — | — | —；UND 4 | REL，PIC 未判定 | 已证实 R3 项目产物元数据；缺 R3 原厂对照 |
| a7r3_loader_preload.so | prebuilt | A5 / v7 | — | — | —；UND 1 | DYN，无 TEXTREL/PIE 标志 | 已证实 R3 项目产物元数据；缺 R3 原厂对照 |
| a7r3_lut_probe.ko | prebuilt | A5 / v5TE | — | — | —；UND 2 | REL，PIC 未判定 | 已证实 R3 项目产物元数据；缺 R3 原厂对照 |
| demo_native_tab7_ram.so | prebuilt | A5 / v7 | — | C, D, P | P GLIBC_2.4；UND 1 | DYN，无 TEXTREL/PIE 标志 | 已证实 R3 项目产物元数据；缺 R3 原厂对照 |
| FL4.KO | sd_card/A7R3EXT | A5 / v5TE | — | — | —；UND 4 | REL，PIC 未判定 | 已证实 R3 项目产物元数据；缺 R3 原厂对照 |
| LUT_PRB.KO | sd_card/A7R3EXT | A5 / v5TE | — | — | —；UND 2 | REL，PIC 未判定 | 已证实 R3 项目产物元数据；缺 R3 原厂对照 |
| PLUGIN.SO | sd_card/A7R3EXT | A5 / v7 | — | C, D, P | C GLIBC_2.4；P GLIBC_2.4；UND 2 | DYN，无 TEXTREL/PIE 标志 | 已证实 R3 项目产物元数据；缺 R3 原厂对照 |

## 未定义符号与装载风险

- **实验包**。E10/E10B 的 `dlopen`、`dlsym`、`dlerror`、`dlclose` 来自 D；E11/E11B 同时使用 D 的 `dladdr`。E13 至 E25 的代表性 C 导入为 `__libc_start_main`、`memcpy`、`pread`，个别版本增加 `lseek` 或 `system`。所有 20 个动态 EXEC 使用 SysV `DT_HASH`。三个模型 DYN 无动态 UND，仍有动态重定位，例如 E10 模型的 `R_ARM_RELATIVE` 与 `R_ARM_JUMP_SLOT`，E10 构建脚本也明确以 `-fPIC` 编译模型对象。EXEC 的整体映像为非 PIE，其中单独代码段是否位置无关需独立验证。DYN 且无 TEXTREL 是位置可重定位的静态线索，仍需按实际重定位及加载器行为判断。
- **静态对象**。内核模块 UND 按 D15、D16 off/on/read、D17 off/on/read、D18 off/on/read 排列，主要引用 `printk`、`probe_kernel_read`、`stop_machine`，部分还有 `__arm_ioremap` 和 `__iounmap`。这些引用由目标内核解析。E25 的 `entry.o` 引用 `e25_event` 和 `e25_render`，`preview.o` 引用 `e25_text`，`installer.o` 混有项目对象和 libc 引用。表中 REL 的 UND 来自普通符号表。
- **原厂运行时**。四个 `rootfs_lib` 文件之间的强动态 UND 与版本需求均有提供者，包括 `GLIBC_PRIVATE`。剩余弱 UND 的例子有 `_dl_starting_up` 和 `_Jv_RegisterClasses`。`GLIBC_PRIVATE` 属于该组库的内部接口，混用其他工具链或系统版本的同名库有风险。包名中的 `2.11.2` 与 libc 定义到 `GLIBC_2.12` 均为本地实测结果，应以逐个符号版号为准。
- **原厂菜单**。`im.elf` 的 64 个动态 UND 中，现有候选图唯一无候选的强符号是 `stm_system`，另有两个弱引用。即使 `libm.so.6` 和 `librt.so.1` 在该对象的版本需求表没有列项，它们仍是必需的 NEEDED 名称。独立文件和镜像已查范围内还缺 `libuuid.so.1`、`libanl.so.1`、`libresolv.so.2` 三项其他原厂对象的直接提供者。上述缺口指本地材料。以 `viewUnified4.so` 为例，其声明依赖只覆盖少量导入，未覆盖的强引用包括 `_Z14Check_PAS_IconPN2ux6wgtsys6WidgetE`。这支持宿主作用域推断，仍需确认符号实际来自哪个已加载对象。
- **架构与重定位例外**。实验 EXEC/DYN 的 flags 为 `0x05000200`，标记 soft-float 调用约定。主要原厂对象为 `0x05000002`，未设实验文件的 soft-float 位，所列 ARMv7 原厂对象也未声明 `ABI_VFP_args`。不应把 VFP 指令使用与 VFP 参数传递约定等同。228 个独立原厂用户态样本有 227 个 EABI5；`libAK8975.so` 为 EABI4。扫描未见 `DF_1_PIE`，有 6 个原厂 DYN 声明 TEXTREL，例如 `libObj.so` 与 `libmpr.so`。矩阵所列原厂应用和菜单库多用 GNU hash，原厂 loader、C、D、P 同时带 SysV 与 GNU hash。
- **实机历史线索**。仓库的 [E10B 日志](../../tests/e10b_menu_runtime/e10b.log) 与 [E12 日志](../../tests/e12_child_loader/e12.log) 分别记录了隔离进程和自有子进程的多轮模型加载、关闭成功。两份日志支持各自场景。本轮未重新运行，阶段二正常拍摄进程的加载和生命周期仍缺验证。

## M3 4.03 与 R3 3.10 的对照边界

R3 参考仓库将目标标为 ILCE-7RM3 3.10。检查到的 R3 项目用户态产物也是 ARMv7、ELF32 小端 EABI5，并使用 GNU hash。`demo_native_tab7_ram.so` 的动态 UND 是弱 `pthread_create@GLIBC_2.4`，SD 包 `PLUGIN.SO` 还强引用 `memcpy@GLIBC_2.4`。这些引用在 M3 原厂 P、C 中有对应导出，二者声明的 C、D、P 也均有 M3 同名 SONAME。R3 预加载组件未声明 NEEDED，只有未版本化弱引用 `pthread_create`，候选提供者取决于宿主作用域。三个 R3 用户态对象均无 PT_INTERP，因此无法据此确定 R3 原厂解释器路径。

**缺失证据**：当前参考没有可同口径检查的 R3 3.10 原厂 `im.elf`、加载器和运行时依赖集。共享 ARM32 或 C 库符号版本只能支持有限的静态交集。跨机型仍需分别核对解释器与实际路径、浮点调用约定、依赖图、重定位支持，以及私有 C++ 对象和虚表布局、回调签名、对象所有权与生命周期。内核模块还依赖各自的内核导出和模块 ABI。

## 待补证与下一步

1. 从获授权的 4.03 本地材料补齐 `libm.so.6`、`librt.so.1`、`libSTMcmdexecute.so` 及实际链接路径，记录来源和哈希，重跑依赖图及版本核对。需要跨机型判断时，再以同样方法获取并检查 R3 3.10 的原厂对照文件。
2. 在获准的 M3 实机阶段，先复核正常拍摄上下文中的解释器、库路径和加载对象，再用最小独立进程确认启动、符号绑定及反复加载和卸载。记录实际映射、解析错误与退出结果。
3. 在宿主作用域和私有 ABI 有证据后，分别验证菜单创建、确认、重入、销毁与恢复，SD 配置读写，以及真实曝光。三条验收线分别记录结果，隔离加载的成功记录只覆盖其原有场景。
