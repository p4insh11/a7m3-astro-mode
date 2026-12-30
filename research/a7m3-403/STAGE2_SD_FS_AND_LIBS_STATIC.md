# A7M3 4.03 阶段二 · SD 文件系统、临时区与 ELF 静态补证

**结论。** 4.03 存在原厂 PrFILE2 的 FAT32 和 exFAT 实现。另一路 TNtfs 在所见挂载分派中对应 USB/SCSI 的 NTFS，不能据此给 M3 SD exFAT 套用上游 R3 的符号或锁。4.03 历史根分区备份补齐 ELF 矩阵的六个库名，`im.elf` 的声明依赖图已达到静态符号覆盖。V0.5 A 阶段有只读接口候选，仍须确认授权宿主、卷身份与权限。B 阶段写入仍未放行。

本轮仅离线读取 4.03 提取树、历史本地备份的根分区及 4.04 对照件。使用 `debugfs` 只读检查 ext2，在主机临时目录核对选定 ELF 的字节、动态符号与 Thumb 反汇编。下列地址为 4.03 对象内 VA，Thumb 函数指针的最低位另计。未连接相机、执行设备操作、写 Flash 或推送。报告仅含结构和摘要。

## 媒体状态、卷路径和文件接口

| 边界 | 4.03 静态证据 | 验收仍需 |
| --- | --- | --- |
| 媒体线程和驱动 | `libInfraMediaMount.so` 的构造器在 `0x5da6` 调 `StartThread`。后者先配置 MWF 事件收发和处理器（`0x5cb4–0x5cc4`），后启动线程（`0x5cea`）；`Main`（`0x61e4`）等待事件（`0x6206`），`ParseMessage` 在 `0x6184` 分派。分派持有 MWF 对象锁（`0x5ef4–0x5fa0`），内部按命令走间接处理。 `Mount`（`0x5a58`）在 `0x5b26/0x5b52/0x5b5c` 调驱动 open、setowner、getinfo，在 `0x5ba6` 有发布状态的调用；`Unmount`（`0x5994`）有电源和关闭路径（`0x59e2/0x59fa`）。`libInfraMediaDetect.so` 有独立的 `StartThreads`（`0x7d74`）、Suspend/Resume（`0x7cdc/0x7d26`）。 | 驱动就绪、卷挂载成功和对调用方公布就绪是三条边；仍缺正常启动消息的完整发送者、调度和哪条信号授权读写。 |
| 文件系统挂载与调用方 | `libmpr.so` 在 `0x49355e/0x49358a` 直接调 `Fsys_Mount/Unmount` 并原样返回结果。`libObj.so` 另有 `0x1874b8/0x1874f4` 与 `0x860a4c/0x860b16` 等直接调用；`crypter.elf`、`libWlanAdjust.so` 也声明动态导入。`Fsys_Mount`（`0x17180`）检查初始化位、按设备取锁、配置驱动，选择 A–Z 槽位并更新卷表，有独立表锁和失败回退分支。成功路径返回零（`0x1769c`），卷类型/状态有单独字段。 `Fsys_Unmount`（`0x17b28`）按盘符找卷，取设备锁后复查，分派至 `PrFILE_Unmount` 或 TNtfs，更新卷表后退锁；`0x17cbe/0x17d86`、`0x17cd6–0x17d42`。 | 哪个正常业务对象负责每个槽的挂载开始与结束，完整参数 ABI 和异常时状态转换；直接调用点不能证明它在特定拍摄状态执行。 |
| 设备、路径与文件句柄 | MediaCommon 含 `mmca/mmcb/mmcc` 设备及分区名，`mcmn_drv_mmc_mount4sd`（`0x12f0c`）以已有 fd 调 ioctl。Fsys 有 `GetMountDrives` `0x17dd0`、`GetDriveInfo` `0x17e7c`、`GetDeviceInfo` `0x18074`、`GetDriveLetter` `0x182e4`。上层 `fsys_GetDriveInfoFromPath`（`0x16b50`）归一首字符，识别 `A:` 至 `Z:` 形式和首字符为归一化反斜杠的独立分支。坏前缀走 `0x80000041`，空表项或上锁后表项变化可走 `0x80000031`。底层 PrFILE2 的 `PFPATH_GetVolumeFromPath`（`0x48da4`）另有当前卷回退。 `Fsys_Open` 的成功分支在 `0x1c3a4–0x1c3ae` 写入第二参数指向的 32 位句柄，编码含盘符序号与内部计数，供后续按句柄查卷。 | 物理槽到块节点、盘符和卷代际的实机映射，目录分隔符接受范围、下层回退条件、句柄失效与复用。句柄中的计数不能代替独立挂载代际。 |
| 打开和读取 | `Fsys_Open`（`0x1bfe4`）的可见参数为路径、句柄输出和模式位；路径解析辅助函数在锁内重新核对卷表，Open 返回状态。底层分派见 `0x1c30a/0x1c48a`。部分打开模式有主动删除或创建分支（`0x1c2c6/0x1c650/0x1c76e`），读候选需按原厂只读调用点核对完整模式。 `Fsys_Read`（`0x185e8`）从句柄查设备、锁后复查，再从 `PrFILE_fread` 或 TNtfs 路径拿结果（`0x187b2/0x187ea`）；正常结果为非负实际量，负值走错误路径。MPR 的 Open/Read 桥在 `0x49365e/0x4936b6`。 | 开启和读取目标文件的确切模式、EOF/短读及所有错误映射，卡变更期间的句柄结果。 |
| 写与关闭 | `Fsys_Write`（`0x18810`）将后端实际量作为成功返回，负值是错误。 `Fsys_WriteAndFlush`（`0x18b2c`）在同一设备锁内先写（`0x18dd0/0x18e34`），再依条件走后端回调（`0x18e04`）及 `pf2_buffering(..., 2)` 分支（`0x18e1e`）；同步错误可替代写结果。名字带 Flush 仍需核对该卷实际走的分支并比较实际量。 `Fsys_Close`（`0x183e8`）同样锁后重验，处理后端关闭和句柄收尾，返回状态。`0x184fa–0x18502` 保存后端回调的返回，负值绕过紧随其后的正常链表收尾分支。PrFILE 包装中有 `pf2_fclose` 调用（如 `0x1faa4`）。 MPR 的 Write/WriteAndFlush 桥在 `0x4936e8/0x49371a`。 | 核对关闭失败后的句柄是否已回收及状态优先级，任何短写、同步或关闭失败均应单独记录；不能将线程锁的范围延伸到后续复读或安全拔卡。 |
| 更名与同步 | `Fsys_Rename`（`0x19cc8`）取源路径的设备锁，分派 `PrFILE_rename → pf2_rename → PFDIR_rename` 或 TNtfs；`0x19dde/0x19e96`。PrFILE 有写权限检查、条件 FAT/数据缓存刷新（`0x396a6/0x39714/0x39722`），后续驱动回调可给错误（`0x19df8`）。 `Fsys_Flush`（`0x19388`）的一条路径未检查 `PrFILE_fsync` 的返回，后续 `pf2_buffering` 决定该分支结果。`pf2_sync → PFVOL_sync` 有卷缓存和条目刷写。 | 未证实已存在目标的同卷替换语义、目录项提交原子性、失败后两条路径的状态，以及驱动和卡端持久化。设备锁（`fsysDep_LockDevice` `0x24db4`）是单次操作的 pthread 锁；无跨 Open/Write/Close/Rename 的事务契约。 |

`Fsys_WriteDirectFileAsync` 的入队零值与执行回调的返回须分别处理。普通 I/O、批量同步、异步回执均未闭合到 E26 的同槽、同代际、拍摄与写卡队列独立空闲窗口。参见 [E26 写入与同步回执](E26_WRITE_SYNC_RECEIPT.md) 和 [E26 队列信号](E26_WRITE_QUEUE_SIGNALS.md)。

### FAT32、exFAT 与 TNtfs 的分界

- **PrFILE2 路径。** `Fsys_Mount` 在 `0x174ee` 进 `PrFILE_Mount`，可到 `pf2_mount`（调用点 `0x1de2a`）。`PFFAT32_ReadFATEntry`（`0x4160c`）和 `PFDRV_EXFAT_GetBSSInformation`（`0x4e40c`，调用点 `0x2e3b8`）都在文件内；已有 fsync 追踪显示 exFAT 条目更新分支。媒体可见的 `Fsys_*` 比直接调用 `pf2_*` 多了驱动、卷状态、锁和错误包装。
- **TNtfs 路径。** `Fsys_Mount` 的八字节特例比较串为 `/dev/sda`（文件 `0x564d4`），进入 `Fsys_GetFileSystemInfo`（调用点 `0x176d4`）和 `mcmn_drv_scsi_getfsformatinfo`（`0x2548c`）。格式枚举日志把文件系统信息的输出 0/1/2 分别标为 FAT/NTFS/OTHERS；值 1 在 `0x174e4` 选 TNtfs，挂载成功后标记卷类型 `0x10`。 `fsysDepTNtfs_mount` 在 `0x2a164` 调 `mcmn_drv_tntfs_mount`，MediaCommon 中后者有 libc mount（`0x1b74e`）。本地动态符号证实 `fsysDepTNtfs_*`、`mcmn_drv_tntfs_*`；未见裸 `tntfs_mount/open/write` 的提供者。该 VFS 路径的存在只覆盖相应静态分支。目前没有 M3 拍摄 SD 的 Linux VFS 路径证据。
- **接口可用性。** 上述导出和原厂调用点足以给 A 选原厂卷枚举、只读 Open/Read/Close 候选，给 B 选用同卷暂存、写/同步/关闭/更名的调查接口。实际调用许可、只读模式、普通权限、保护状态及 FAT32/exFAT 实际选路都须分别确认。直接使用底层后端或另挂同一卡缺少相应授权及协调契约。 [挂载环境](STAGE2_MOUNT_ENVIRONMENT.md)

## 临时区和两条就绪链

- **根树。** 4.03 根分区 ext2 有空的 `/tmp_network` 和 `/etc` 目录，`/tmp_network` 镜像 mode 为 `0755`。两版 initrd 自己的 `/rootfs` 都是空目录。空的根树目录可以承载后续挂载；其镜像权限不能代表有效挂载的权限。已有 initrd 静态证据将 `/tmp` 和 `/etc` 指向机内 vfat。 [挂载环境](STAGE2_MOUNT_ENVIRONMENT.md)
- **网络库。** `libInfraNetInitializer.so` 的 `initialize`（`0x2bf4`）先初始化资源管理再注册 UIPC 同步回调。实际 tmpfs 调用在 `initializePartition → executePartitionMount`（`0x3558 → 0x33aa`）上，挂载成功才依次创建 `run` 和 `dhcpd`（`0x3570/0x358e`）。`suspend` 在 `0x2c94` 调 `finalizePartition`，后者走 `0x34ec → 0x3418` 卸载；另见退出入口 `0x2b48` 和卸载辅助函数里返回错误及重试分支。`libWlanAdjust.so` 的固件加载处理另有卸载与挂载分支（`0x9036/0x90d6`），并在后者下一段调用 mkdir（`0x90e2`）。两个库请求的 tmpfs 容量上限为 1 MiB，挂载 flags 为 `0x490`，均无显式根目录 mode、uid、gid；库创建子目录时的 `0777` 实参受 umask 影响。
- **脚本。** `run_supplicant.sh:14–29` 及 `run_single_p2p.sh:14–20` 以 `run` 目录是否存在决定尝试挂载还是清理/重建；脚本挂载本身无显式容量、mode、flags。目录存在只说明该脚本的条件成立，不能作为 tmpfs 身份检查。历史服务模式记录是 1 MiB 上限、有效根目录 `1777`，且跨该次交接见到原文件。重配、卸载或唤醒可更换有效挂载。容量上限包含网络用量，实际剩余字节和 inode 待确认。 [R1 预检](R1_RUNTIME_PREFLIGHT.md)
- **次序与进程视图。** 网络库的挂载、创建子目录、卸载有局部控制流；媒体库的事件注册、线程启动、命令分派、驱动状态、Fsys 卷注册也有局部控制流。未找到一条把网络临时区和媒体就绪串联的全局调度边。正常拍摄进程的挂载命名空间、有效凭据、对临时区及 SD 的可见性、休眠前后寿命均无法从当前静态证据判定。A 阶段继续允许临时区缺席，待目标上下文核验其身份和余量后才可计入 RAM 预算。 [长会话要求](STAGE2_LONG_SESSION_REQUIREMENTS.md)

## ELF 提供者、版本与宿主

以 4.03 的历史 `A7M3_403_nf7.bin:/lib` 为来源，与 4.04 更新包的 `tar/0700_part_image/dev/nflasha7:/lib` 对照。本轮重算 4.03 分区文件 SHA-256，与历史 `dump_verification.json` 的 nf7 项一致。两版 initrd 的 `/lib` 只含加载器、libc 及 libgcc 的目标文件，早期矩阵使用的提取树 `rootfs_lib` 也只包含四个已单取的 glibc 文件。本轮直接查根分区备份，以下六个库均验证 SONAME，目标文件在两版逐字节相同。

| 需求名 | 根分区文件 | 4.03 SHA-256 前 12 位 | 契约 |
| --- | --- | --- | --- |
| `libSTMcmdexecute.so` | 同名常规文件 | `8d53aaece08f` | 导出未版本化 `stm_system`，动态符号值 `0x7ef`（Thumb）。直接依赖含 P、C++、M、D、G、C、RT，使用 `GLIBC_2.4` 与 `GCC_3.5`。 |
| `libm.so.6` | `libm-2.11.2.so` | `eac8b67cf073` | 提供 `GLIBC_2.4`，依赖 libc 和加载器的版本接口，含 `GLIBC_PRIVATE`。 |
| `librt.so.1` | `librt-2.11.2.so` | `6de610535070` | 提供 `GLIBC_2.4/2.7`，依赖 libc、pthread、加载器，含 `GLIBC_PRIVATE`。 |
| `libuuid.so.1` | `libuuid.so.1.3.0` | `3090dddc47ec` | 矩阵其他对象所需。 |
| `libresolv.so.2` | `libresolv-2.11.2.so` | `2918180f750d` | 矩阵其他对象所需。 |
| `libanl.so.1` | `libanl-2.11.2.so` | `6ff94dab68d1` | 矩阵其他对象所需。 |

- **4.03 声明图。** 按 SONAME 或文件名递归展开 `im.elf` 的 `DT_NEEDED`，在 4.03 根树 `/lib` 与提取的 `/usr/lib` 核对可见动态导出。共 17 个对象（含主程序和传递引入的解释器），未缺 NEEDED，按名称与版本匹配无未覆盖强引用。未覆盖弱引用是 `_Jv_RegisterClasses`、`__gmon_start__`、`_dl_starting_up`。匹配属于声明图层，实际加载路径、初始化次序和绑定仍待确认。`libInfraFsys.so` 自身 13 对象的声明图也补齐了库名，仍有 `osal_create_waitable_thread` 等未覆盖强引用。把其导出视作独立进程可直接调用的接口仍缺宿主证据。
- **私有 C++。** `im.elf` 动态定义未见 `_Z` 开头的 C++ 导出。菜单库未声明依赖可在周边对象定位候选，例如 `viewUnified4.so` 的 `Check_PAS_Icon(ux::wgtsys::Widget*)` 由 `viewUnified2.so` 导出，后者的 `GEN_Button::setWidgetID(unsigned int)` 和 `CautionConfig.so` 的 `BackupManager::Bkup_Read(int, void*)` 候选均为 `libObj.so`。周边文件的动态导出搜索仍未给 `ViewRootRemote::ActionModelUpdateInhWrapper()`、`ViewPanoramaStl::setCautionFactorForRecMode()` 和 `PAS_Index::isDispFolderOnHeader(bool)` 找到候选。静态名称匹配未建立这些对象的实际全局作用域、加载顺序或对象布局。 [ELF 兼容矩阵](STAGE2_ELF_COMPAT_MATRIX.md)
- **4.03/4.04 对照。** 两版的 `im.elf`、`viewUnified2.so`、`libInfraFsys.so`、MediaMount、MediaDetect、NetInitializer、WlanAdjust 逐字节相同。两版 initrd 容器不同；4.04 根树的 ld、libc、libdl、libpthread 与既有 4.03 单取文件逐字节相同，4.04 根树 libgcc 与 4.03 initrd 单取文件也相同。MediaCommon、MPR、Obj 在两版有差异，应按版本引用各自调用地址。 [4.03 历史对照](DUMP_COMPARISON.md)
- **最小隔离候选。** 采用既有 E10 系列加载器/模型作为静态基线。E10 loader 是 ARMv7 EABI5 非 PIE EXEC，解释器 `/lib/ld-linux.so.3`，直接依赖 libdl 和 libc，9 个 `R_ARM_JUMP_SLOT`；`e10_model.so` 无动态未定义符号，仍有 5 个 `R_ARM_RELATIVE`、3 个 `R_ARM_JUMP_SLOT`。`e12_model.so` 有 5 个 RELATIVE。历史 E10B 用 `RTLD_NOW | RTLD_LOCAL` 加载、按已知 C 签名解析模型入口、检查返回并关闭，E12 补自有子进程。授权的独立最小验证仍须记录实际解释器/库映射、ARM/Thumb 与调用约定、立即绑定及重定位、加载和退出反馈、反复关闭后的恢复。原厂菜单对象还包含 ABS32/GLOB_DAT/JUMP_SLOT/RELATIVE（`viewUnified2.so` 实测），模型成功不能外推其重定位与初始化结果。
- **宿主回调验收。** 需要实际加载对象和作用域，回调参数/返回值、ARM/Thumb 状态、对象与虚表布局、调用线程及重入条件。再确认注册、启用、取消和注销的顺序，输入对象所有权、代际与迟到回调处置，退出时等待在途回调/引用消失并核对原厂状态。独立 C 模型入口没有覆盖这些私有 C++ 契约。 [E25 原厂菜单契约](E25_NATIVE_MENU_CONTRACT.md)

## V0.5 静态闭合与剩余闸门

| 范围 | 已闭合的静态项 | 仍缺 |
| --- | --- | --- |
| A · SD 只读偏好 | 选已就绪原厂卷，使用显式卷路径和受控相对配置名 `A7M3AST/ASTRO.CFG`；接口候选为卷查询及只读 Open/Read/Close。临时区可选。 | 授权正常宿主、实际凭据和视图、两槽与设备/卷/代际绑定、路径及确切只读模式、FAT32/exFAT 分支、只读完整读取与关闭。身份无法重验、无卡、迟就绪或偏好无效时按既有运行流记录拒绝或回落默认，确认另一张卡无变化。 |
| B · SD 写入通道 | 能区分实际量、同步、关闭、替换和排队回执，已识别 `Fsys_Flush` 可掩盖同步返回的分支。 | 已存在目标替换、同卷局部失败和目录/卡端同步、复读和正常重启验证；分别覆盖两种格式、写保护、卡满、失败和退出。E26 协调窗口、同槽同代际确认和未知结果的停止条件仍适用。缺证的组合留在只读。 |
| 启动、加载及 C · 长会话 | 补齐本地原厂 ELF 提供者和最小隔离候选的静态检查；两条就绪链各自有局部调用顺序。 | 真实就绪先后与生命周期、正常宿主回调和恢复、E26/E27 独立实机验收及长会话回归。既有坏样本与迟就绪、短写、退出等主机模型清单继续按原运行流登记。 |

沿用 [SD 运行流](STAGE2_SD_RUNTIME_FLOW.md) 与 [SD 配置设计](STAGE2_SD_CONFIG_DESIGN.md) 的闸门、停止规则和拒绝记录措辞。失败与未确认按原证据编号记录。
