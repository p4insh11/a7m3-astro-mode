# E25 生命周期 C 与 Python 语义对照

在合法编辑代际、同一挥发会话和匹配回执的范围内，C 纯状态机与 Python `Controller` 的核心状态迁移一致。主要复核项是 Python 无 owner 的编辑守卫、两种 Python 回执模型的判定差异、设备 marker 的整块回写，以及 Mode 2 将请求受理提前记为 applied。设备适配层另有调度、模式切换和显示限制，Python 理想模型的成功路径不能直接用作设备通过判据。

本文用 **S** 表示本轮源码或测试断言的静态证据，用 **H** 表示已有主机回归或构建记录。设备事实与待验收项目以 [E25 设备测试](../../docs/A7M3_403_E25_DEVICE_TEST.md) 为准。本轮只读对照，未运行测试、重建产物或连接相机。

## 字段与状态（S）

C 基线见 [e25_lifecycle.h](../../tools/e25_menu/e25_lifecycle.h) 和 [e25_lifecycle.inc](../../tools/e25_menu/e25_lifecycle.inc)。Python 四字段基线是 [test_integration_contract.py](../../tools/e25_lifecycle_model/test_integration_contract.py) 的 `Settings`、`Controller`。同名状态在设备适配层的含义见 [preview.h](../../tools/e25_menu/preview.h)、[preview.c](../../tools/e25_menu/preview.c)、[installer.c](../../tools/e25_menu/installer.c)。

| 字段或状态 | C | Python 对应 |
|---|---|---|
| 模式 | `mode` 0 OFF、1 全屏红、2 仅 UI 红 | `Settings.mode` 相同。简化 `Model` 的标量 `desired` 和 `applied` 只覆盖此项 |
| 亮度 | `brightness` 0 MED、1 HIGH | `Settings.brightness` 相同 |
| EVF | `evf` 0 原色、1 暖色偏好 | `Settings.evf` 相同。Python 展示规范会根据偏好渲染，设备支持边界见下文 |
| B 门 | `bulb` 0 TEST OFF、1 TEST ON | `Settings.bulb_dry` 同值，配置记录为 `Preferences.bulb_test`。均为测试设置。C 结构顺序是 mode、brightness、evf、bulb，Python 数据类顺序是 mode、brightness、bulb_dry、evf，交换快照应按字段名 |
| 草稿 | `draft_field`、`draft_value`，`E25_NFIELDS` 表示无草稿 | `draft=None` 或 `(field,value)` |
| 已确认 | `confirmed`，初始化全 0 | `confirmed=Settings()`，配置适配器可装载已保存偏好 |
| 在途 | `inflight` 为派发 revision，0 表示空；`inflight_snapshot` 保存副本 | `None` 或 `(revision, Settings)`，快照不可变 |
| 已应用 | `applied`、`applied_revision`，纯模型从缺省状态和 revision 0 开始。设备还有后端档位 `actual`、`backend_error` | 同名字段从缺省状态开始。配置适配器以 `applied=None` 表示尚未取得运行证据 |
| 失败 | `failure` 锁存，旧 applied 继续保留，展示时由调用方置 unknown | `failure` 同义，`display_state(..., known=False)` 返回三个 UNKNOWN |
| revision 与 seq | `revision` 只随确认值实际变化而递增。marker `seq` 由 UI 发布，installer 以 `seen` 和重读核验。遗留 `req_generation` 仍在结构里 | `revision`、`applied_revision`，无设备 seq/seen。配置恢复适配器允许显式确认相同值以触发验证 |
| 编辑归属 | `generation` 是编辑代际，`lc.owner` 取当前有效代际，0 表示无。marker `owner` 另为视图身份 | `Controller.generation`、`owner=None` 或整数。`CategoryMenu` 另管视图 owner 和编辑代际 |
| 会话与 epoch | installer `epoch()/epoch0` 用于设备会话身份守卫。跨编辑代际的回执仍按 revision 判定 | `Controller` 无会话 token。`RecoverySession` 另外用 session 和 wake cycle 标识回执，作用域与设备 epoch 不同 |
| 依赖禁用 | `e25_enabled` 按 confirmed.mode 禁用亮度和 EVF | `Controller.enabled` 同义，从属值在 OFF 时保留 |

## 行为对照（S）

“一致”指表中注明的比较层。Python `Model`、`Menu`、`RecoverySession` 和 `CategoryMenu` 分别是简化模型、演示和扩展适配器。

| 行为 | 结论与影响 | 依据 |
|---|---|---|
| 编辑、显式确认、相同值确认 | **一致（纯模型）**。从 confirmed 初始化草稿，按取值数循环，修改值的显式确认才推进 revision。正常同值确认清草稿，重复 OK 无新 revision | `e25_begin/move/confirm` ↔ `Controller.begin/move/confirm`；C `test_confirmed_revision_reentry`；Python 第七类 `test_repeated_confirm_and_late_ack_across_focus_changes` |
| 无 owner 与旧 owner | **有差异，需复核。** 两侧拒绝过期正整数代际、忽略重复 open。C 显式拒绝 0；Python 初始或 close 后 `owner=None`，传入 `None` 会通过相等判断并可完成编辑和确认。简化 `Model.open` 也无递增守卫 | `e25_open/begin/move/confirm/close`、C `test_closed_editor`；`Controller.open/begin/move/confirm`、`Model.open` |
| 退出、重入和物理按键 | **一致（纯模型）**。退出或换有效 owner 取消草稿，保持 confirmed、revision 及后端状态。**有差异（适配层）**。设备右键加值、上下切行、候选 OK 提交；未知事件记录并放行。演示用 OK 开始编辑，+/− 按草稿状态编辑或导航，且菜单、半按、回放和放大直接走逻辑 close。符号退出无法证明设备事件映射或旧视图销毁时序 | `e25_open/close`、`preview.c:e25_event/e25_render/clear`；`Controller.close`、`__main__.py:Menu.key/open`、`CategoryMenu.destroy_view` |
| OFF 下依赖项 | **一致（编辑逻辑）**。confirmed OFF 后即禁用亮度和 EVF，即使 applied 尚未变为 OFF；再启用时保留两项。**有差异（呈现）**。演示明确打印 disabled；当前 `paint` 设置行文本和标记，实机置灰仍待验证 | `e25_enabled`、`test_dependency`、`preview.c:row_index/paint`；`run` 的 40 例、`Menu.show` |
| 串行、快照与合并 | **一致（纯模型状态）**。只允许一笔在途，未派发的确认合并到最新整份快照。**有差异（返回值）**。忙时 C dispatch 返回 0，Python 返回原在途 tuple；调用方将每次非空返回都视为新任务会重复提交 | `e25_dispatch`、`test_integration`；`Controller.dispatch`、`run` burst |
| seq 与实际派发窗口 | **仅 C 设备层覆盖，需复核。** 仅 revision 变化增加 seq，退出后由 installer 检查 phase/active、记录 seen、等待并重读；上下文变化走拒绝路径。Python `Controller` 可在编辑器打开时派发，演示在 OK 时即合成成功。纯模型不覆盖设备等待窗口及跨组件交错 | `preview.c:e25_event`；`installer.c:main`，`E25_COMMIT_REFUSED_CONTEXT`；`Menu.key` |
| complete、迟到和过期回执 | **一致（Controller 与 C）**。按在途 revision 匹配，要求 ok 且快照相同。已派发旧 revision 即使晚于新确认到达，仍可推进 applied；随后派发最新目标。零号、未来号、旧重复或无在途回执应拒绝，保留其他在途任务。**有差异（简化 Model），需复核。** `backend_ack` 只看当前目标 revision 和值，无派发条件，会拒绝仍在途的旧成功并允许当前匹配回执直接更新 | `e25_complete`、`test_integration/test_confirmed_revision_reentry`；`Controller.complete`、`Model.backend_ack` |
| 失败与恢复 | **一致（Controller 与 C）**。匹配回执失败或快照不符时清在途、锁存 failure，阻断确认与派发；旧 applied 仅为历史快照，重入不解锁。**有差异。** 简化 Model 可在失败后接受同 revision 再报成功；设备 installer 另有停止、按错误级别处理恢复和核对原厂 UI 的流程，Mode 2 的 `ui_tick` 失败走独立 error/status 路径 | `e25_complete/confirm/dispatch`、C/Python sequences 32 例；`Model.backend_ack/test`；`installer.c:main`、`ui_backend.inc:ui_restore` |
| 模式和亮度切换 | **一致（纯模型）**，均允许直接确认 Mode 1↔2 和活动模式的 MED↔HIGH。**有差异（设备后端），需复核。** `apply_snapshot` 拒绝不同的非零档位直接切换，Mode 2 内亮度请求例外；因此包括跨模式及 Mode 1 档位直切。即便已确认 OFF，若随后立即确认另一模式导致未派发的 OFF 被合并，仍可能触发限制。验收须将 OFF 恢复与面板切换作为独立步骤核对 | C `test_sequences`、Python `verify_transition`；`installer.c:apply_snapshot`、设备文档阶段 D |
| applied 与显示 | **一致（理想展示函数）**。OFF 或默认 EVF 原色；Mode 1 全红；Mode 2 仅 UI 红，回放/放大原色；B 门不改变颜色。C unknown 的 level 数值 2 与 HIGH 共码，应由 UI/image 的 unknown 判定解读。**有差异（设备后端），需复核。** Mode 2 的 armed 或亮度请求可先返回成功，installer 以原快照调用 complete，之后 `ui_tick` 才按面板校准和稳定性尝试实际更新。EVF 暖色与 B 门仅设置，后端成功也不证明两项物理生效 | `e25_display_state` ↔ `display_state`；`installer.c:apply_snapshot/main`、`ui_backend.inc:ui_tick/ui_apply`；设备文档 |
| 跨组件回写 | **仅 C 设备层覆盖，需复核。** `main` 重读 marker 后在本地副本 dispatch/complete，随后回写整个 `lc`。源码在该段回写前没有再次核验 phase、seq、generation 或 owner，也未展示与事件侧 phase 互斥的安排。若期间发生重入或确认，需验证旧副本不会覆盖新 owner、draft 或 confirmed；纯模型的晚回执测试不模拟这种交错 | `installer.c:main`、`preview.c:e25_event`、`preview.h:e25_marker` |
| 配置恢复、休眠与跨会话 | **仅 Python 扩展覆盖（预期）**。保存记录恢复为未验证偏好，须新会话显式确认和匹配 session/cycle 的回执。休眠保留 confirmed，丢弃草稿、在途和 applied 证据。C E25 使用挥发状态与设备 epoch 守卫 | `test_config_preferences_recovery.py:RecoverySession`；`installer.c:epoch/main` |
| 第七分类与图标 | **仅 Python 覆盖原生第七类目标（预期）**，包括六类前缀、相邻导航、全屏往返及游标。C 当前是临时页面和原厂星标。Python 有符号图标选择，C 单独验证原创像素资源；设备纹理绑定与回收仍待验收 | `CategoryMenu`、`preview.c:icon_set/e25_event`、`test_astro_icon_artwork`；[最小第七类设计](STAGE2_MINIMAL_SEVENTH_DESIGN.md) |

## 测试覆盖对照（S、H）

下表的数量来自源码矩阵，C 通过记录来自设备测试文档的修订构建。重复出口标签是同一 close 动作的模型输入，不等同于多个已验证的物理事件入口。依据为 [C 回归](../../tools/e25_menu/test_lifecycle.c) 与 [Python 测试目录](../../tools/e25_lifecycle_model/)。

| C 回归与函数 | Python 对应组 | 覆盖差异 |
|---|---|---|
| `E25_LIFECYCLE_HOST_PASS` · `test_lifecycle_sweep`，252 | `test_lifecycle.py:test`，`E25_HOST_PASS` 252 | 同一单字段退出矩阵，回执模型有上述差异 |
| `E25_INTEGRATION_HOST_PASS` · `test_integration`，384 加专项 | `test_integration_contract.py:run`，384 加 burst/失败 | 共同覆盖编辑、旧 owner、串行快照、晚回执与失败。忙时 API 返回不同，设备传输未覆盖 |
| `E25_DEPENDENCY_HOST_PASS` · `test_dependency`，40 | `test_integration_contract.py:run` 依赖段，40 | 偏好保留与 OFF 禁用相同，设备实际置灰未覆盖 |
| `E25_DISPLAY_HOST_PASS` · `test_display`，192 加状态专项 | `test_display_contract.py:test`，192 加 pending/OFF/failure | 展示规范相同，真实后端与最终画面链路未覆盖 |
| `E25_SEQUENCES_HOST_PASS` · `test_sequences`，2304 + 32 | `test_sequences.py:test/verify_transition`，2304 + 32 | 两种编辑顺序、两种派发时序及失败/错快照；纯模型直切成功不代表设备支持 |
| `E25_CLOSED_EDITOR_PASS` · `test_closed_editor` | integration/sequences 的旧代际测试，第七类的 `test_owner_replacement_and_repeated_cleanup` | C 另断言关闭时代际 0 不可编辑；Python 缺 `None` 哨兵的对应断言 |
| `E25_CONFIRMED_REVISION_REENTRY_PASS` · `test_confirmed_revision_reentry` | 第七类 `test_repeated_confirm_and_late_ack_across_focus_changes`，integration burst | 已覆盖跨重入旧回执、重按 OK、重复回执；应补同值重新起草确认、零号/未来号及离页后首派发的对应组合 |
| `E25_ROW_LABELS_PASS` · `test_row_labels` | `__main__.py:Menu.show/check`（部分对应） | 演示显示选择、草稿和禁用；C 精确断言独立标记位、提示行、31 字符上限，原生布局待验 |
| `E25_ICON_ARTWORK_PASS` · `test_astro_icon_artwork` | 第七类 `test_fullscreen_round_trip_and_symbolic_icon_choices`（符号对应） | C 验证选态、两态像素摘要、错误参数与缓冲边界，Python 仅符号，设备仍用星标 |
| 无直接对应组 | `test_config_preferences_recovery.py:ConfigPreferencesRecoveryTests` 5 项；`test_seventh_category_host.py:SeventhCategoryHostTests` 4 项；`__main__.py:check` | 配置记录首次/后续保存失败、跨会话及休眠恢复、第七类导航和演示按键属于预期扩展 |

## 主机侧对齐建议

- **需复核**。对关闭前后传入无 owner 哨兵的 begin/move/confirm 加断言。用统一的四字段快照追踪表对照 C 和 `Controller`，单独验证忙时有无新任务。明确 `Model.backend_ack` 的简化范围，避免同一回执在不同参考测试中得出相反结论。
- 补齐重入专项。覆盖同值重新编辑确认、重入前已确认而未派发、确认后收到零号/未来号/重复回执，并逐步核对 draft、revision、inflight、applied_revision。
- **需复核**。用纯主机传输替身验证 seq 只随有效确认变化、等待窗口内重入、重读后有新确认或新 owner、后端回写及 status 失败。核对旧副本能否覆盖新编辑状态。另测渲染侧清理和事件侧清理交错时的 owner 与草稿失效。
- **需复核**。用主机后端替身区分确认、派发、档位请求受理、物理验证和失败。覆盖 Mode 2 延迟更新及更新失败、Mode 1 档位直切和跨模式直切被拒、OFF 未派发即合并，以及 EVF/B 门仅偏好更新。
- 补展示断言。区分 confirmed OFF 禁用与 applied 仍有颜色，比较 UNKNOWN 三字段的规范化输出，并为选择/草稿标记、长标签及禁用提示加快照测试。
- 保留第七类和配置恢复扩展的独立测试口径。设备实现这些功能后，再建立对应的宿主集成用例。

## 证据边界

[S] 纯模型的状态迁移、适配层分支和测试断言只支持本文列出的静态判断。整块回写属于待验证的交错风险，本文未观测到设备故障。[H] 修订后的 [E25 设备测试](../../docs/A7M3_403_E25_DEVICE_TEST.md) 记载 9 组 C 回归通过和 4024/4096 B（余 72 B）；[尺寸预算](STAGE2_SIZE_BUDGET.md) 采用同一基线。较早的 [生命周期验收合同](../../docs/A7M3_403_E25_LIFECYCLE_ACCEPTANCE.md) 记载 8 组与 4016 B，属于前一构建口径。`build.sh` 是交叉编译和链接脚本，C 主机用例中的 complete 使用模拟回执。

真实按键、退出和跨进程回执、模式与画面、原厂菜单和两槽恢复仍按 [E25 设备测试的实机顺序与验收记录](../../docs/A7M3_403_E25_DEVICE_TEST.md#实机验收顺序) 执行。实机记录应分别核对 revision/applied_revision、失败标记、后端日志和可见结果，并注明 EVF 暖色和原创图标的接入状态。
