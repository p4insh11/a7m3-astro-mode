# A7M3 4.03 阶段二主机离线索引

适用机型为 Sony ILCE-7M3，固件 4.03。索引汇总截至 2026-12-29 复核的本地成果。E25 修订版待实机整体验收，E26 状态辨识和 RTOS 同步均未确认，**E27 闸门关闭**。

## 成果索引

| 路径 | 用途 | 结论与数字 |
| --- | --- | --- |
| [STAGE2_V05_PREANALYSIS.md](STAGE2_V05_PREANALYSIS.md) | 上游机制、A7M3 差距和 V0.5 前置条件 | 上游保存防抖 1500 ms，直接覆盖及尾标检查无法证明断续写入后的耐久性。分开验收配置、菜单与真实曝光。 |
| [STAGE2_ELF_COMPAT_MATRIX.md](STAGE2_ELF_COMPAT_MATRIX.md) | 本地 ELF、加载器及依赖的静态矩阵 | 扫描 42 个实验 ELF 和 228 个提取目录用户态 ELF。20 个动态可执行文件的直接强引用有 GLIBC_2.4 对应导出。im.elf 候选图仍缺 3 个提供者，实机绑定和私有 ABI 待证。 |
| [STAGE2_SD_CONFIG_DESIGN.md](STAGE2_SD_CONFIG_DESIGN.md) | SD 配置格式、卷绑定、写入和恢复 | 拟定 36 B 格式、1500 ms 合并和同卷暂存／发布／复读。缺少安全空闲或文件系统能力的组合维持只读。文档原计 30 项配置模型及 5 项 E25 Python 测试。 |
| [STAGE2_MOUNT_ENVIRONMENT.md](STAGE2_MOUNT_ENVIRONMENT.md) | 挂载、权限和原厂 SD 后端的静态查证 | 启动材料将 `/tmp` 和 `/etc` 指向 vfat，网络组件请求 1 MiB 的 `/tmp_network` tmpfs。拍摄进程的挂载视图、权限、槽位映射及 FAT32／exFAT 提交语义待核实。 |
| [STAGE2_SEVENTH_CATEGORY_GAP.md](STAGE2_SEVENTH_CATEGORY_GAP.md) | 原生第七类差距 | E14 仍观测到原厂六类，E25 是 ASTRO 原型。第七类实际焦点、页面、物理编辑和恢复须独立验证。 |
| [STAGE2_SIZE_BUDGET.md](STAGE2_SIZE_BUDGET.md) | 复制区、图标和运行内存预算 | 4024/4096 B，余 72 B。紧凑字符串预计净省 32–36 B，尚待链接确认。原创图标未进入设备 blob，当前为原厂星标。 |
| [STAGE2_MINIMAL_SEVENTH_DESIGN.md](STAGE2_MINIMAL_SEVENTH_DESIGN.md) | 第七类最小切片及生命周期 | 第七类先验证一页一行和全屏往返。E15 私有树缩到一行约 492 B，仅作运行 RAM 参考，复制区上限另计。 |
| [STAGE2_NATIVE_TREE_BOUNDARIES.md](STAGE2_NATIVE_TREE_BOUNDARIES.md) | 活动根、控件缓存、保存路径与销毁边界 | E14 活动根仍为六类，E15 完成 8 轮私有树导航。原厂六项子表紧邻另一重定位项，根切换与三层缓存的一致刷新、解绑及第七焦点隔离仍待验证。 |
| [STAGE2_LONG_SESSION_REQUIREMENTS.md](STAGE2_LONG_SESSION_REQUIREMENTS.md) | 长曝光、连续摄影、显示、卡协调及休眠需求 | 唤醒复核会话和卡绑定，恢复偏好不能触发曝光。未知状态冻结扩展应用和 I/O，时长与温度范围依实机基线确定。 |
| [E26_E27_OFFLINE_PREP.md](E26_E27_OFFLINE_PREP.md) | E26 观测及 E27 RAW 验收准备 | E26 状态覆盖与 RTOS 独立验收。E27 需要原厂、启用和关闭恢复的匹配 RAW，以及真实菜单回执。 |
| [E26_SIGNAL_DICTIONARY.md](E26_SIGNAL_DICTIONARY.md) | 候选信号、有效性、独立标签和日志 | 忙误判为空闲判失败，缺标或丢样判未确认。示例按每条最多 221 B、10 Hz 估计约 1.33 MB/10 分钟。 |
| [E26_RTOS_SYNC_REVIEW.md](E26_RTOS_SYNC_REVIEW.md) | 执行域与切换窗口评审 | 状态观测与 RTOS 两项均未确认。需证实执行域、切换互斥、一致性与恢复，E27 闸门关闭。 |
| [E26_PRODUCER_EXECUTOR_CLOSURE.md](E26_PRODUCER_EXECUTOR_CLOSURE.md) | 生产者与执行者静态闭合清单 | 收录曝光、倒数、间隔、写入队列和 RTOS 候选。权威发布者、最终排空及任务／核／中断的静止确认仍缺证据。 |
| [E26_WRITE_QUEUE_SIGNALS.md](E26_WRITE_QUEUE_SIGNALS.md) | 静态照片等待表、写卡与空闲信号 | 等待表计数只覆盖局部排队。待入队、各槽在途、文件系统收尾及原厂协调窗口仍缺证据，保存暂缓在 RAM。 |
| [E26_WRITE_SYNC_RECEIPT.md](E26_WRITE_SYNC_RECEIPT.md) | 异步写入、完成回执与持久化边界 | 区分 MPR 受理、Fsys 单项回调、文件／卷同步及驱动返回。一处 flush 分支可覆盖前序同步返回，跨槽排空、回执匹配及卡内持久化仍未证实。 |
| [docs/A7M3_403_STOCK_BASELINE_CAPTURE.md](../../docs/A7M3_403_STOCK_BASELINE_CAPTURE.md) | 原厂 UI 基线与留证 | 记录六类菜单、亮度变更与复原、LCD／EVF、槽位、单张拍摄／回放和休眠唤醒。 |
| [docs/A7M3_403_E25_DEVICE_TEST.md](../../docs/A7M3_403_E25_DEVICE_TEST.md) | 修订版实机测试及日志核对 | 旧版整体验收失败。修订版已记录源码逐字节复现，4024/4096 B，余 72 B。约 250 秒取最终日志，实机整体验收待办。 |
| [E25_MODEL_C_PY_PARITY.md](E25_MODEL_C_PY_PARITY.md) | C 纯状态机、Python 模型与设备适配边界 | 合法编辑代际及匹配回执下核心迁移一致。记录无 owner、派发与回执模型、marker 整块回写和 Mode 2 提前记为 applied 的差异。 |
| [docs/A7M3_403_V05_DEVICE_TEST_PLAN.md](../../docs/A7M3_403_V05_DEVICE_TEST_PLAN.md) | V0.5 分批验收 | A 只读和退出，B 专用卡写入和重启，C 长会话和摄影。C 另须 E27 独立通过。 |
| [tools/astro_config_model/](../../tools/astro_config_model/) | 配置编码、卡场景、恢复及故障注入 | 本轮 52 项通过，其中 `test_sd_config.py` 22 项，`test_card_scenarios.py` 9 项。 |
| [test_sd_config.py](../../tools/astro_config_model/test_sd_config.py) · [test_card_scenarios.py](../../tools/astro_config_model/test_card_scenarios.py) | 配置格式及卡生命周期回归 | 分别 22 项和 9 项，均已计入配置套件的 52 项。 |
| [tools/e25_lifecycle_model/](../../tools/e25_lifecycle_model/) | 配置偏好恢复及第七类主机契约 | 本轮 unittest 25 项通过，其中 `test_config_preferences_recovery.py` 5 项、`test_seventh_category_host.py` 4 项、`test_parity_host.py` 16 项。 |
| [parity_fakes.py](../../tools/e25_lifecycle_model/parity_fakes.py) | E25 一致性测试替身 | 提供显示后端、marker 和 installer 三个替身，模拟窗口复核与回执，无实机证据。 |
| [test_parity_host.py](../../tools/e25_lifecycle_model/test_parity_host.py) | E25 C／Python 对照后的主机回归 | 16 项通过，覆盖 4 类场景，即重入、后端、请求与回执传递、显示契约。 |
| [tools/e25_menu/test_lifecycle.c](../../tools/e25_menu/test_lifecycle.c) | E25 C 模拟回归 | 9 组通过，含原创图标及确认后跨重入。 |
| [tools/e26_capture_model/](../../tools/e26_capture_model/) | 合成状态分类及审计 | 11 项通过，覆盖交叠忙碌、未知、空闲候选和标签判定。 |
| [tools/e27_raw_validation/](../../tools/e27_raw_validation/) | 盲化分组、码值统计与验收表 | 11 项通过。检查固定 ROI／Bayer 相位的 mod4 和码间隔 GCD，接受已提取码值或符合要求的 strip。 |
| [tools/e25_log_check/](../../tools/e25_log_check/) | E25 日志文本判读 | 11 项通过。退出码 0 通过、1 失败、2 未确认或 CLI 输入错误。 |
| [tools/long_session_model/](../../tools/long_session_model/) | 假时钟长会话及有界日志回放 | 本轮已纳入，19 项通过。回放判定依赖完整记录和独立标签，缺标或丢样会限制通过。 |

E25 仓库 ELF 的 SHA-256 本轮重新核对为 `de7cdcbbbb59f31c25aa727753c9d55111159c730a234242fa24402cef65cf97`。源码逐字节复现及 4024 B 为既有构建记录，本轮复跑了 C 主机回归和现有文件哈希核对。旧的 4016 B／80 B 属于前版构建。

## 主机测试与验证命令

本轮在 `/tmp` 的副本运行。下列准备命令从仓库根目录执行，随后在副本根目录运行表中命令。表内计数为实际输出，以用例或 C 组为单位。

```sh
scratch=$(mktemp -d /tmp/a7m3-stage2.XXXXXX)
mkdir "$scratch/tools"
for suite in astro_config_model e25_lifecycle_model e26_capture_model e27_raw_validation e25_log_check long_session_model e25_menu; do
  cp -R "tools/$suite" "$scratch/tools/"
done
cd "$scratch"
```

| 套件 | 命令 | 本轮结果 |
| --- | --- | --- |
| 配置 | `python3 -B -m unittest discover -s tools/astro_config_model -v` | **52**，OK。旧文档的五个文件合计 30，当前额外发现 `test_sd_config.py` 的 22 项。 |
| E25 Python | `python3 -B -m unittest discover -s tools/e25_lifecycle_model -v` | **25**，OK。原索引 9 项加上 16 项一致性回归。 |
| E25 Python 独立脚本 | `python3 -B tools/e25_lifecycle_model/test_lifecycle.py`、`python3 -B tools/e25_lifecycle_model/test_integration_contract.py`、`python3 -B tools/e25_lifecycle_model/test_display_contract.py`、`python3 -B tools/e25_lifecycle_model/test_sequences.py` | 4 个脚本通过，报告 252 个生命周期用例、40 个依赖组合、384 个集成用例、192 个显示组合、2304 次有序转换及 32 个失败场景。 |
| E25 C | `cc -std=c99 -Wall -Wextra -Werror tools/e25_menu/test_lifecycle.c -o ./e25-host && ./e25-host` | **9 组**，以 `E25_DEVICE_MODEL_HOST_REGRESSION_OK` 结束。 |
| E26 | `python3 -B -m unittest discover -s tools/e26_capture_model -v` | **11**，OK，与 RTOS 审阅一致。 |
| E27 | `python3 -B -m unittest discover -s tools/e27_raw_validation -v` | **11**，OK。以下盲化与显示矩阵命令也已生成可读 JSON。 |
| E25 日志 | `python3 -B -m unittest discover -s tools/e25_log_check -v` | **11**，OK，使用测试日志。 |
| 长会话 | `python3 -B -m unittest discover -s tools/long_session_model -v` | **19**，OK。 |

六套 Python unittest 共 **129 项**，另有 E25 Python 独立脚本 **4 个**和 C 主机回归 **9 组**。E25 Python 交互入口为 `python3 -B tools/e25_lifecycle_model`，进入模拟菜单后输入 `q` 退出。实测点号形式 `python3 -B -m tools.e25_lifecycle_model` 因 `ModuleNotFoundError: No module named 'test_integration_contract'` 无法启动交互入口，目录形式和 unittest 发现均正常。

```sh
# 在临时副本生成 E27 表格
python3 -B tools/e27_raw_validation/e27.py plan --seed demo --bulb-s 30 31 \
  --public public.json > private.json
python3 -B tools/e27_raw_validation/e27.py display-matrix > display.json

# 在仓库根目录核对现有 ELF
shasum -a 256 tests/e25_menu/e25_preview.elf
```

真实 RAW 的 `blind`、`review` 输入及命令见 [E27 工具说明](../../tools/e27_raw_validation/README.md)。本轮使用合成用例与空白模板。

## 证据边界

- **主机模型和合成数据**覆盖所定义的状态转换、错误传播、日志和 RAW 统计判定。确认、派发、回执和实际显示须在实机分别记录。配置模型的卷身份、写入及恢复采用模拟语义，FAT32／exFAT 的真实替换、同步和耐久性仍待验证。
- **静态及构建证据**覆盖源码路径、ELF 元数据、尺寸、哈希和既有复现记录。私有 ABI、物理菜单事件、设备状态有效性及同步窗口仍需对应的实机观测或独立评审。
- **历史实机证据**按原构建和场景使用。E25 原版的局部结果不能给修订版整体验收放行。历史 R4 B 门 9/9 样本支持该批存储码值结论，E27 仍需实际菜单启停及恢复后 RAW。
- **实机待办**包括 E25 中央 OK／波轮／MENU／半按、重入与旧视图销毁、回执和物理显示、双槽及原厂恢复。E26 须分别验证忙闲状态及转换、RTOS 执行与同步。写入还需相关槽位的端到端排空及原厂调度协调证据。E27 须验证真实 B 门和关闭恢复。V0.5 须完成 A／B／C 各自的卡和摄影验收。


## 2026-12-30 追加产出

- [STAGE2_SD_RUNTIME_FLOW.md](STAGE2_SD_RUNTIME_FLOW.md)：上游 R3 v3.6.0 SD 运行机制深读（主机 RAM / SD 固化入口、A7R3EXT 文件布局、CONFIG.CFG 行为）与 M3 4.03 V0.5「冷启动保持原厂 → 手动 RAM 会话 → 选槽绑定 → SD 只读加载」候选流程与实机闸门细化。
- A7CF v2 配置模型对齐两项精简菜单（28 B 双开关：天文模式 ON/OFF + 14-bit B 门 TEST；v1 保留锁写）；`tools/astro_config_model/sd_config.py`、`card_samples.py`（39 个有效/故障样本生成）、README 与相关测试更新（7 套 143 项主机回归通过）。
- [STAGE3_PERSISTENCE_STARTUP_STUDY.md](STAGE3_PERSISTENCE_STARTUP_STUDY.md)：阶段三原厂设置保存/读取/启动链检查点静态研究，V1.0 独立双槽配置协议、保存时机、恢复与救援设计，以及主机/实机缺口清单。

## 闸门与实机排期

| 顺序 | 阶段与入口 | 放行依据 |
| --- | --- | --- |
| 1 | [原厂基线](../../docs/A7M3_403_STOCK_BASELINE_CAPTURE.md) | 核对机型、4.03、原厂状态和测试条件。采集冷启动、显示、正常拍摄和回放、卡槽、休眠及恢复记录。 |
| 2 | [E25 修订版](../../docs/A7M3_403_E25_DEVICE_TEST.md) | 原厂基线完成，候选哈希、机身版本、原厂状态及机主授权已核对。需实机交互、显示、退出和恢复齐全，B 门保持干跑。 |
| 3 | [E26 观测](E26_E27_OFFLINE_PREP.md)及 [RTOS 评审](E26_RTOS_SYNC_REVIEW.md) | E25 整体通过后，分别记录独立标签覆盖及同步评审。两项均通过才具备进入 E27 的条件。 |
| 4 | [E27 真实 B 门与 RAW](E26_E27_OFFLINE_PREP.md#e27--真实菜单启停与-raw-验收) | **关闭**。还需 E25 通过、E26 双项通过并评审、机主明确授权本次 RAM 启停，并核对 4.03、原厂签名及已恢复状态。通过须有实际 ON/OFF、匹配 RAW 和摄影／恢复记录。 |
| 5 | [V0.5 A／B／C](../../docs/A7M3_403_V05_DEVICE_TEST_PLAN.md) | A 需 G1–G7，全程只读。B 需 G1–G8，A 通过后按 FAT32／exFAT 分别核对同卷发布、同步、复读和空闲协调。C 需 G1–G9，B 在目标卡和文件系统通过，且 E27 独立通过。 |

按上述顺序排期审查。V0.5 计划允许 E26 放行后分别安排 E27 和具备自身前置条件的 A／B，E27 的关闭状态阻断 C。E26 未通过前，真实 B 门维持关闭，按路线图保留显示及 B 门模拟的独立验收路径。任何恢复未确认、意外重启或异常均停止相应批次并记录。

## 机主上机清单与回流

1. **备齐环境。** 从仓库外自备 Windows PMCA 可执行文件 `pmca-console-v0.18-22-ga82f5ba-win.exe`。准备专用测试卡，备份并核对可恢复性，移出用户数据卡。记录卡号、槽位、文件系统、剩余容量和用例所需对照状态。记录机身版本、电源方式、电量、环境温度和告警。
2. **先取原厂基线。** 按[原厂基线清单](../../docs/A7M3_403_STOCK_BASELINE_CAPTURE.md)以原厂 UI 采集，保存时间锚点、录像或笔记以及各步骤通过、失败或未确认记录。曝光结束和写卡完成后方可正常关机换卡。
3. **另批 E25 修订版。** 完成前置核对后按 [E25 实机文档](../../docs/A7M3_403_E25_DEVICE_TEST.md)的部署和验收顺序。按文档计时约 250 秒取 `e25.log`，取日志前保持开机。若机身正常但没有终止标记，稍后重取。遇停止标记、异常菜单／取景或意外重启，按实机文档的停止与恢复规则处理。
4. **原样保存并判读。** 从主机仓库根目录运行 `python3 -B tools/e25_log_check/check.py /path/to/e25.log`，将 `/path/to/e25.log` 替换为实际日志路径。需要机器可读结果时加 `--json`。保存完整日志、末行换行、构建哈希、现场操作及显示／恢复记录。日志判读需与现场记录交叉核对。
5. **回流顺序。** 先将原始 `e25.log`、判读输出与现场记录交 Codex 查看。再由 DeepSeek 调度整合结论与证据引用。缺少必要证据的条目保留未确认。

## 缺口与可继续离线推进项

| 可离线推进 | 必须等待实机或设备侧证据 |
| --- | --- |
| 整理 E26 生产者与执行者闭环证据；完善独立标签、时间对齐、失样和截断判例。 | 各忙闲状态及转换的独立标签、有效性和覆盖；RTOS 执行域、同步窗口及失败恢复证明。 |
| 扩展 SD 固定格式样本、卷代际复用、故障注入和提交／退出交错；用长会话回放校验唤醒、换卡、回执及日志丢失。 | 实际槽位身份、FAT32／exFAT 提交语义、安全空闲、正常重启复读及长会话。 |
| 复核第七类主机契约和候选链接预算；准备 E27 盲化记录及显示矩阵。 | E25 修订版整体、原生第七类实际交互、E27 真实启停与 RAW、V0.5 A／B／C。 |

本轮限于索引、现有文件的只读核对及临时目录中的主机测试。相机连接、设备操作、Flash 写入、机内持久化及外部发布或推送均在本轮范围之外。
- [STAGE3_P0_STARTUP_IO_TRACE.md](STAGE3_P0_STARTUP_IO_TRACE.md)：init 挂载/pivot_root/bootin→im 链、`backup.ko` 的 `Backup.bin` 读写与失败路径、`Bkup_*`/sync、电源管理保存回调与三个 MENU 写出口追踪。
- [STAGE3_P1_PERSISTENCE_MODEL.md](STAGE3_P1_PERSISTENCE_MODEL.md) 与 `tools/persistence_model/`：双槽 A/B 持久化协议、代际/CRC/版本、故障注入（截断/部分写/回执丢失/同代冲突/未知版本/配额/冷启/唤醒）、原厂写入出口隔离追踪（27 项新测试 + 既有回归通过）。
- [BULB14_HOST_CONTRACT.md](BULB14_HOST_CONTRACT.md) 与 `tools/bulb14_host_contract/`：`+0x637c`/`+0x9ac`/`Q(I)/Q(J)` 路径、前置点 ABI、12B 跳板/签名/旧 R4 还原/缓冲区事务故障注入契约测试（15 项 + 既有回归通过）。
- [STAGE3_P0_STATIC_GAPS.md](STAGE3_P0_STATIC_GAPS.md)、[BULB14_STATIC_GAPS.md](BULB14_STATIC_GAPS.md)、[STAGE2_SD_FS_AND_LIBS_STATIC.md](STAGE2_SD_FS_AND_LIBS_STATIC.md)、[S4_CAMSHADOW_FULL_STATIC.md](star_eater/S4_CAMSHADOW_FULL_STATIC.md)：2026-12-30 静态补洞（阶段三 backup/电源/MENU/CamShadow、14-bit B 门 g/LENR/Q 表、阶段二 FS 契约与 ELF 缺失库、吃星 CamShadow 168 项与字节语义）。
- 2026-12-30 静态补证第 2 轮（dsh，待 Codex 复核时交叉检查）：[STAGE3_P0_STATIC_GAPS_2.md](STAGE3_P0_STATIC_GAPS_2.md)、[E26_EXECUTION_CHAIN_CLOSURE.md](E26_EXECUTION_CHAIN_CLOSURE.md)、[BULB14_STATIC_GAPS_2.md](BULB14_STATIC_GAPS_2.md)、[S4_CAMSHADOW_FULL_STATIC_2.md](star_eater/S4_CAMSHADOW_FULL_STATIC_2.md)。
- 2026-12-30 静态补证第 3 轮（Codex）：[STAGE3_P0_STATIC_GAPS_3.md](STAGE3_P0_STATIC_GAPS_3.md)、[E26_EXECUTION_CHAIN_CLOSURE_2.md](E26_EXECUTION_CHAIN_CLOSURE_2.md)、[S4_CAMSHADOW_73ITEM_ENUM.md](star_eater/S4_CAMSHADOW_73ITEM_ENUM.md)。
- 2026-12-30 后续静态/设计：[INTERVAL_METERING_STATIC_ANALYSIS.md](INTERVAL_METERING_STATIC_ANALYSIS.md)（间隔测光静态分析）、[M3_READONLY_PROBE_SPEC.md](M3_READONLY_PROBE_SPEC.md)（只读探针综合设计）。
- 2026-12-30 只读探针与 Lim28 离线包：[M3_RO_PROBE_BUILD.md](M3_RO_PROBE_BUILD.md)（M3 只读探针 ELF `tests/m3_ro_probe/m3_ro_probe.elf` SHA256 `8d5253c9…`、源码 `tools/m3_ro_probe/`、检查器、staging 启动器与实机能力诊断步骤；独立复审放行条件为全程空闲能力诊断）、[S4_LIM28_AB_PACKAGE.md](star_eater/S4_LIM28_AB_PACKAGE.md)（Lim28 A/B/A 离线分析工具 `tools/lim28_ab_analysis/` 与记录模板）。
- 2026-12-30 间隔测光家庭复现包：[A7M3_403_INTERVAL_METERING_REPRO.md](../../docs/A7M3_403_INTERVAL_METERING_REPRO.md)（协议/矩阵/判定）、[REPRO_HOME_KIT.md](interval_metering/REPRO_HOME_KIT.md)（工具用法）、`tools/interval_metering_repro/analyze.py`（EXIF/EV/ROI/事件对齐/滞后判定）。
- 2026-12-30 A 档日转夜 ISO 卡住复现：`docs/A7M3_403_INTERVAL_METERING_REPRO.md`「ISO 卡住最小实验」节（核心组 I 内置间隔 8 张 + 疑点追加普通单张 5–6 张）、[ISO_AUTO_STATIC_REVIEW.md](interval_metering/ISO_AUTO_STATIC_REVIEW.md)、`tools/interval_metering_repro/templates/settings_iso.json`、analyze.py ISO 专项检测。
- 2026-12-30 只读探针 staging 输入改短行分段（101 行、最长 483 B 含 LF，临时 b64 追加后解码校验并清理），Windows 交互式投递步骤已写入 M3_RO_PROBE_BUILD.md；预生成 `tests/m3_ro_probe/m3-stage-input.sh`（SHA256 `e508e2fd…`）供 Windows 无 Python 使用；ELF 仍 `8d5253c9…`。
