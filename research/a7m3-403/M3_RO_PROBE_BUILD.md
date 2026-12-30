# A7M3 4.03 M3 只读探针主机构建

本次交付独立 ARM Linux P1 探针、日志检查器及主机测试。P2 的 RTOS、内核和冷启字段还缺同代、可审查的只读来源，检查器逐项给出未确认原因。本次仅在主机开发、构建和验证。实机步骤待机主授权，E27 保持关闭，既有 Lim28 写入拒绝继续有效。

## 产物和复现

- ELF [tests/m3_ro_probe/m3_ro_probe.elf](../../tests/m3_ro_probe/m3_ro_probe.elf) 为 15,312 B。SHA-256 为 `8d5253c952324795901a20f454bb809cd12029288e49bc43181c772f1a91c9ce`。
- ELF 文件、`.text + .rodata` 及 `.bss` 的主机审计上限分别为 16 KiB、7 KiB、96 KiB。实测分别为 15,312 B、6,924 B、94,880 B。独立进程使用现有 ARM EABI 加载器和 `libc.so.6`。无注入 blob、TEXTREL 或可执行栈。
- 旧版 ELF 与原 SHA 文件备份在 `/tmp/m3_ro_probe.pre-staging-review.elf` 和 `/tmp/m3_ro_probe.pre-staging-review.SHA256.txt`。
- 两个独立输出目录使用相同 4.03 `libc-2.11.2.so` 和 LLVM 构建，`cmp` 与 SHA-256 均一致。探针只以 `O_RDONLY` 打开目标描述符，唯一输出调用为 `write(1, …)`。

```sh
tools/m3_ro_probe/build.sh /tmp/m3-ro-a /absolute/path/to/extracted/rootfs_lib
tools/m3_ro_probe/build.sh /tmp/m3-ro-b /absolute/path/to/extracted/rootfs_lib
cmp /tmp/m3-ro-a/m3_ro_probe.elf /tmp/m3-ro-b/m3_ro_probe.elf
shasum -a 256 /tmp/m3-ro-{a,b}/m3_ro_probe.elf
(cd tests/m3_ro_probe && shasum -a 256 -c SHA256.txt)
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/m3_ro_probe -v
```

23 项 M3 测试全通过，覆盖目录绑定、缺少 VmFlags 降级、看门狗保留部分日志以及 smaps 预算。211 项既有 unittest 中 210 项通过、1 项跳过。5 个独立回归脚本通过。

## P1 运行期字段

| 字段组 | Linux 锚点和验证 |
|---|---|
| 会话 | E29 的 PID 163、`im.elf` 和 `/proc/163/stat` 启动 tick。核对 `viewUnified2.so`、`CautionConfig.so`、`libObj.so` 的固件文件长度及 FNV-1a 指纹，对同一文件描述符在本进程做临时私有 PROT_NONE 映射，取得设备号与 inode，逐个对照目标 smaps 中的文件映射。记录范围、偏移、来源和 VmFlags 指纹。 |
| 原厂根和双槽 | `viewUnified2.so+0xa673dc` 的头和子表校验沿用 E29，原厂根选择为根 `+0x18`。事件槽 `+0x87b6f8 → +0x21fd8f`，渲染槽 `+0x8d5644 → +0x58308d`。启动和退出各做两次只读核对。与物理 SD 双槽无关。 |
| owner 和 view | owner vptr、次 vptr 和类型码对应 `+0x87b600`、`+0x87b778`、`0xaadca2c7`，候选 `+0x184` 必须引用同一原厂根。候选数恰为 1 时采 `+0x130/+0x134/+0x138/+0x13c` 和 `+0x155`，分别对应 mode、类、页、行和条件保存候选字节。 |
| widget | 独立 vptr `+0x8d5498`，候选 `+0x181ac` 必须引用原厂根。读取 `+0x1c8` 起计数及类、页、行缓存。与 owner 只共享根证据，归属关系未确认。 |
| manager | `viewUnified2.so+0xa61c18` 的 vptr 候选仅在落入已验证 viewUnified2 模块映射时以模块偏移输出。条件保存和 vptr 都不能确认实际调用。 |

读取目标内存前，探针要求 smaps 给出 VmFlags。匿名候选须为可读、私有、无文件设备或 inode 的普通匿名区或堆。拒绝 `io/pf/mm/ht`，只采 pagemap resident 页，每批至多 64 页，每轮最多检查 8,192 个虚拟页（32 MiB）。viewUnified2 根的 RW PT_LOAD 零填充尾段必须与已验证文件段相连，且范围恰为模块 +0xa62000 至 +0xa8e000。该段排除在对象扫描之外。根和槽均须位于已核验的模块映射，槽目标还须落在可执行 VMA。对象地址、签名和原厂根双读一致才发有效样本。重定位先清空旧候选，逐批前后重验会话和映射，批次间至少休眠 2 ms。用户态检查和读取之间仍有竞争窗口，同址同身份 ABA 可能漏检。

### 4.03 内核能力与负载

本地 `extracted/nflasha3/vmlinux.bin` 的 SHA-256 为 `13649dc02443d761df58ba2745171acb089f7865c12fd384df1191e2c45c5cd6`。ASCII 静态检查在文件偏移 0x2c9028 找到 `Linux version 3.0.27_nl-rt106+`，在 0x356cd7/0x356d07/0x357061 找到 `Size:`、`Pss:`、`smaps`，在 0x356fdf/0x356fe9/0x356ffd 找到 `pos:`、`flags:`、`fdinfo`，在 0x357041 找到 `mountinfo`。整个镜像没有 `VmFlags` 或 `mnt_id` 字面量，现有静态材料无法确认厂商是否回移植了这两项能力。

启动时先读取首个 VMA。smaps 打不开或首个 VMA 没有 VmFlags 时，在打开 mem/pagemap 和计算三库指纹之前记录 `M3_UNCONFIRMED smaps_unavailable` 或 `M3_UNCONFIRMED vmflags_unavailable`，子进程退出 3。后续 VMA 缺字段同样禁止继续读取，采样开始后丢失映射证明则停止。检查器只接受紧随 `M3_BEGIN` 的能力终末标记，返回未确认并退出 2。4.03 上应预期只得到能力诊断。日志通过目录和文件描述符校验 tmpfs、设备号和 inode，无需 `fdinfo mnt_id`。

支持 VmFlags 的环境把普通快照节流至约 1 Hz，约 10 s 重定位。每约 10 s，完整 smaps 读取上限为 96 次、50,000 行、累计 400 ms，每次另计 10 ms 时钟取整裕量。先到达的上限终止采样，因此一个窗口最多完成 40 次检查。150 s 内按最多 16 个窗口估算，累计 smaps 路径的软上限约 6.4 s，约占一核墙钟时间的 4%。这项预算不含页扫描，也无法中断单次内核阻塞。页扫描另受 32 MiB 上限、批次节流和定位期限约束。主机替身用 206 个合成 VMA 测得 1,000 轮完整解析需 0.10–0.41 s，用户态 CPU 为 0.09–0.14 s。这个数值含一次冷启动，仅反映解析开销，无法估计 ARM 内核遍历页表或相机拍摄受影响的程度。

探针软期限 150 s，内部默认致死 SIGALRM 为 155 s，启动脚本另以独立 `timeout -s KILL 158` 监督。主机以阻塞并忽略 SIGINT/SIGTERM 的替身实测外部终止并保留已写日志，也实测了内部闹钟。不可中断内核等待可能延迟信号交付，现场到期须停止动作。超时或日志截断判失败。探针要求普通 tmpfs 日志和 64 KiB 空闲，预触碰日志环，并在启动及每轮重定位时检查至少 4 MiB 空闲内存。


## P2 静态锚点和未确认项

下列 RTOS 数值为静态镜像 VA，文件偏移减 `0x635c6000`。内核模块数值为段内偏移。整个 P2 当前为未知，ELF 中没有跨地址域访问。完整依据见 [M3 规格](M3_READONLY_PROBE_SPEC.md)、[CamShadow 静态补证](star_eater/S4_CAMSHADOW_FULL_STATIC_2.md)、[73 项键枚举](star_eater/S4_CAMSHADOW_73ITEM_ENUM.md)、[B 门](BULB14_STATIC_GAPS_2.md)、[E26](E26_EXECUTION_CHAIN_CLOSURE_2.md)、[Stage3](STAGE3_P0_STATIC_GAPS_3.md)。

| 检查器字段组 | 静态锚点及缺失证据 |
|---|---|
| `star_source_copy_task` | GOT `0x6475ae00→0x64689e00`、`0x64758c00→0x64689db7` 各 8 B，+1 为 Lim28。另列 `0x64689e0b` 及 `0x64758100→0x64689dc6`。复制 `0x639c99e0`、任务 `0x639cb4b8`、T 槽 `0x64755088`。任务 +0x34、帧标签、DFE/HEAD 普通 RAM 参数镜像和 ISO/Tv/RAW/驱动模式缺可靠同代来源。 |
| `camshadow_tables_lengths_services` | 168 项数据 `0x64707ec8`、键 `0x64707964/0x64707c18`、A 长度 `0x64345ed8`、独立两键长度 `0x643412e0`。73 项键 `0x646fd1a8`、GOT `0x647565ac→0x646fd2d4`、句柄槽 `0x64310874`。0–72、双零尾及 28–35/70 对应关系已有静态依据。GOT `0x6475a218` 的根 +0x14 关联服务 +0x290/+0x29c/+0x2b0/+0x2c8/+0x2cc。实际模块、基址、同代有效长度及窗口判交待快照。长度未知时 0 占位无证明力。批读、注册、回执及退出批写待调用配对。 |
| `pga_alias_routes` | GOT `0x64759f80→0x64645bbc` LE16、半字 `0x64645bc4`、描述符 `0x647069d4+0x7c/+0x80` 和 `0x64740eac` 索引 13/14、11/12。缺可信 RAM 及实际消费者 +0x14 配对。 |
| `bulb14_g_g2_and_capture` | GOT `0x647582ac→0x6433cc70` 的 +0x78 掩码 0x40、+0x86，记录键 0x30072 实长。G2 `0x64755058→0x6433a2ec` 的 +0/+4/+0x24/+0x34 及服务 +0x298。拍摄对象 +0x4f4/+0x637c/+0x7f6/+0x6390 缺同代身份。读取 0x30130 的返回及真实分类需另证。 |
| `q_lenr_records` | Q `0x64753a28→0x641feca0→0x641fe888`，对象 +0x270 关联 `0x641fec38`。Q 表 +4 数量、+8 ID 边界及同代 +0x7c/+0x784 待验证。LENR proc 0x2a、原始选值、`0x645ff774+0x880`、准备记录 +0x8c0、同帧分类 +0x10/+0x637c 缺可信上下文。Off/On 原值 1/0，分类另编码。提交链待授权。 |
| `e26_capture_notify_readback` | 模型 +0x178/+0x1a24 对应键 0x14c/0x260，原值与有效位待同代快照。物理 S1/S2、曝光及取消与 RTOS 4/0x1000、4/0x1001、4/0x101d，另列 6/0x202e，缺时间配对。事件 0x20002 的发送、接收、校验与发布需要配对证据。 |
| `e26_media_flush` | Obj +0x1e0，MediaMgr +4/+8 的内部 +0xc 分别由 `0x9d4604→0x9d2a74→0x9bab68` 锁内读取。缺同步快照、槽/卷/挂载代际及全链回执。灯灭或零计数不能证明排空。 |
| `stage3_record_metadata` | MENU 键 0x01070af9/0x010708b9/0x01071baf，`Data_SearchId:0x31fc`。组描述符 6 B，LE16 项数及 LE32 起始索引。记录条目 +2 全一为缺失，高字节 1–254 为定长，0/255 以低 24 位定位 LE16 长度，仅 0 紧随 LE16 Vmax。组数、属性、长度、修订和头 ID1 待有界记录索引。 |
| `stage3_mode0` | init `0x135d4`、`backupfile_init:0x4614`、`Data_init:0x3088`。首次可用时间、生产者、BK4/索引和副本阶段需要早期可信快照或原厂日志。 |
| `stage3_power_and_settingmenu_calls` | 电源 input 0x2900、UPM 0xa5d8/0xe5a8/0xb8d8、MPR、prepare、backup、Fsys 要求同一时间线。SettingMenu 需绑定 0x11012002、参数 6、源/目标代际及 +0xe4/+0xf8/+0xfc，区分半按、换 owner、全屏返回、草稿取消和 0x6a 写 0/1。缺可信镜像及经授权的调用证据。 |

E29 的三库指纹、范围、候选签名与原厂双槽核对用于 P1。M3 加入 backing 身份、VmFlags、批次重验、资源与输出目标预检、独立闹钟及动作窗校验。探针没有 E30 的调用级观察。待授权范围包括同线程入口/返回对账、在途排空、跨核证据配对、LENR 提交及冷启或电源专轮。禁止用 MMIO、读清零寄存器、未验证跨核别名和主动消息补证。

## 日志与判定

每行采用 `TAG 1 RUN SEQ TICK linux_cs SPAN EPOCH VALID PAYLOAD`，255 B 上限。RUN 为本地关联标识，跨次归档须另保留主机运行编号。SEQ 从 0 连续增长，TICK 是启动以来的百分之一秒，SPAN 是同单位的双读跨度。EPOCH 是目标启动 tick。64 KiB 环逐条向 stdout 排空，累计达到预算停止，另留三个终末记录的空间。地址仅以模块相对偏移或会话内候选编号出现。候选编号标记观察到的地址变化，无法保证对象真实代际。

- `M3_BEGIN` 后应有 `M3_STOCK_PRE`。每次定位发 `M3_HEARTBEAT`，载荷是 owner、widget 候选数。每个心跳窗口发首个有效快照，之后去重。
- `M3_SAMPLE` 的 15 个逗号分隔字段依序为 root_selection、owner_generation、widget_generation、manager_vptr_offset（八位十六进制）、mode、category、page、row、save_candidate、tabs、pages、rows、category_cache、page_cache、row_cache。有效位 1/2/4/8 分别代表根、owner、widget、manager。无效字段编码为零，占位不计证据。
- `M3_DROP` 记不稳定或超期。权限拒绝以 `M3_STOP` 加 `mem_permission_denied` 或 `pagemap_permission_denied` 保留阶段。正常结束须依次出现 `M3_STOCK_POST`、`M3_END_READ_ONLY`。终末核对只读关闭描述符。
- 日志检查器要求 20 s 内首个心跳、至少 8 个心跳、10–20 s 心跳间隔、每个心跳后 1 s 内有有效快照。有效位必须对应唯一候选。缺样、缺心跳或缺独立动作窗留未确认。停机、截断、超过硬期限的结束标记、候选有效位冲突或明确基线冲突判失败。
- 主机用独立录像和时钟配对填 `m3-actions.json`。顶层包含日志中同一 `run`（八位十六进制字符串）、`epoch`（整数）及 `windows`（列表）。依序记录 `preview`、`menu`、`direction`、`fullscreen_enter`、`fullscreen_return`、`cancel`、`half_press`、`release`，每项包含 `action`、`begin`、`end`。时间为探针百分之一秒 tick，动作窗不得重叠，样本双读跨度须完整落窗。菜单五个窗都要求有效 owner 样本。没有真实时间锚、跨运行或缺任一关键窗时，字段不能判 `stock`。
- 同机同模式独立基线 JSON 为字段名到允许整数列表的映射，例如 `{"root_selection":[5]}`。根选择核对全部动作窗，其他可比 P1 字段核对菜单五窗。运行状态退出码 0/1/2 分别代表通过、失败、未确认。P2 和候选代际继续未确认。

```sh
python3 tools/m3_ro_probe/check.py m3ro.log
python3 tools/m3_ro_probe/check.py m3ro.log --baseline m3-stock.json --actions m3-actions.json
```

## 后续实机取证

1. 等独立复审放行后，由机主授权已存在的服务 shell 和本次诊断。正常关机重启，确认 4.03、资源和空闲状态。在主机核对 ELF 并生成启动输入，经已获准、能传递 shell 标准输入的通道执行。若现有工具只支持按绝对路径上传，停止。

   ```sh
   (cd tests/m3_ro_probe && shasum -a 256 -c SHA256.txt)
   python3 tools/m3_ro_probe/stage.py tests/m3_ro_probe/m3_ro_probe.elf tests/m3_ro_probe/SHA256.txt > /tmp/m3-stage-input.sh
   ```

2. 启动输入 Base64 载荷，不使用机上脚本、here-document 或 PMCA 绝对路径上传。脚本先检查现有 `stat/df/awk/base64/sha256sum/timeout` 等工具，再进入并固定 `/tmp_network` 的当前工作目录，核对 tmpfs magic、设备号和 inode，且要求至少 128 KiB 余量。后续所有创建和重定向均相对于固定 cwd。创建独占 0700 子目录后，再核对其所有者、设备号、tmpfs 和可见根目录身份，才解码 ELF。落位后核对 SHA-256，再设可执行。创建日志前重复目录校验，使用 noclobber 和私有新目录。若路径在校验之后替换，固定 cwd 不会把相对创建重新解析到新挂载。发现可见路径变化立即停止。探针再比较继承 stdout 和命名常规文件的设备号、inode、目录权限及 tmpfs magic。工具缺失、权限拒绝、容量不足、绑定失配、错误哈希或输出冲突均立即停止，控制通道另保留诊断。
3. 归档 `M3_STAGE_PATH` 和 `M3_STAGE_EXIT`。若记录 `M3_UNCONFIRMED`，直接结束，不操作菜单或快门。只有正常预检并获复审放行的环境才保留至少一次空闲重定位，开始和结束各记录主机单调时间与探针 tick 对应和误差。录像覆盖预览、普通 MENU、方向、全屏进入/返回、取消、半按/释放。各稳定状态约 10 s，外部动作按窗口表归档，纯菜单轮避开设置确认。原厂写卡、B 门、LENR 提交、冷启和电源路径另行审批。
4. 发现失配、卡顿、停止标记或时限到达时结束动作并保存退出状态。只在核实原 tmpfs 仍可见时经现有只读传输取回日志，例如 `pull <M3_STAGE_PATH>/m3ro.log m3ro.log`。原路径消失时记取回未完成。硬终止退出状态以实际 `timeout` 实现为准。运行主机检查器，归档原始日志、录像、动作表和独立证据。本轮未执行实机操作。

### Windows 投递

在装有 Python 3 的任一主机生成输入。也可以在 Mac 预生成 `m3-stage-input.sh` 再复制到 Windows，机主的 Windows 无需安装 Python。保留 ASCII 和 LF，旧单行载荷版作废。新版为 134 行，最长行 482 字节，加 LF 为 483 字节。

推荐在 CMD 中运行下列命令。出现平台提示符后输入 `shell`，等相机 BusyBox 提示符出现，再粘贴新版脚本。若整段粘贴出现漏行，重新进入已核验的 shell 后分批粘贴短行，并等待提示符或回显。等待 `M3_STAGE_EXIT` 或 `M3_STAGE_STOP` 后，按仓库已有操作流程用 Ctrl+C 从相机终端返回平台，再在平台提示符输入 `exit`。不要把两条 `exit` 预排进串行输入。

```cmd
pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```

若已确认当前 PMCA 构建和终端支持重定向 stdin 并正确处理层级切换，可在 CMD 送入带有首行 `shell` 的输入文件。PowerShell 可调用 CMD 以避免 PowerShell 管道重新编码。以下替代方式未连机验证，若 EOF 导致断开、输入被提前缓冲或 PMCA 要求控制台，回到交互方式。相机 shell 与平台退出仍按各自实际提示符处理。

```cmd
(echo shell & type m3-stage-input.sh) | pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```

```powershell
cmd.exe /d /c '(echo shell & type m3-stage-input.sh) | pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell'
```

脚本只能进入授权相机 shell 的标准输入。不要使用平台 `push` 上传 ELF 或脚本。每个 Base64 分片独立写入已核验私有目录中的临时相对文件，解码并校验 SHA-256 后立即清理。普通失败和可捕获信号也尝试清理，强制终止或断电可能留下临时文件。峰值空间预检为 128 KiB。

### 相机工具清单与缺失处理

历史 D10 流程使用 `/bin/busybox grep` 和 `/bin/busybox sleep`，挂载报告也记录过 `df/stat` applet 缺失。单次 `missing_stat` 只说明旧脚本的 PATH 检查没有找到该命令。新版先查固定 PATH，再从 `/bin/busybox`、`/usr/bin/busybox` 的 `--list` 发现可直接调用的 applet。所有工具都先定位，Base64、SHA-256 和 timeout 再做兼容预检。缺失或不兼容时保留对应的 `M3_STAGE_STOP` 原因。

在相机 BusyBox shell 先运行以下只读清单，回报原始输出：

```sh
printf '%s\n' "$PATH"
for b in /bin/busybox /usr/bin/busybox; do [ ! -x "$b" ] || "$b" --list; done
for t in stat df mkdir chmod rm id awk sha256sum base64 timeout; do
    command -v "$t" || printf 'PATH missing %s\n' "$t"
done
/bin/busybox grep ' /tmp_network ' /proc/mounts
```

若确实缺少 `stat` 或 `df`，当前版本停止。挂载表和 `ls -i` 可以帮助诊断，但无法单独证明已固定目录的文件系统类型、设备和 inode 绑定及可用容量。后续可复审已可信部署的助手，使用目录描述符、`fstatfs`、`fstat` 和相对创建接口补齐证明。若没有 `sha256sum`，可复审另一款能对落位 ELF 计算同一 SHA-256 的可信工具。探针启动后的检查无法代替执行前校验。若缺少兼容 `timeout`，可复审拥有子进程句柄、能发 SIGKILL 并回收子进程的独立启动器。现版没有启用上述替代，且不会降级到路径文本、弱校验或仅进程内闹钟。

### 串行投递复审候选

控制台只回显原文本时，无法确认命令抵达相机 shell、语法块完整或脚本执行。先在 BusyBox 提示符单独输入 `echo M3_READY`，并确认收到独立的 `M3_READY` 输出。没有响应就停止，不继续送载荷。

**A，优先送复审的文件执行版。** 主机使用默认渲染产物 `m3-stage-input.sh`，共 134 行、25,486 B，最长行含 LF 为 483 B。取得本次方案的独立复审放行后，先在相机 shell 只读核对 `/proc/mounts` 中唯一的 `/tmp_network` 行为 tmpfs，并核验 stat 的文件系统类型、设备及 inode。随后在 PMCA 平台提示符输入 `push m3-stage-input.sh /tmp_network/m3-stage-input.sh`。返回 BusyBox 后再次只读核对挂载身份，并用可用的 `sha256sum`（或 `/bin/busybox sha256sum`）比对该文本文件和主机记录的 SHA-256。验证一致才输入 `sh /tmp_network/m3-stage-input.sh`。任何核对失败均停止。

脚本不以自身位置决定输出位置。执行时重新进入固定 cwd，检查唯一 tmpfs 挂载行、文件系统 magic、设备和 inode，再按同样规则创建私有目录并校验 ELF。A 的新增风险是 PMCA 按路径提前创建文本文件，无法用脚本锁定该次上传的挂载，且哈希比对和解释器打开文件之间也存在路径竞争。事前和事后核对不能消除这些窗口。A 仅是待复审的文本上传方案，ELF 直传依旧禁止。

**B，分段 stdin 版。** 在主机生成紧凑输入，Windows 可以直接使用预生成文件。

```sh
python3 tools/m3_ro_probe/stage.py --compact tests/m3_ro_probe/m3_ro_probe.elf tests/m3_ro_probe/SHA256.txt > /tmp/m3-stage-compact.sh
```

紧凑版共 99 行、24,261 B，最长行含 LF 为 1,955 B。出现独立的 `M3_READY` 后，按原顺序分批粘贴，每批约 5–10 行并等待回显稳定。对长载荷行可逐行发送。最后单独送入闭合 `)` 并等待 `M3_STAGE_PATH`、`M3_STAGE_STOP` 或 `M3_STAGE_EXIT`。回显仅表示终端处理了输入，不能代替执行标记。发现续行异常或无响应时取消本次输入，重新确认 BusyBox 提示符和 READY 后再开始。CMD 管道与平台转发仍未在相机侧验证。此次没有连接相机。
