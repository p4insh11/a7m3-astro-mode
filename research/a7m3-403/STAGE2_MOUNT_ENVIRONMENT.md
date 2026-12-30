# A7M3 4.03 阶段二挂载与文件系统静态查证

本轮仅在主机侧读取本地材料。未连接相机、执行设备操作、写 Flash、发布或推送。证据根目录为 `/Users/penn/Documents/Codex/2026-12-25/new-chat/work/a7m3-403/extracted/`。表中偏移以十六进制表示，区分文件偏移和 ELF 虚拟地址（VA）。使用只读 `debugfs` 查看 ext2 initrd，将单个启动 ELF 复制到主机 `/tmp` 供反汇编，结合字符串、符号和脚本行号交叉检查。**静态已证实**指文件中可复核的行为或结构，**推断**指对运行环境的解释，**缺失**指仍需目标环境证据。历史观测另行标识。

## 启动与系统挂载

| 对象 | 等级与证据 |
| --- | --- |
| 启动源 | **静态已证实**。 `nflasha3/initrd.img` 为 ext2。镜像根目录包含 `/sbin/init`、`/sbin/dosfsck`、`/rootfs`、`/dev`，镜像内无 `/etc`，故此镜像内没有 `/etc/fstab` 或 `/etc/init.d`。后续切换到的完整根树和 Flash 上当前配置 **缺失**。 |
| `/tmp`、`/etc` | **静态已证实**。 `nflasha3/initrd.img:/sbin/init` 的 `mnts` 表 VA `0x136b4`，在 VA `0x13718`、`0x13858` 分别有 `/dev/nflasha10 → /tmp`、`/dev/nflasha10 → /etc` 两条 vfat 记录。字符串文件偏移分别为源 `0x2d7e`、目标 `0x2d8d/0x2e84`、类型 `0x2515`、选项 `0x2e47`（`posix_attr`，位于 `batch_sync,posix_attr` 内）。两个记录的 flags 均为 `0xc0ed0490`（旧式 magic 加 `0x490`，具体标志见下文）。`main` 在 VA `0x9b50/0x9b56` 调用 `mount_partition`，后者在 `0x9266` 调用 libc mount。历史实机也记录两者为 nflasha10。 |
| `/tmp_network` 主路径 | **静态已证实**。 `usr_verified/lib/libInfraNetInitializer.so` 的 `executePartitionMount` 在 VA `0x33aa` 请求 `mount("none", "/tmp_network", "tmpfs", 0x490, "size=1M")`。字符串文件偏移 `0x3738/0x373d/0x374a/0x3750`，flags 字面量 VA `0x33e0`。`initializePartition` 请求以 `0777` 创建 `run`、`dhcpd` 子目录（VA `0x3570/0x358e`，字符串偏移 `0x3758/0x3769`），卸载调用 VA `0x3418`。具体标志见下文。 |
| `/tmp_network` 其他路径 | **静态已证实**。 `usr_verified/lib/libWlanAdjust.so` 的 `wlanLoadFirmware` 在 VA `0x9036`、`0x90d6` 分别有卸载及同参数挂载调用，flags 字面量 VA `0x9228`，挂载相关字符串偏移 `0xc097/0xc0a4/0xc0a9/0xc0af`，`0x90e2` 请求以 `0777` 创建 `run`。 `usr_verified/wifi-scripts/run_supplicant.sh:14–29`、`run_single_p2p.sh:14–20` 和 `wifi-test.sh:86–87` 另有条件性 tmpfs 挂载，命令未显式指定容量、mode 或 flags。 |
| 运行时归属与权限 | 历史 [R1 预检](R1_RUNTIME_PREFLIGHT.md) 记录 `/tmp_network` 为 `size=1024k`、根目录 root 拥有且为 `1777`，跨一次服务模式交接保留了文件。**推断**。该容量与两个库的请求一致；网络初始化或重配可改变挂载生命周期，Wi-Fi 还会清理自身子目录。**缺失**。正常开机、拍摄、网络切换及唤醒时实际执行者、有效 flags、根目录和子目录属主及 mode、调用者 umask、剩余空间和 inode 数、进程视角下的可见性。子目录的 `mkdir(0777)` 实参受 umask 影响；挂载参数未指定 `mode=`、`uid=` 或 `gid=`。 |

flags 的 Linux UAPI 位解码为 `0x400 = MS_NOATIME`、`0x80 = MS_DIRSYNC`、`0x10 = MS_SYNCHRONOUS`，合计 `0x490`。这两个启动请求均未显式置 `MS_RDONLY`、`MS_NODEV`、`MS_NOSUID` 或 `MS_NOEXEC`。实机最终 flags 及后续 remount 情况 **缺失**。

## SD 路径与文件系统层

| 对象 | 等级与证据 |
| --- | --- |
| 卡设备和槽位 | **静态已证实**。 `initrd.img:/dev` 有 root:root 的 `mmca/mmcb/mmcc` 及分区块节点（如 `mmca1/mmcb1/mmcc1`，镜像 mode `0777`）和对应 `*-char`。 `usr_verified/lib/libInfraMediaCommon.so` 有 `/dev/mmca`（文件偏移 `0x2653c`）、`/dev/mmcb`（`0x26740`）、`/dev/mmcc`（`0x267bc`）及三组分区名（`0x29e54/0x29e60/0x29e6c`）。`mcmn_drv_mmc_mount4sd`（VA `0x12f0c`）在 `0x12f2e` 对已有 fd 走驱动 ioctl，并在成功分支复制返回结构。**缺失**。实物槽 1/2 对应哪些节点、哪些设备属于其他控制器、介质写保护和拔插代际如何表达。镜像设备节点权限仅描述启动镜像。 |
| 原厂挂载协调 | **静态已证实**。 `usr_verified/lib/libInfraMediaMount.so` 中 `InfraMediaMountThread::Mount`（VA `0x5a58`）在 `0x5b26/0x5b52/0x5b5c` 调用 `mcmn_drv_open/setowner/getinfo`，并有状态、卸载和取消入口。 `usr_verified/lib/libInfraMediaDetect.so` 同时存在。`usr_verified/lib/libInfraFsys.so` 的 `Fsys_Mount`（`0x17180`）在 `0x174ee` 调用 `PrFILE_Mount`，另有 `0x175b6` 的 TNtfs 分支。**推断**。正常拍摄优先调查媒体组件与原厂卷 API 的协作。**缺失**。正常拍摄中的实际调用者、驱动所有权、各状态何时允许读写，以及是否为同一卡额外建立 Linux VFS 挂载。 |
| Linux 路径候选 | **静态已证实**。 `usr_verified/bin/common.src:5–14` 是 updater 公共文件，其中 `MS_MOUNT_POINT=/mnt`，vfat 选项为 `posix_attr,rw,nodiratime,noatime,shortname=mixed`，另有加 `sync` 的变体。 `usr_verified/bin/up.sh:184–190` 有 vfat 挂载实例，源是 `/dev/nflasha1`，目标为 `/tmp_updater/upmnt`。**缺失**。正常拍摄 SD 的 Linux 挂载路径、`/mnt` 或 `/media` 的适用性、实际 VFS options、uid/gid 与 mask。 |
| 文件系统支持 | **静态已证实**。 `nflasha3/vmlinux.bin` 含 vfat 初始化相关字符串（文件偏移 `0x35a662/0x35a695`）及 FUSE 初始化相关字符串（`0x35a7af/0x35a7b9`），initrd 有 `/dev/fuse` 字符节点。用户态 `libInfraFsys.so` 定义 `PFFAT32_ReadFATEntry`（VA `0x4160c`）、`PFDRV_EXFAT_GetBSSInformation`（`0x4e40c`）及 FAT32/exFAT 写入相关函数名（字符串偏移 `0xbafb/0xad11`）。**缺失**。Linux 原生 exFAT 注册、exFAT FUSE helper、实机当前文件系统表，以及 SD 在各拍摄状态实际采用哪条后端。FUSE 组件存在只证明有该框架的静态材料。 |
| 卷、路径与 I/O | **静态已证实**。 `libInfraFsys.so` 有 `Fsys_GetMountDrives`（VA `0x17dd0`）、`Fsys_GetDriveInfo`（`0x17e7c`）、`Fsys_GetDeviceInfo`（`0x18074`）、`Fsys_GetDriveLetter`（`0x182e4`）、`Fsys_GetVolumeLabel`（`0x1ae4c`）。`PFPATH_GetVolumeFromPath`（`0x48da4`）在 `0x48de4`按驱动字符选择卷，也存在回退到当前卷的分支。候选文件接口包括 `Fsys_Open/Write/WriteAndFlush/Close/Rename`（`0x1bfe4/0x18810/0x18b2c/0x183e8/0x19cc8`）、`PrFILE_fsync`（`0x20294`）、`pf2_sync`（`0x2d284`）。**缺失**。参数 ABI、实际盘符和分隔符、身份结构和句柄生命周期、替换及刷写语义。 |

## 进程权限与工具

- **静态已证实**。 `usr_verified/bin/im.elf` 是进程 ELF，`usr_verified/lib/viewUnified2.so` 是 DYN 共享库。二者的直接动态导入未见 `setuid/setgid` 族，init 的直接导入同样未见。启动镜像文件的 UID 57285、GID 1000 是 inode 元数据；`/sbin/init` 的模式是 `0555`。既有拍摄研究观察到 UI 宿主 `im.elf`，PID 163 仅适用于当次记录。 [UI 进程记录](astro_display/README.md)
- **推断**。UID 0 是启动链继承凭据的候选，进程和共享库仍可能经外部启动器或其他调用路径改变凭据。若 `viewUnified2.so` 在 `im.elf` 内运行，以宿主线程的实际权限判断 I/O。历史 root 服务 shell 的有效 capability 及可访问性只覆盖该 shell。历史 `1777` 在同一可写挂载且路径可遍历时允许通常的创建操作，sticky bit 限制删除或重命名他人文件，已有文件仍按自身权限检查。
- **缺失**。正常拍摄进程的 real/effective/saved/fs UID/GID、补充组、capability、umask、根目录和挂载视图，及目标路径的实际读、创建、写、替换权限。媒体库的 `setowner` 是驱动接口，其命名不足以判定 Linux 文件属主。
- **静态已证实**。 `libNetService.so` 文件偏移 `0x8d73f` 引用 `/bin/busybox killall`，`libWlanAdjust.so` 在 `0xc073` 也有相应调用字符串。脚本引用 `mount`、`mkdir`、`sync`、`insmod`，例如 `run_supplicant.sh:14–20`、`up.sh:23–24`、`wifi-scripts/start_dhd.sh:78–82`。镜像有 `/sbin/dosfsck`，启动 ELF 有 `/sbin/dosfsck` 和 `/sbin/mkdosfs` 相关字符串。历史服务 shell 证实 `insmod/rmmod` 链接 BusyBox，`df/stat` applet 当时缺失。当前 BusyBox 完整 applet 清单、`mount/sync` 命令的具体提供者及拍摄上下文 PATH **缺失**。 [R1 预检](R1_RUNTIME_PREFLIGHT.md)

## V0.5 设计影响和验收

1. **卡绑定**。以原厂介质枚举返回的就绪卷为调查入口。将物理槽和经验证的卷身份或挂载代际绑定到一次会话，并在读、暂存及发布边界重新核对。卷标和盘符可用于展示或查找；同名卷、同槽换卡、同卡重新挂载都需要单独判别。身份无法重验、句柄失效或槽位有歧义时停在只读或拒绝访问状态，保存失败时保持原绑定。
2. **路径**。`A7M3AST/ASTRO.CFG` 保留为卷根内的相对候选，目录名和文件名符合 8.3 形态。待验证原厂 API 的显式卷绑定和实际路径语法，并确认路径错误不会回退到当前卷。Linux 路径方案须先确认目标进程能看到预期 SD 挂载且身份匹配。
3. **提交与同步**。FAT32/exFAT 分别验证同卷暂存、短写、关闭错误、已存在目标的替换、缓存可见性、介质同步及正常重启复读。库内导出、shell `sync` 和启动 flags 都不足以确定原厂文件、目录更新、驱动队列与卡缓存的持久化边界。达不到条件的后端保留只读。实际保存需等待 E26 确认拍摄及写卡队列空闲窗口。 [SD 配置设计](STAGE2_SD_CONFIG_DESIGN.md)
4. **RAM 预算**。1 MiB 是库请求的文件系统总上限，网络文件、日志、页分配及 inode 共同约束有效空间。仅在目标上下文确认 tmpfs 身份、可见性和余量后使用；采用固定上限日志或内存环形缓冲，空间不足时停止追加。重配或重新挂载后废弃临时路径状态，避免回落到 `/tmp`、`/etc` 或未核验的底层目录。
5. **实机缺口顺序**。先在正常拍摄上下文只读核对进程凭据、挂载视图、文件系统类型、目录权限及空间；比较冷启、服务模式交接、Wi-Fi 切换和休眠唤醒。再验证无卡、单卡、双卡与换卡时的身份和就绪状态，最后按项目既有评审流程在专用测试卡上验证写保护、卡满、替换与同步边界。 [长会话要求](STAGE2_LONG_SESSION_REQUIREMENTS.md)
