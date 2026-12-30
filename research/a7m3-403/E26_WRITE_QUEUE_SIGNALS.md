# A7M3 4.03 · E26 写卡队列与空闲信号

**结论**　已静态定位静态照片录制器的等待链表、取队首与移除路径、MPR 写入及 flush 调用，以及原厂 PrFILE2 FAT/exFAT 文件接口。现有证据无法证明待入队工作、各槽下游在途写入和文件系统收尾均已完成，也缺少能与原厂拍摄及存储调度协调的提交窗口。V0.5 配置保存维持只读加载或 RAM 暂缓。E27 闸门保持关闭。

## 样本与位置

样本来自本地 4.03 提取目录的 `usr_verified/lib/`。哈希由主机 `shasum -a 256` 核对。以下字符串位置为文件偏移，代码与动态符号位置为 ELF 虚拟地址，Thumb 地址省略状态位，结构字段为对象相对偏移。用 `strings -a -t x`、`llvm-nm -DC`、`llvm-objdump -p` 和 `llvm-objdump --triple=thumbv7-linux-gnueabi -d` 核对。字符串引用按 Thumb literal load、PC 相加和日志调用交叉核验。附近导出符号名可能只是反汇编器用于标注距离的标签。

| 样本 | SHA-256 |
| --- | --- |
| `libObj.so` | `14280d24a3fef4e2c629dc15cd87d732e28cdcec4759c1fd195f14a10653f40e` |
| `libmpr.so` | `ab1df757108d123f403188e33b732bf0c8cded33ff29711417dca14c5ab883a5` |
| `libInfraFsys.so` | `1c029fe43479c2bd80422dcd5f15153a7bb5de820f9a94bdb92c09e119f1582f` |
| `libInfraMediaMount.so` | `0f1020a4d0cd25e19c21e7e07c8729466cf6afc1928b7d29d7a265fb571af13d` |
| `libInfraMediaCommon.so` | `bb481b96ffbce4032fe1a510deb14db2b361e4bfef2b2017e07603d0747d6cd3` |
| `../bin/im.elf` | `de26c4b208d9d4524a0d0e76474b626ddd5902a868c2b271d19ec1c7caffdbe5` |

## 等待队列、在途与完成

以下补充 [生产者与执行边界](E26_PRODUCER_EXECUTOR_CLOSURE.md) 中的字符串线索。

| 候选 | 静态已证实 | 推断与缺失 |
| --- | --- | --- |
| 等待队列计数 | `libObj.so` 在 `0x9b5872–0x9b5886` 对对象 `+0x1e0` 调用 `UtilList::GetCellCount`，并将返回值传给 `WriteStillCallWaitQueueCnt`（文件 `0xf66e74`）。`0x9ca180` 路径构造消息节点，`0x9ca1e4` 调用 `AddCellToList`。入队分支在 `0x9d1b84/0x9d1bac` 引用文件 `0xf6fe39/0xf6fe71` 的两条日志。 | **推断**可作为该等待列表积压的观察线索。**缺失**对象创建、代际、销毁、全部生产者、槽位范围和读侧同步契约。 |
| 取队首、执行和移除 | `0x9d1bce` 读相同列表计数，零值在 `0x9d1bd4` 转到 `0x9d1c70`。非零路径调用 `0x9ca230`，其中 `0x9ca240` 调用 `GetTopCellFromList`。取队首助手返回零时，`0x9d1bf2` 引用 `queue empty`（文件 `0xf6feb1`）。随后两个日志引用位于 `0x9d1bfc/0x9d1c16`，分别对应文件 `0xf6fee0/0xf6ff09`。执行分支调用 `0x9d1440` 后，经 `0x9d1c4e` 进入移除助手，`0x9ca32c` 调用 `RemoveCellFromList`。入队侧也存在走向 `0x9d1440` 而未走这两个入队日志分支的路径。 | **推断**该列表覆盖等待写调用的消息，并可能在部分工作已取出时仍计入该节点。**缺失**直接执行与下游交接的完整条件、全部取消和重试路径、待入队工作的观测，以及可安全读出的在途总数。 |
| MPR 写与 flush | `libObj.so` 在 `0x9c6ebc/0x9c702c` 调用 `MprIf::WriteStill`，在 `0x9c71ac` 调用 `MprIf::FlushWriteStill`。其中一条写调用路径检查返回码后，经 `0x9c6ee2` 等待事件，再查看事件计数和接收消息。对应 `libmpr.so` 的 `0x85ed3a/0x85edac` 分别通往 `FeaIf::WriteStill`（`0x5377ec`）和 `FeaIf::FlushWriteStill`（`0x53770c`），两者有间接调用及 `AsyncApiDone` 日志调用。 | **推断**请求返回、事件回执与下游完成需分开关联。**缺失**事件类别、请求和回执的身份匹配、最终媒体写入及错误传播。flush 是操作入口，当前没有已验证的只读排空契约。 |
| 完成日志 | `libObj.so` 的 `Cb_FlushWriteStillParam`（文件 `0xf6e94e`）引用点为 `0x9c93f4`，`Delayed Set Size Info`（文件 `0xf6fb58`）引用点为 `0x9d058a/0x9d08b0`。带 uniqueId 的 `write finished`（文件 `0x1047566`）引用点为 `0xc64642`。 | **推断**这些可作为回调与时间线的追查锚点。**缺失**同一次拍摄、同一槽、同一挂载代际下的关联，以及错误、文件关闭、目录或数据库收尾和介质缓存边界。单条完成日志无法满足排空条件。 |

## 挂载与 FAT 接口

| 路径 | 静态已证实 | 推断与缺失 |
| --- | --- | --- |
| 介质挂载状态 | `libInfraMediaMount.so` 的 `InfraMediaMountThread::Mount`（`0x5a58`）在 `0x5b26/0x5b5c/0x5ba6` 调用 `mcmn_drv_open`、`mcmn_drv_getinfo`、`SetStatus`。`SetStatus` 从对象 `+0x10` 起清零 20 字节，随后按驱动信息更新状态。`GetStatus` 在 `0x5792–0x579a` 将这 20 字节复制给调用方，完成后返回 0。 | **推断**可追查介质就绪和状态发布链。**缺失**字段枚举、快照有效性、槽位映射、跨睡眠/换卡稳定性及挂载代际。返回零只证实这段复制路径的返回值。 |
| 原厂文件系统 | `libInfraFsys.so` 有 `prfile2/PrFILE2_exFAT/…/pf_exfat_entry.c`（文件 `0x5e4f4`），以及 FAT12/16/32、exFAT 实现符号。动态导出 `pf2_fopen` `0x2ca7c`、`pf2_fwrite` `0x2cc6c`、`pf2_fclose` `0x2c8f0`、`pf2_rename` `0x2d01c`、`pf2_mount` `0x2ceb4`、`pf2_unmount` `0x2d300`、`pf2_fsync` `0x2cc4c`、`pf2_sync` `0x2d284`。在 `0x2cc50/0x2cc76` 可直接看到 `PFFILE_fsync/fwrite` 调用。写 wrapper 在 `0x2cc7a` 取回通过栈上传出的结果。`PFCACHE_FlushFATCache` 位于 `0x32978`。 | **推断**PrFILE2 是优先核对的原厂 FAT 路径。**缺失**短写与错误解释、句柄与线程所有权、文件和目录同步范围、底层刷写完成语义、同卷替换原子性与 FAT32/exFAT 的各自支持状态。 |
| 录制与介质层桥接 | `libObj.so` 动态依赖 `libmpr.so` 和 `libInfraFsys.so`。`libmpr.so` 导入 `Fsys_Mount/Unmount/GetMountDrives/WriteDirectFileAsync`，在 `libInfraFsys.so` 的导出地址依次为 `0x17180/0x17b28/0x17dd0/0x18e80`。后者还导入 `mcmn_drv_write/writeandflush/flush`。 | **推断**存在异步文件工作与介质驱动边界。**缺失**从某一照片请求到这些入口的完整调用链和每槽的最终完成信号。 |
| POSIX 路径对照 | `libObj.so` 有 `vfat`（文件 `0xd55c27`）及 POSIX `mount/umount/open/write/fsync` 导入。`libInfraMediaCommon.so` 有 `mount/write/fsync/rename` 导入。`im.elf` 的直接依赖清单无上述录制及文件系统库。 | **缺失**这些 POSIX 引用实际覆盖的媒体场景，以及从扩展上下文安全复用任一路径的证据。直接依赖清单也无法排除间接加载。 |

## 历史对照

- 扫描仓库 `tests/` 中的历史 `*.log`，并检查 E24B/E25 测试目录和文档、现有研究记录及本地 4.03 工作材料清单。可见日志以菜单、导航、owner、显示和恢复为主。E24B/E25 测试目录留有 ELF 和哈希等产物，未找到对应原始写卡时间序列，也未找到任何可将访问灯与上述队列、请求标识及槽位同步关联的结构化记录。
- [E24B](../../docs/A7M3_403_E24B_BULB_DRY.md) 的模拟 ON→OFF、双槽菜单恢复及原厂签名核对有历史记录，运行前提要求停止拍摄和写卡。[E25 实机记录](../../docs/A7M3_403_E25_DEVICE_TEST.md) 的旧版交互未通过，修订版待复测。E25 的在途字段属于菜单确认及后端回执。[信号字典](E26_SIGNAL_DICTIONARY.md)
- [原厂基线清单](../../docs/A7M3_403_STOCK_BASELINE_CAPTURE.md) 用访问灯、新文件及回放作为外部观察。灯灭后仍可能有待入队工作，短暂灯灭也可能落在写入间隙。既有 RAW 样本及分析可说明事后文件结果，缺少与内部队列和访问灯统一时钟的采样。[长会话要求](STAGE2_LONG_SESSION_REQUIREMENTS.md)

## E26 探针与 V0.5 提交条件

| 条件 | 放行所需证据 | 当前行为 |
| --- | --- | --- |
| 捕获空闲 | 同会话、同对象且新鲜的有效状态覆盖 S1/S2、曝光、自拍倒计时、整个间隔会话（含首帧前和帧间等待）。capture 查询的成功、参数有效和本机枚举要独立验证。 | 失败缺省、丢样、过期、矛盾或映射未核实均视为未知。原始零值、退出菜单或单次半按退出记录不足以放行。[B 门空闲门控](extension_menu/BULB_IDLE_GATE.md) |
| 原厂写入排空 | 在相关槽和挂载代际下，同时覆盖待入队、等待链表、出队后在途以及必要的文件、目录和介质收尾。能区分失败、取消和正常完成。 | 已知忙时阻止提交。链表空、访问灯灭或一次 flush 回执都不足以确认其余阶段。模型的 `CARD_PENDING` 与 `CARD_ACTIVE` 独立保留，有效位缺失时维持未知。[E26 主机模型](../../tools/e26_capture_model/model.py) |
| 可协调窗口与同卷绑定 | 已有原厂 I/O 所有者认可的调度或序列化契约，覆盖保存操作、发布前复核和新拍摄抢占，优先保证拍摄。复核槽位、卷身份及挂载代际、可写性，并将回执绑定到当前 epoch 和请求。 | 两次空闲快照和延时合并仍有检查后转忙的间隙。缺协调则只读或暂缓，RAM 内合并待保存偏好。换卡或身份不明冻结旧绑定并取消未发布请求。卡满或保存失败保留 RAM 与上次已确认值，故障排除后显式重试。只有已验证的同卷能力和成功回执才更新已保存值。对应 L03/L08。[SD 配置设计](STAGE2_SD_CONFIG_DESIGN.md) · [长会话要求](STAGE2_LONG_SESSION_REQUIREMENTS.md) |

## 后续取证

- **离线**　补齐 `+0x1e0` 列表的构造、销毁、所有修改者及锁/线程所有权。沿 `0x9d1440`、MPR 虚调用、事件注册与回调追踪请求 ID、槽位、失败和结束条件。追到 `Fsys_*` 对 PrFILE2 或其他后端的分派、媒体状态发布及驱动同步完成边界。用主机合成轨迹覆盖零队列且仍待入队、出队后仍在途、异槽重叠、换代和丢样，核对门控拒绝理由。
- **实机，须独立审查与机主授权**　先以原厂操作、访问灯录像、新文件和回放建立同一单调时钟时间线，记录对齐误差和丢样。随后才评审最小只读观察的对象寿命、跨核同步、开销及失效行为。需要覆盖单拍、连续/间隔、RAW+JPEG、双槽、取消后的排空和自然出现的错误。只有建立原厂协调窗口及恢复证据后，才独立评审专用测试卡上的 FAT32/exFAT 保存、替换、失败降级及正常冷启读回。Linux 侧停顿不能证明 RTOS 同步。[RTOS 同步审查](E26_RTOS_SYNC_REVIEW.md)
- **闸门**　E26 仍待验证捕获有效性、写卡排空和原厂协调。E27 保持关闭，真实 B 门接入及 RAW 对照仍需独立通过审查。

本轮为主机侧只读分析。没有连接相机、执行设备操作、写 Flash、使用 R3 专用产物或发布推送。主机默认 `strings -tx` 返回 `unknown flag: -tx`，已改用 `strings -a -t x`。工作目录缺少 Git 元数据，`git status` 返回 `fatal: not a git repository (or any of the parent directories): .git`。新增文件为本页，字符串引用扫描脚本位于 `/tmp`。
