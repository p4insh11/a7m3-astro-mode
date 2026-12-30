# A7M3 4.03 · E26 执行链闭合补证：捕获状态、写卡排空、跨域传输与逐帧消费者

**结论**　本轮补证把两条查询追到了模型字段、更新函数和通知入口，把录制等待表、MPR 异步入口、Fsys 队列与回调接成静态链，并记录了 Linux↔RTOS 的类型/ID 编码、UIPC ioctl 号、RTOS 分派表和通知校验函数。仍不能证明物理拍摄事件到状态发布的完整因果，也不能证明待入队/在途/文件系统收尾全部结束，或存在可协调的 RTOS 安全窗口。**E26 捕获观测与 RTOS 执行／同步均未确认，E27 闸门关闭，真实 B 门保持未验收。V0.x 先仅交付显示与 B 门模拟选项，两者仍按各自要求验收。**

## 样本与口径

在本地 4.03 提取树用 `shasum -a 256`、`llvm-nm`、`llvm-readelf`、`llvm-objdump` 及 `/tmp` 下的脚本只读核对。反汇编中 ELF 地址为各自虚拟地址，`av-cam.bin` 以文件偏移 0 映射 `0x635c6000`，Thumb 入口省略最低位。**已证实**仅指所列静态事实；**推断**、**缺失**单独标注。

| 样本 | SHA-256 |
|---|---|
| `usr_verified/lib/libObj.so` | `14280d24a3fef4e2c629dc15cd87d732e28cdcec4759c1fd195f14a10653f40e` |
| `usr_verified/lib/viewUnified2.so` | `f561a1e5fa0d10d55727dd4a10ced97c9613b698a40b489ff9317634485e5129` |
| `usr_verified/lib/viewUnified3.so` | `4ac371273333699402e47a23d7143b7303b8de8c3b5d469099f1341db9fd8b5c` |
| `usr_verified/lib/viewUnified4.so` | `5dba5a3e036e40b7d852af47cef917ee2a5b11bc100b901ff51207e527b32667` |
| `nflasha3/av-cam.bin` | `e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7` |
| `usr_verified/lib/libmpr.so` | `ab1df757108d123f403188e33b732bf0c8cded33ff29711417dca14c5ab883a5` |
| `usr_verified/lib/libInfraFsys.so` | `1c029fe43479c2bd80422dcd5f15153a7bb5de820f9a94bdb92c09e119f1582f` |
| `usr_verified/lib/libosal_uipc.so` | `0f1d9ff3f737b9eb8612d8d7ca9bd3b70dcc8285efa517c7e67001e351952229` |
| `usr_verified/kmod/osal_uipc.ko` | `db5247d77357903fe852947bd3c1f61520e1fe92405445808fedfd359e2bebcc` |

## 1. 捕获状态权威生产者／消费者链

### 查询→模型→参数键（静态）

| 环节 | 位置与事实 |
|---|---|
| `captureStatus` wrapper | `viewUnified2.so` `0x3dd51c`：构造 `ParamList`，经 `CmnModelAndTreeId::getCurrentStillRecModelId`（`0x3de328`，PLT `0x15f258`）取当前模型 ID，再调 `CmnViewModelIfWrapper::getModelInfo`（`0x2db39a`，PLT `0x15dff0`），实参 `r1=0x5b`；成功后经 `ParamList::get` 帮助函数（`0x161814`）取键 `0x260`，`0x16180c` 读回参数值（`[Param+0x10]`）。失败或缺参返回 0。 |
| `getSelfTimerStatus` wrapper | 同库 `0x296e72`：同一路径，`r1=0x15`，取键 `0x14c`；失败或缺参固定返回 2。 |
| 模型 ID 选择 | `0x3de328` 返回 `@M00F`（`0x640b87`）、`@M022`（`0x640b8d`）或 `@M05A`（`0x647994`），由 movie/panorama/slow-rec 条件分支选择；`libObj.so` 亦有同模型 ID 引用（`0x3e81b0`）。`modelStillRec.so` 与 `ModelStillRecToInstance`（`libObj` `0x6ff774`）的工厂和初始化字符串可见，但 `modelStillRec.so` 未在该提取树的 `usr_verified/lib` 中找到。 |
| 模型分派 | `0x2db39a → 0x39bd70`（`0x39bd5e` 可直接转 `viewManagerIf::getModelInfo@plt 0x15ebf4`）；`libObj` `viewManagerIf::getModelInfo 0x134808 → ViewManager::getModelInfo 0x8662e4 → 0x86af80`，经 `0x86aa2e` 查模型对象，再由 `0x862baa` 取对象 `+0x1c` 指针的虚表槽 `+0x2c`，命中 `0x13fae4`；该入口非 `r1==0x80000000` 时再取虚表槽 `+0x48` 进入 `0x6dd908`（按 `r1` 的跳转表，基址 `0x6dd92c`）。 |
| `captureStatus` 生产者 | 类型 `0x5b` 分支 `0x6df8fc`：`add.w r4,r4,#0x1a00; ldr r1,[r4,#0x24]` 读取**模型对象 `+0x1a24`**，构造 `ParamBase` 并以 `ParamList::add`（PLT `0x1049f8`）加入键 `0x260`，返回 0。 |
| 自拍生产者 | 类型 `0x15` 分支 `0x6de55c`：读取**模型对象 `+0x178`** 填键 `0x14c`，读取**模型对象 `+0x180`** 填键 `0x14b`，返回 0。 |

### 状态更新点（静态）

| 写入者 | 字段、规则与通知 | 调用来源 |
|---|---|---|
| `pvt_UpdateStsCapture` `0x71ebb4`（字符串 `0xece7a5`） | 写 `model+0x1a24`；当新值 `r5==3` 且旧值 `[+0x1a24]!=0` 时跳过写入和通知；否则写入并调 `0x1405d0(model, 0x5b)`。`0x1405d0` 置 `model+0x66=1` 并经 `0x10b1c2` 排队通知。 | 13 个调用点、9 个函数：`0x6ebfe8`（ActionObjectCaptureData，值 0）、`0x6ec630`（pvt_ActionObjectCaptureStartCmpEvt，错误 0／`COMP_RESULT==0xf000` 时 2）、`0x6fb7a4`（ActionObjectCaptureStartCmp，值 0）、`0x6fe230`（ActionExeTerminateSpinal，先 `0x720a64` 停止命令后值 0）、`0x6fe434`（model/STILL_REC 拓扑初始化，值 0）、`0x720a64`（pvt_ExeCaptureStopCmd，停止类别非 2 时值 3）、`0x720eb4`（pvt_ActionExeCaptureStop，值 0）、`0x723708`（pvt_ExeStillCaptureStartCmd，失败 0／成功 1）、`0x723c0c`（pvt_ActionExeCaptureStart 路径，失败 0／成功 1）。 |
| 自拍更新 `0x71e358` | 写 `model+0x178`，先按值调用 `0x71e1fc`/`0x71e2a0` 更新内部标志，再调 `0x1405d0(model, 0x15)`。 | 精确调用点：`0x723434`（值 1）、`0x723a68`（值 1）、`0x723a7e`（值 1）、`0x6ebdd4`（`Skip SelfTimer TimerStart` 路径传运行时值）。 |
| 消费者侧数值分支 | `viewUnified3.so` 导入两个 wrapper；辅助函数 `0x71186`、`0x711cc` 直接比较 `getSelfTimerStatus()==1` 与 `captureStatus()==0/2`（调用点 `0x7119a/0x711a2/0x711b0/0x711c2/0x711ee/0x711f8/0x71214/0x71226`）；`viewUnified4.so` `0xfd0ac` 读取 `getSelfTimerStatus()` 后与 1 比较。两库内这些调用者无直接 `BL` 调用者，属间接分派。 | 只证明这些静态比较存在；由于 `0x296e72` 缺省 2、`0x3dd51c` 缺省 0 与有效枚举可能混叠，不能据此证明本机空闲性。 |

### 闭合与缺失

- **可闭合（静态）**：wrapper→模型 ID→`ViewManager`→类型分派→`ParamList` 键 `0x260/0x14c`→模型字段 `+0x1a24/+0x178`→`pvt_UpdateStsCapture`/`0x71e358` 写入→`0x1405d0` 通知；`capture` 侧状态值 `0/1/2/3` 的部分内部转换规则已定位。
- **缺失**：物理 S1/S2、曝光起止、自拍倒数完成/取消到模型更新函数的触发链；`0x1405d0` 通知到 UI／模型树刷新及最终查询读者之间的线程和时效；`0/1/2/3` 等原始值在本机的外部枚举、有效位和失败缺省区分；`@M00F/@M022/@M05A` 各自对应的模型实例及对象生命周期；RTOS 通知（见第 3 节 `type 4/6` 校验函数）到这些模型更新者的实际绑定及接收任务。

## 2. 写卡队列／排空与文件系统收尾

### 队列与在途（静态）

| 环节 | 静态事实与范围 |
|---|---|
| `ObjStillRecorder` 分派 | `0x9d1ab0` 按消息 ID 分派：`MSGID_WRITE_STILL_CALL`（引用点 `0x9d1b58` 起）、`MSGID_WRITE_STILL_CMP`（`0x9d1bbe` 起）、`MSGID_FLUSH_WRITE_STILL_CMP`（`0x9d1c92`）、`MSGID_RECORD_IMAGE_CMD/CALL/CMP`（`0x9d1cc2/0x9d1d74/0x9d1e04`）、`MSGID_END_CONTENT_GROUPING_CMP`（`0x9d1f42`）、`MSGID_NUMBER_CONSUMPTION_EVT`（`0x9d205a`）。 |
| `+0x1e0` 等待表 | 入队 `0x9ca180`（节点复制消息、`AddCellToList@plt 0x1030ec`、记录 `AddWriteStillCallMsg queue cnt`）；取顶 `0x9ca230`（`GetTopCellFromList@plt 0x102ba8` 复制到临时结构）；移除 `0x9ca2e0`（`RemoveCellFromList@plt 0x100f20`）。计数读取 `0x101c1c`。 |
| `MSGID_WRITE_STILL_CALL` 直通与入队 | 先调用 MediaMgr 检查 `0x9d98c0(recorder+0xe4, msg)`；返回 1 时在 `0x9d1bb8` 直接调用 `0x9d1440` **绕过 `+0x1e0`**；返回 0 时在 `0x9d1ba2` 入队并记录计数。 |
| 队列上限判断 | `0x9d98c0` 先用 `0x9d688c`/`0x9d6910` 解析消息，再经 `0x9d9814` 算 “Total chain size”，与 `[MediaMgr+0x6a1c]` 比较，并调用 `0x9d4604`（对 MediaMgr `+4/+8` 两个对象经 `0x9d2a74` 求和）；日志格式 `[ObjStillRecorderMediaMgr] Total chain size %d, reg = %s`。仅当 chain size 超过阈值且 `0x9d4604>0` 时返回 0（入队），否则返回 1（直通）。 |
| `MSGID_WRITE_STILL_CMP` 排空循环 | 循环：读 `+0x1e0` 计数；非零则取顶、记录 `GetWriteStillCallMsg`、再次调用 `0x9d98c0`；返回 1 时记录 `ExecFunc_WriteStillCall` 并调用 `0x9d1440`，随后 `0x9ca2e0` 移除并继续；返回 0 时记录 `can't register`、释放临时结构并经 `0x9d1c70 → 0x9ce960` 收尾（该支路未观察到移除队首的调用）。取顶为空时记录 `writeStillCall queue empty`。 |
| 执行分支 `0x9d1440` | 调用 `0x9d095c`（`PreWriteStill`，含 `UniqueId` 日志）后按媒体类型：`0x4000` PSEUDO_MEDIA、`0x4200` AIR_MEDIA 调用 MediaMgr `0x9d4408/0x9d44f0`（PinActive/PinFlush），`0x4100` 仅记录并跳过，其余在 `0x9d1756` 转发给 `[rec+0x48]` 的虚表 `+0xc`（目标对象未闭合）。另一条 `MSGID_RECORD_IMAGE_CALL` 路径经 `0x9cc78c → RecordStill 0x9cacac` 调用 MprAcsr。 |
| MprAcsr 同步写/刷 | `WriteStill 0x9c6e54` 调 `MprIf::WriteStill@plt 0x105c94`（调用点 `0x9c6ebc`），返回 0 后在 `0x9c6ee2` 调 `EventHandlerWrapper::WaitEvent@plt 0x101cb0`，再查 `EventReceiver::GetEvtCount@plt 0x107440`；计数为 0 时在 `0x9c6eec → 0x9c6f4e` 返回 0 且不复制事件负载；非零才 `RecvEvent@plt 0x105078`、校验参数类型 `0x28` 并复制 `0x48` 字节（`0x9c6f2a`）。`WriteStillAsync 0x9c6fc8` 加锁后调用同一接口（`0x9c702c`），不等待事件。`FlushWriteStill 0x9c7144` 调 `MprIf::FlushWriteStill@plt 0x1024b8`（`0x9c71ac`）后同样等待；事件计数为 0 时在 `0x9c71dc → 0x9c723a` 返回 0，非零才复制 `0x14` 字节（`0x9c7216`）。**事件计数零也能返回 0，不能作为收到有效回执的证据。** |
| MPR 提交与回调 | `MprIf::WriteStill 0x85ed18/0x85ed3a → FeaIf::WriteStill 0x5377ec`；`FlushWriteStill 0x85ed8c/0x85edac → FeaIf::FlushWriteStill 0x53770c`。`FeaIf` 两个入口先经虚表 `+0x18` 预检，返回 0 时记录 `AsyncApiDone`（`0x86b36e`）并返回 9（拒绝）；通过时构造 `0x90`/`0xc` 字节参数，经 `0x508b4c` 和虚表 `+0x20` 提交，返回 0（仅表示接受异步请求）。`FeaCore` 回调分派 `0x519ef0` 中在 `0x519f6c-0x519f70` 调用 `MprMonCtrl::ConPutCbFlushWriteStill` 并以 `r3=8` 走虚表 `+0x1c`。 |
| Fsys/PrFILE2 异步 | `libmpr` 包装 `0x49376c` 调 `Fsys_WriteDirectFileAsync@plt 0x18c73c`（`0x49377e`）；请求块在 `0x490b34` 内构造（`0x64` 字节，`0x490cc4` 字面量 `0x48fc19` 填 `+0x5c` 回调，`0x490cd8` 把对象自身填 `+0x60` 上下文）。`Fsys_WriteDirectFileAsync 0x18e80` 未就绪返回 `0x80000010`；就绪向 `fsysDepAsync_Execute@plt 0x122f4`（定义 `0x257e0`）提交工作函数 `0x1d039` 和 `0x64` 字节请求。`0x257e0` 拒绝大于 `0x80` 的请求（返回 `0x80000088`）；节点池空时记录 `Warning: Queue full.` 并等待条件变量；入队节点 `+8` 存工作函数、`+0xc` 复制请求，返回 0。工作函数 `0x1d038` 调用 `Fsys_WriteDirectFile@plt 0x10ee8`，再以 `r0=req+0x60`、`r1=返回值` 调用 `[req+0x5c]`（`0x1d052`）；回调 `0x48fc18` 在 `result<0` 时映射错误（`0x48f898`，`r2=0x16cb`），否则取 0，再调用 `[context+0x1b4](errCd, [context+0x1b8])`（`0x48fc2a-0x48fc32`）。 |
| `Fsys_Flush` | `0x19388`：`0x19486` 调 `PrFILE_fsync@plt 0x11800`（或 `0x194ac` 的 NTFS 分支），随后在 `0x19498` 无条件调用 `pf2_buffering@plt 0x10364` 并只按后者返回值决定 0／`0x80000088`；前一个 `PrFILE_fsync` 的返回被覆盖。驱动边界仍为 `mcmn_drv_flush@plt`（调用点 `0x2945c`）和 `mcmn_drv_writeandflush@plt`（`0x29656`）；PrFILE2 文件/卷同步链沿用既有报告地址。 |

### 完成通知与“可静态确定的信号 vs 缺失”

| 候选信号 | 静态能证明什么 | 对安全窗口仍缺什么 |
|---|---|---|
| `+0x1e0` 计数／`queue empty` | 该等待链表某时点的积压或为空 | 正常路径可绕过该表直接执行 `0x9d1440`；链内可含已出队/未移除状态；无覆盖待入队、直通在途、异槽和文件系统收尾。 |
| `0x9d98c0` 的 chain size／`reg` 与 `0x9d4604` | MediaMgr 对某消息的链大小门限判断和队列持有情况 | 只针对 MediaMgr 内部对象，不是全局在途总数；阈值来源、所有写者和槽位覆盖未闭合。 |
| `MSGID_FLUSH_WRITE_STILL_CMP → FlushWriteStillCmp 0x9d0294` | 解析完成消息、`SetRemainCaptureCount`（`0x9d461c`）、通知 CntMgr `<FLUSH_WRITE_STILL_CMP>`（`0x9d03a8`）、通知 App `<MSGID_UNWRITTEN_STILL_IMAGE_COUNT_EVT>`（`0x9d048e`）、记录 `Delayed Set Size Info`（`0x9d058a`）、调用 PinFlush（`0x9d44f0`） | 这是特定 flush 回执/批次通知，不是跨槽、跨生产者、文件/目录/卡缓存的全局排空证明；回执来源仍依赖第 2 节回调链。 |
| `RecordImageCmp 0x9caa8c`、`WriteStillCmp 0x9ce960` | 分别有 CntMgr 通知与 `[RecordImageCmp] Delayed Set Size Info` 锚点；后者由 `MSGID_WRITE_STILL_CMP` 调用 | 每条报文/对象范围，缺取消、重试、异槽和文件系统最终状态。 |
| `MprAcsr` 等待事件与 `MprAcsr::WriteStill` 返回 | API 调用与事件计数路径 | 计数为 0 仍返回 0；事件路由、每项结果和槽位匹配缺失。 |
| `Fsys` 异步队列 + 回调 `0x48fc18` | 单次直写完成回到 MPR 对象 `+0x1b4` 回调的链路 | 无公开队列深度/排空标志；回调到 MPR 事件、再到 Obj 消息及请求 ID 的映射未闭合；不覆盖卷同步和介质缓存。 |
| “write finished uniqueId”（`0xc64642`） | 位于 `InfraStillPool.cpp` 的 `GetImage`/池函数 `0xc6424c`，由 `0xc77e94` 调用，是**图像池**锚点 | 不是卡写入或文件系统提交完成信号，不能用于排空判定。 |

**缺失总结**：没有静态可读的“全部写入槽在途总数/全局排空完成”字段；没有把 `+0x1e0`、MediaMgr chain、MPR 异步回调、Fsys 队列、PrFILE2 文件/卷同步和驱动缓存统一到同一照片/槽/挂载代际的契约；也没有与拍摄调度协调的提交窗口。因此写卡排空与安全窗口仍不能确认。

## 3. 跨域传输与应答、逐帧消费者

### Linux→RTOS 发送与序列化

- `libObj` 的消息发送器 `0xb10c84`：经 `osal_valloc_msg_wait@plt 0x106168` 分配缓冲，`0xb10bf0` 写头部并复制两段负载，最后在 `0xb10cf8` 调 `osal_snd_msg@plt 0x1078b8`；返回只来自本地发送接口，没有等待 RTOS 应答或关联回执。`libObj` 未在直接 `NEEDED` 中列出 `libosal_uipc.so`，其依赖 `libsencore.so` 的 `NEEDED` 含 `libosal_uipc.so`；实际运行期符号解析与装载绑定仍未在静态材料中闭合。
- 消息转换：`libObj` `0xaced80` 的消息表（M1 已记录入口 `0xacfbc4`、GOT `0x1271774`）→ 值转换器 `0xab5a70`。对 `0x410f` 生成的负载模板（`0xab5ae4`）：字节 0＝`0x05`，字节 2–3＝小端 `0x410f`，字节 4–7＝32 位值，字节 8＝由值 ID `0x59a/0x59b` 映射的 `0/1`；字节 1 未由该函数写入。`0xaa2cf8–0xaa2f38` 还可见同格式的消息构造函数（例如 `0xaa2e74`：字节 0＝`5`、ID `0x404c`、字节 8＝`2`；`0xaa2ea0`：ID `0x4081`；`0xaa2ec2`：ID `0x4092`；`0xaa2ee4`：ID `0x40d6`）。
- 用户态 UIPC `libosal_uipc.so`：`u_osal_snd_msg 0x25b8` 用 ioctl 号 `0x80000004`；`u_osal_snd_sync_msg 0x2604` 用 `0x80000005`（含回调再发 ioctl 的往返）；`u_osal_snd_sync_direct 0x26a8` 用 `0x80000006`；`u_osal_rcv_msg_tmo 0x26f4` 用 `0x80000007`；`u_osal_reg_msg_queue_cb 0x2748` 用 `0x80000008`；设备串 `/dev/uipc` 位于文件偏移 `0x5348`。上述函数对 ioctl 返回 `-1021`（`0xfffffc03`）重试，`-1` 时取 `errno` 取负；本地路径还出现 `0xfffffc00/01/02/04` 负码（具体含义未映射）。`osal_snd_msg 0x3c34`、`__osal_snd_sync_msg 0x3db0`、`osal_snd_sync_msg 0x3ec8`、`osal_rcv_msg_tmo 0x3ed8` 依 qid 位 15 分流：本地队列路径按消息字节 `[+5]&0x3f` 的优先级链队，`+0xc/+0x10` 为队列首尾；同步路径维护注册回调 `[q+8]`、计数与标志 `[q+0xc/+0xd]`，并在消息头置高位。具体队列回调与任务未定位。
- 内核模块 `osal_uipc.ko`（ET_REL，ARM 模式）：`__k_uipc_cdev_ioctl 0x5a8` 从用户复制 8 字节请求，清除命令最高位后要求编号 `<=0x10`，校验调用方/队列归属，再经重定位后的分派表调用处理函数；非法路径返回 `-22`（`0xffffffea`）。`__k_4u_snd_msg 0x3164` 要求 qid 位 15 为 0，按 6 位优先级把消息链入队列；`__k_4u_snd_sync_msg 0x3370` 在队列锁内调用注册回调；`__k_4u_rcv_msg_tmo 0x34e8` 带超时等待并从队列取消息。设备与 `av-cam` 的硬件/共享内存绑定未在静态材料中闭合。

### RTOS 侧分派、回传与通知校验

- `av-cam` 分派表 `0x64739ca0`：`0x142` 项、每项 16 字节，字段为 `u16 msgID@+0`、`u16@+2`、`setfn@+4`（Thumb）、`u32@+8`、`check@+0xc`（Thumb）；`+9` 字节在调用时作为参数/标记。查找器 `0x63bdf97c` 线性比较 `msgID`，失败记录日志并返回 `0xffff`。应用入口 `0x63be5850` 先调用 `entry+0xc`（`r0=payload`、`r1=byte[entry+9]`），再调用 `entry+4`（`r0=payload`），随后以 `entry+9` 调 `0x63be5734`；`0x63be58a0` 从消息字节 2–3 读小端 ID，减去 `0x4000` 后同时检查另一张按 ID 步长的分发表，再走同一路径。`0x63dc578c` 等初始化/恢复代码批量以 `0x4002…` ID 调用 `0x63be5850`。四个 M1 命令 handler（smoothing `0x63be0b91`、interval `0x63be0679`、AE lock `0x63be1d35`、S1 lock `0x63be259d`）都把 `strb/str` 写入固定基址 `0x645ff774` 的 `+0x830/+0xe8/+0x265/+0x294`，函数体未见显式锁或中断屏蔽，只有条件日志。
- RTOS→Linux 通知：`0x63be57e0` 构造延迟包（字节 0＝`1`、ID 在 `+2`、32 位值在 `+4`；ID 为 `0x40bd` 时走特殊分支，否则经 `0x63d3e670 → 0x63926718` 发送）；`0x63dc5714` 构造字节 0＝`6`、ID `0x2051/0x2056` 的包并经同一发送入口。表中没有请求 ID 匹配字段，handler 也不返回应用级应答；请求/应答的序列绑定缺失。
- Linux 侧校验/解析函数（静态字节比较，具体接收注册未定位）：`0xaa2f3c` 要求字节 0＝6、ID `0x2035`（标签 `NID_GOLF_BG_EST_COMP`）；`0xaa2f78` 要求类型 6、ID `0x202d`（`NID_STILL_UNLOCK_COMP`）；`0xaa2fb4` 要求类型 6、ID `0x202b`（`NID_STILL_LOCK_START`）；`0xaa2ff0` 要求类型 4、ID `0x1001`（`NID_START_EXPOSURE_NOTIFY`）；`0xaa3024` 要求类型 4、ID `0x1000`（`NID_CAPTURE_START_NOTIFY`）；`0xaaeb00` 要求类型 4、ID `0x101d` 并检查参数类型 `0x200a` 后把 `0x100f` 参数转为值（标签 `NID_CAPTURE_CANCEL_NOTIFY`）；`0xab10a0` 要求类型 6、ID `0x202e` 并检查 `0x200a/0x101b`（标签 `NID_CAPTURE_START_NOEVENT`）；`0xab1140` 要求类型 6、ID `0x202c`。失配时记录静态字符串并返回 4，匹配返回 0。Linux 接收循环与这些函数的绑定、以及 `0x63926718` 到 UIPC/共享通道的具体实现仍缺失。

### 逐帧消费者与命令侧差异

- `av-cam` 函数 `0x63b0822c`（由 `0x63b05a1c` 与 `0x63b05b7e` 两个上级流程调用）在 `0x63b0830a` 经 `r8`（`0x647538b4`，由字面量 `0x63b08d14` 计算）加载槽 `0x6475538c` 得到 `r5=0x6433dc40`（槽值由 `0x63b08d1c` 字面量偏移 `0x1ad8` 相加）；随后 `0x63b0862e` 读取 `[r5+0x830]`，并在 `0x63b086da/0x63b08702/0x63b08790/0x63b0879c/0x63b087f8...` 读取 `+0x830/+0x831/+0x833/+0x834/+0x81e...`。`0x6433dc40` 在镜像文件中是零填充的独立全局块（文件偏移 `0xd77c40`），另一个指针引用位于 `0x64707ec8`。
- 命令侧基址由 handler 计算为 `0x645ff774`（`0x645ff774`；字段写入 `+0x294/+0x830/+0x265/+0xe8`），同为镜像内零填充的独立全局块。复制点 `0x63b9aac4–0x63b9aaf2` 从 `[r5]` 对象的 `+0x294/+0x830` 复制（含覆盖字节减一）到另一个上下文对象的 `+0x418/+0xb49`，**并未写到 `0x6433dc40+0x830`**。因此“命令侧状态→逐帧消费者”仍无静态数据流闭环；`0x6433dc40` 的写入者、与命令对象的别名/拷贝关系及逐帧触发任务均缺失。字段偏移相同只能作为定位依据，不能当作同一对象。

## 4. RTOS 执行域与安全窗口的静态边界

- **已知资料**：现有报告只给出 Linux 域 `stop_machine`/CPU mask 与 Linux 读回；未闭合 RTOS 任务、核归属、中断/延迟工作、排空静止、双向指令一致性和恢复契约。E27 前置条件为 E25 修订版整体验收通过、E26 观测与 RTOS 两项各自通过并经评审、机主明确授权本次 RAM 启停；当前 E27 闸门关闭。
- **新增静态线索**：
  1. `av-cam.bin` 为固定基址 `0x635c6000` 的 ORIL 镜像：偏移 0 为 ARM 复位跳转 `b 0x635c6030`，偏移 4 为 `ORIL`，`+0x0c..+0x2c` 有 9 个入口/数据指针；`0x635c6044` 等入口为 ARM 指令（如 `push`/`blx 0x635e2c28`），而应用 handler（`0x63be0b91` 等）与逐帧代码（`0x63b0822c`）为 Thumb。镜像内**混合 ARM/Thumb 状态**是明确的静态事实，R4 的混合指令/分支窗口风险不能仅靠 Linux 侧排除。
  2. RTOS 含 ITRON 风格内核诊断字符串（文件偏移 `0x8e6f26–0x8e712a`：Alarm Handler、Cyclic Handler、Event Flag、Semaphore、Task、Mail Box、Message Buffer、Memory Pool 等），且 `0x63be5770` 在通知发送附近调用 `0x635e32dc/0x635e32c0`（Id 0x17 的内核等待/释放类接口）。未见可静态定位的任务表、核/中断向量归属或暂停/静止确认接口；`0x63be58a0`、`0x63be5850` 等分派入口也未见静态任务上下文。
  3. 共享状态写入无可见锁/原子保护，且命令状态块 `0x645ff774` 与逐帧块 `0x6433dc40` 分离，二者均不能证明与任何任务/中断互斥。`0x9d1ab0` 队列与 Fsys 异步链均为 Linux 域；即使排空也不覆盖 RTOS 取指者。
- **仍需实机只读证据（须独立审查与机主授权）**：目标 RTOS 任务、核、ISR/延迟工作清单及可达性；覆盖所有取指者的暂停/静止确认接口与部分完成退出边界；正反方向的指令侧可见性（I/D cache、屏障、跨核）与恢复生效；原厂上下文下捕获/自拍生产者字段的有效位、枚举、代际、线程和时序；相关槽/挂载代际下的完整写卡排空与完成回执；与独立外部标签（访问灯、文件、录像、界面）单调时钟对齐并记录丢样、最短可辨窗口及误差；以及 E26 观测/RTOS 两项通过评审和 E25 整体验收、机主明确授权后，才可进入 E27 真实启停与 RAW 对照。

## 本轮范围

本轮仅做主机侧离线静态分析：未连接相机、未执行设备操作、未写 Flash、未套用 R3 专用产物、位置或命令、未发布或推送。工作目录无 Git 元数据，`git status --short` 返回 `fatal: not a git repository (or any of the parent directories): .git`。仅新增本页；反汇编和查询脚本位于 `/tmp/e26_chain/`。
