# E25 默认双开关离线交付（2026-12-31）

默认第七类按顺序显示 **14-bit Bulb**（`0x7f02`）和 **Disable Star Eater**（`0x7f03`，关闭吃星）。使用英文标题以避开待验证的中文字形及编码，值仍使用原厂 OFF/ON 资源。manager 的 get/set 在每轮从 OFF 初始化，只在两 ID 上处理开关。暖红 UI 源文件保留，当前启动流程不调用校准、dirty 或显示写入。

## 生命周期与重开

标题入口继续使用修复过的 ARM/Thumb interworking。每次在菜单发布回调中核对文字槽来源，再安装文字入口。原厂关闭前封闭文字入口，依次交还根和 manager 并归还文字槽；下一次发布前须通过关闭周期令牌和槽归属核对。两个标题的命中次数分开计数。

历史复开日志的发布计数曾增加到 4–6，实际进入计数只为 1。此次增加 `E25_LIVE_ENTER_AFTER_CLOSE_CYCLE`，将实际进入与上一次关闭对应。主机模型验证发布仍保留原厂焦点，需进入顶栏再用横向键切换。实机按 MENU 退出，保持取景空闲 12 秒，重开后等 5 秒，先按上到顶栏，再从第 6 类按右或第 1 类按左进入。旧控件按未确认记账，不写陈旧对象。见 [设备验收](../../docs/A7M3_403_E25_DEVICE_TEST.md)。

## 内嵌模块

| 模块 | 本机来源 | 字节 | SHA-256 |
| --- | --- | ---: | --- |
| `a7m3_bulb14_on.ko` | `../work/a7m3-403/r4_bulb14/` | 4068 | `8b159d5d893492adb3ebe0341d1b662baad245a58eaeef9c19b2f9b2c221a1cf` |
| `a7m3_bulb14_off.ko` | `../work/a7m3-403/r4_bulb14/` | 4084 | `53e05fe9f3fab489bcd1557ce6f3298f2084edf8aae19ddcfd802780064a2ac3` |
| `a7m3_lim28_on.ko` | `tests/lim28_kmod/` | 3908 | `443b6b951be68c958e6662c829dbd8b3d9c954fe2947d26079c346f45ec4b7a7` |
| `a7m3_lim28_off.ko` | `tests/lim28_kmod/` | 3924 | `8b5d4834f62b331f42b2c90ca3e162d7e377fdcf9244b7b518e5fa55856e4ea3` |

R4 两文件与 [R4 文档](../../docs/A7M3_403_R4_EXPERIMENT.md)哈希一致。四个模块均在链接结果中核对为与本机文件逐字节一致。安装器按固定文件名写入 `/tmp_network/`；worker 以固定参数调用 `/sbin/insmod` 并核对新 dmesg 行的标签、动作和完整回执。构建期可显式使用 `E25_LIM28_DIR=` 生成缺件版；选中此版第二行会发出 `E25_STOP_LIM28_MODULES_PENDING`。只提供一件或哈希不符则构建失败。

关闭阶段 3 在原厂 close 返回之后。提交前保留 backend gate，并等待两秒后复核关闭周期、原厂根/manager/文字槽。后端串行先关再开。未知、失败或拒绝立即停止新提交；未知模块不重复写。正常 OFF 或收尾可恢复已经核验 ON 的模块；收尾在冻结入口并重新核对关闭边界后尝试。菜单边界没有独立采集状态探针，机主后续验收整轮须保持空闲。dmesg 回执仅证明 Linux 读回。

### Lim28 独立复核

按本地 4.03 镜像重新构建，与 dsh 两个交付文件逐字节相同。`av-cam.bin` SHA-256 为 `e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7`，文件偏移 `0x010c3e00` 的八字节全为 00，构建常量只改变 +1 的 Lim28 源字节。复查单条目标 STRB 的 ARM 反汇编、EFAULT fixup、故障指令与 fixup 两条 ARM ABS32、stock `scsi_mod.ko` 对应异常表形态和模块结构。复查了四个外部内核符号、stop_machine 边界、DSB 和 Linux 核缓存维护、-125 自拒绝、精确源窗口与失败路径。未发现需要修改两件模块二进制的静态问题。修正 S5 文档对 I-cache 指令和 DCCMVAC 的描述，并用精确的 `a7m3_lim28:` 日志及 8 字节回执行接入 E25。

仍待实机验证 4.03 模块加载、运行期全窗口匹配与异常修复、Linux/RTOS 同步、CamShadow 写回、冷启原厂确认及影像效果。阶段 C 须先完成 [S5 风险复核](star_eater/S5_LIM28_KMOD.md)并另行批准。当前工作未连接相机、未执行设备操作、未写 Flash、未发布推送。

## 构建与验证

- ELF 为 `tests/e25_menu/e25_preview.elf`，55,700 B，SHA-256 `59239d88d8e5fe5c87004df9be88cbb43fd01b743bd2d2c34e812b56605a62d3`。两个独立输出目录构建逐字节一致，依赖本机提取的 4.03 `libc-2.11.2.so`。主 blob 4092 B，辅助代码 1004 B。动态段无 TEXTREL、RELCOUNT，23 项动态重定位均为宿主 PLT 槽，拷贝的两段代码均无动态重定位。
- 原 ELF 已备份为 `tests/e25_menu/e25_preview_pre_dual_backend_17fe2518.elf`，119,236 B，SHA-256 `17fe2518a33a68122233b2ddf9311114e5e38554737a988f2d0464aaa4fba762`。
- C 回归通过，包含两行 ID、初始值、独立状态、关闭门控、失败停止和恢复顺序。E25 Python 35 项、生命周期模型 25 项、历史日志解析 14 项、Lim28 模块 16 项通过。缺 Lim28 的构建分支另外验证成功。

> 2026-12-31 机主决定：14-bit 后端已收敛为 R4（本页所述接入）；Scheme A 移植评估（`BULB14_SCHEMEA_M3_PORT.md`）归档暂缓，E27 闸门保持关闭。
