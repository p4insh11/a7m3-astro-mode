# A7M3 4.03 · E26 捕获状态生产者与 RTOS 执行者静态闭合清单

**E26 捕获观测与 RTOS 执行／同步均未确认，E27 闸门关闭，真实 B 门保持未验收。V0.x 先仅交付显示与 B 门模拟选项，两者仍按各自要求验收。** 参见 [RTOS 同步审阅](E26_RTOS_SYNC_REVIEW.md)、[信号字典](E26_SIGNAL_DICTIONARY.md)和[离线准备](E26_E27_OFFLINE_PREP.md)。

## 样本与证据口径

在本地 4.03 提取树以 `shasum -a 256`、LLVM 的 `llvm-nm`、`llvm-readelf`、`llvm-objdump` 和 `strings -t x` 只读核对。路径均相对于提取根。

| 样本 | SHA-256 |
|---|---|
| `usr_verified/lib/libObj.so` | `14280d24a3fef4e2c629dc15cd87d732e28cdcec4759c1fd195f14a10653f40e` |
| `usr_verified/lib/viewUnified2.so` | `f561a1e5fa0d10d55727dd4a10ced97c9613b698a40b489ff9317634485e5129` |
| `nflasha3/av-cam.bin` | `e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7` |

`libObj.so` 和 `av-cam.bin` 与 M1 记录的样本哈希一致。下文区分 ELF 虚拟地址、镜像映射地址、对象内偏移与明示的字符串文件偏移。Thumb 函数指针最低位为 1 时，指令入口用偶地址。按 ELF `PT_LOAD` 作地址与文件偏移换算。证据分为 **静态**、**历史实测**、**推断**、**缺失**。静态日志名只证明文本存在，导入／导出匹配只证明存在候选提供者。宿主作用域及未解析强符号见[兼容矩阵](STAGE2_ELF_COMPAT_MATRIX.md)。

## 捕获状态生产者候选

| 状态及候选 | 位置与证据 | 可确认范围与缺口 |
|---|---|---|
| 捕获查询与模型填参 | **静态**。 `viewUnified2.so` 导出 `CmnViewModelWrpStlRecCapture::captureStatus()`，入口 `0x3dd51c`，在 `0x3dd538` 请求当前 still-rec 模型类型 `0x5b`，成功后取 ParamList 参数 `0x260` 并销毁列表。查询失败或缺参返回 0。 | wrapper 是读侧。0 与上游已知 idle 值碰撞。**缺失**本机枚举、`0x260` 填参分支及其上游写入者、有效位、线程及对象生命周期。参见[捕获守卫](extension_menu/BULB_IDLE_GATE.md)。 |
| 自拍查询与模型填参 | **静态**。同库导出 `CmnViewModelWrpStlRecSelfTimer::getSelfTimerStatus()`，入口 `0x296e72`，调用点 `0x296e8e`，类型／参数 `0x15/0x14c`，失败或缺参走 `0x296ea8` 返回 2。 | **缺失**状态对象和 `0x14c` 写入者、倒数 tick、取消与完成分支、查询有效性及本机映射。2 保持原始值。 |
| 两个查询的共用边界 | **静态**。同库 `CmnViewModelIfWrapper::getModelInfo`（`0x2db39a`）经 `0x39bd70` 进入 `0x39bb68`，默认转发分支在 `0x39bd5e` 调用 `viewManagerIf::getModelInfo@plt`。后者动态重定位槽 `0x8e5a54` 为未定义导入，`libObj.so` 有同签名导出 `0x134808`。 | 证明本地存在可匹配转发边界。**缺失**实际装载绑定、当前模型对象的间接分派目标、参数填入到状态写入的完整数据流。 |
| 曝光进出与通知转换 | **静态（字符串）**。 `libObj.so` 文件偏移 `0xfe9642`、`0xff0d9e` 为 `CamMsgConv` 的 `TYPE_CAP_NOTIFY(NG)` 下 `NID_CAPTURE_START_NOTIFY`、`NID_CAPTURE_CANCEL_NOTIFY`，`0xff1cd4` 为 `TYPE_PARAM_NOTIFY(NG)` 下 `NID_CAPTURE_START_NOEVENT`。 | **推断**是通知接收及异常分支的逆查入口。**缺失**对应正常分支、实际消息来源、曝光起止与取消的权威发布者、状态回写、拍摄启动计数。日志中的 START 和 CANCEL 各自需与物理曝光边沿对齐。 |
| 自拍倒数与取消动作 | **静态（字符串）**。 `libObj.so` 文件偏移 `0xec2f93` 有 `Skip SelfTimer TimerStart`，`0xecfc5e` 有 `pvt_ActionExeSelfTimerCountDownCancel`，`0xeceed6` 和 `0xecef1a` 对应 `ObjCameraAgent::MSGID_AUTOCOMPOSE_SELFTIMER_CANCEL_CMD` 的失败和发出日志，`0x101802f` 有 `m_IsSelfTimerReqStatus:%s`。 | **推断**是请求、动作和取消回执的不同锚点。**缺失**各字符串的调用引用、状态字段偏移、写入条件、与模型参数的关系，以及倒数完成到曝光的交接。 |
| 间隔会话与等待 | **静态（M0）**。 `libObj.so` ELF `0xa381d0/0xa3825e` 附近为 Sgate1 End Judge／WAIT LOCK_COMP 分支，`0xa381e0` 调用 `0xb0a6dc` 读互斥保护的 `+0x18`。 `0xb0aa76` 写 `+0x1bc`，`0xb0aad8` 查 `+0x1fc`，`0xb0aab6` 写 `+0x1dc`。 `m_IsIntervalRecStartLockWait` 和 `m_IsIntervalRecStartReleaseStateWait` 是文字锚点，成功支路构造 `0x404c`。 | 可定位 Linux 等待分支及字段访问。**缺失**各字段的确切身份与全体写入者、锁保护范围、首帧前和帧间的区别、取消和末帧后的生命周期，以及与 RTOS interval-exec 的对应关系。见[M0/M1](interval_metering/README.md)。 |
| S1/S2 与输入 | **历史实测**。E24 半按退出曾伴随 owner 换代和旧草稿取消，该次未观察到事件 15。M1 事后服务快照 interval exec=0、S1 lock=2。**静态**。RTOS 有 S1 AE lock 命令状态和 capture context 副本，见下表。 | **缺失**物理 S1/S2 按下、保持和释放的有效发布者，及信号与锁枚举的映射。两个快照值只适用于该次采集时点。菜单事件属于菜单对象生命周期。 |
| 静态照片写入队列 | **静态（字符串）**。 `libObj.so` 文件偏移 `0xf66e74` 有 `WriteStillCallWaitQueueCnt`，`0xf6fe39/0xf6feb1/0xf6fee0/0xf6ff09` 分别可定位 `ObjStillRecorder` 增加队列、队列为空、取消息、执行写调用的文本；`0x1047566` 有按 uniqueId 记录的 write finished 文本。 | **推断**存在可区分入队、取出与完成的追踪点。**缺失**字符串引用地址、队列对象字段和同步方式、尚未入队及已出队在途的覆盖、完成通知与该队列及具体拍摄的关联。空队列文本的出现条件仍待证明。 |
| 媒体写入与最终排空 | **静态**。 `libObj.so` 导入 `MprFileIf::WriteAndFlush`，声明依赖 `libmpr.so`，且文件偏移 `0xf6faab` 有 `ObjStillRecorder::MeasurementFileWrite` 的同名错误日志。 `libmpr.so` 导出同签名方法 `0x85e686`、Core 方法 `0x869d0c`，并导入 `Fsys_WriteAndFlush`。**历史参照**为访问灯、文件出现和回放。 | 符号关系给出向下追踪切入点，当前日志指向测量文件路径。**缺失**正常照片写入调用链、RAW/JPEG 等所有关联保存工作、最后完成和介质提交的权威信号。灯灭与队列空均可能发生在收尾之前。 |
| 聚合 idle 候选 | **静态（项目源码）**。E25 的 `ACTIVE`、owner、回调计数与模拟 revision 属菜单。主机模型用合成的有效位、活动位、epoch、generation、序号、单调时间和拍摄启动计数做一致性分类。 | **缺失**真机聚合发布者、跨对象时间一致性、启动计数和防止检查后转忙的契约。忙碌可重叠，缺失或冲突归未知。idle 候选仅用于分类。见[信号字典](E26_SIGNAL_DICTIONARY.md)及[主机模型](../../tools/e26_capture_model/model.py)。 |

## RTOS 执行者与同步载体候选

M1 已记录 `libObj.so` 发送侧 `0xae6830 → 0xaced80 → TBH 0xacfbc4 → GOT 0x1271774 → 转换器 0xab5a70`，及 `0xae6846` 发消息。转换端记录进入的消息 ID `0x76ec/0x75e6`，值 ID `0x59a/0x59b` 映射至 payload 字节 0/1，枚举业务含义待定。下表 RTOS 地址均沿用同哈希 M1 记录的映射基址 `0x635c6000` 和分派表 `0x64739ca0`，handler 保留 Thumb 指针形式。见 [M1 静态轨迹](interval_metering/M1_trace.txt)。

| 候选对象 | 静态位置及可确认角色 | 执行域与同步缺口 |
|---|---|---|
| smoothing handler | `0x410f SET_CAP_AE_SMOOTHING`，表项 `0x6473abc0`，handler `0x63be0b91`，命令状态 `0x645fffa4`。 | 与 Linux 转换端命令号匹配。缺实际投递、接收、确认及消费时序。相邻四个采样字节未分配语义。 |
| interval-exec handler | `0x4133 SET_INTERVAL_REC_EXEC_STATE`，表项 `0x6473add0`，handler `0x63be0679`，状态 `0x645ff85c`。 | 命令侧执行状态候选。缺 Linux 发送者到该 handler 的链路，以及会话中每次转换的时效与所有权。 |
| AE lock handler | `0x40a8 SET_AELock_MODE`，表项 `0x6473a5a0`，handler `0x63be1d35`，状态 `0x645ff9d9`。 | 命令侧模式候选。缺模式枚举、读取者与锁请求／完成语义。 |
| S1 AE lock handler | `0x40d5 SET_S1AELock`，表项 `0x6473a850`，handler `0x63be259d`，状态 `0x645ffa08`。 | 命令侧锁状态候选。缺物理输入、锁状态与曝光调度的因果链。 |
| capture context 复制与疑似逐帧消费者 | `0x63b9aac4..0x63b9aaf2` 复制 S1 与 smoothing 到 `+0x418/+0xb49`。独立覆盖字节 `0x6468e7c7/0x6468e76f` 非零时用值减一。疑似逐帧读取 `0x63b0862e` 经 GOT `0x6475538c` 使用 `0x6433dc40`，命令侧基址为 `0x645ff774`。 | 复制与读取各有静态定位。**推断**逐帧角色。相同字段偏移不能定对象身份，缺基址的构造／赋值、别名或拷贝链、调用任务及逐帧触发。 |
| Linux 队列与 UIPC 接口 | `libObj.so` 动态导入 `osal_snd_msg`、`osal_snd_sync_msg`、`osal_rcv_msg_tmo` 及队列回调注册函数。`libosal_uipc.so` 导入 `open/ioctl`，文件偏移 `0x5348` 有 `/dev/uipc`。`osal_uipc.ko` 有本地 `__k_uipc_cdev_ioctl` 符号 `0x5a8` 与 `__k_uipc_dispatcher` 文本。 | **推断**为 Linux 侧队列／设备边界候选。尚缺目标命令的调用与设备绑定、对端任务、共享缓冲或邮箱、所有权与可见性、反向通知及应答。同步发送 API 的名称无法说明其等待的是哪一级完成。 |
| 任务、核、IRQ 与安全窗口 | **缺失**已归属的任务注册、核亲和、中断及延迟回调清单，也缺覆盖全部取指者的静止确认。**历史实测** Linux 停机与读回分别只覆盖已记录的 Linux 域。 | 需证明正反两个方向的执行排除、禁止重入和新拍摄、指令侧可见性及恢复生效。Linux 互斥、菜单 idle 或 Linux 读回均不足以判定 RTOS 窗口。 |

## 闭合路线

### 静态与主机侧

1. 对两个查询追到实际模型分派，逐个交叉验证动态导入、重定位、宿主候选、虚表和 ParamList 写入。将类型/参数对与生产者字段关联，记录所有写入、成功／有效和缺省分支、对象代际、获取及释放上下文。缩小候选时保留间接调用和无符号段。
2. 对 `CamMsgConv`、自拍及 `ObjStillRecorder` 的字符串建立引用图。先换算文件偏移再核对 PC 相对加载及控制流支配，分别追正常、取消、失败和完成分支。将 `uniqueId`、等待队列、在途对象及媒体完成串成每次拍摄的时序，验证取出与最终完成之间的空档。把 `MeasurementFileWrite` 与普通照片路径分别核对。
3. 对 M0 对象内四个偏移交叉检查构造、锁保护、写入及消费。用命令号、负载宽度、方向、端点注册和回执关联 Linux 转换、传输及 RTOS 分派。分别追 `0x6433dc40` 与 `0x645ff774` 的来源、生命周期与复制方向。组件间同名符号、字符串及同偏移仅作为定位依据。
4. 从 `av-cam` 分派反查任务注册、调用者、ISR 与延迟工作，按执行域记录可达性、静止确认范围、重入排除、跨核可见性及恢复契约。将静态不能判定的时序和错误行为列为未确认。主机回放覆盖默认值碰撞、重叠活动、跨代、缺样、排空尾部和检查后启动。本轮既有模型 11 项测试通过，输入与结论限于主机模型。

### 实机取证须独立审查并取得机主授权

- 先在原厂模式以外部录像、访问灯和文件为独立时间标签，覆盖 S1 保持／释放、S2、普通曝光起止、自拍取消／完成、间隔首帧前与帧间等待、取消或末帧后的写卡排空。重复各转换，记录失配、重叠活动、采样间隔、最短可辨窗口、对齐误差及丢样。
- 经审查后仅从已验证的原厂上下文或一致性发布源观察，核对查询成功、有效位、本机枚举、epoch、对象代际和生产者时序。用独立标签对齐最后完成和检查后新拍摄。缺样、失效、冲突或过期保留未知。
- RTOS 需独立证据关联实际任务、核和中断的执行边界，验证排空和静止确认、两个方向的指令一致性、恢复生效及部分完成时的退出。前置条件仍为 E25 修订版整体验收、E26 两项均通过且经评审，以及机主明确授权本次 RAM 启停。证据不足则维持闸门关闭。

## 本轮范围

本轮未连接相机、未执行设备操作、未写 Flash、未套用 R3 专用产物、位置或命令、未发布或推送。现成 M1 轨迹重跑因本机 Python 报 `ModuleNotFoundError: No module named 'capstone'` 而未执行，相关映射引用同哈希的既有 M1 轨迹，其余核对由 LLVM 工具完成。工作目录无 Git 元数据，`git status` 报 `fatal: not a git repository (or any of the parent directories): .git`。工作区仅新增本页。
