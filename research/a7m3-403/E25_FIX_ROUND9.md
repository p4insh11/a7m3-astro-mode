# E25 第七轮档位矩阵复核

[归档日志](../../tests/e25_menu/e25f.log) 1094 行、354 条 trace，逐字节保留。391–398 行 profile 2，Mode 1 HIGH 模块成功，来源全红。587–589、872–874 行两次请求 profile 4（Mode 2 HIGH），均被 `E25_TRANSITION_DEFERRED_OFF_REQUIRED` 延期。期间两次 profile 2 为 `E25_COMMIT_NO_CHANGE`，没有 Mode 2 武装、校准或 LCD/EVF 更新。本次所见全红来自仍在作用的 Mode 1 HIGH，即使菜单可显示已确认但未应用的 Mode 2。

| 日志终末字段 | 值 |
| --- | --- |
| CONFIRM_MODE / BRIGHTNESS / EVF / BULB | 0 / 1 / 0 / 1，即 OFF、HIGH 偏好、EVF OFF、B 门 TEST ON |
| APPLIED_MODE / BRIGHTNESS / EVF / BULB | 1 / 1 / 0 / 1，即 Mode 1 HIGH、EVF OFF、B 门 TEST ON 的最后应用快照 |
| REVISION / APPLIED_REVISION / INFLIGHT / FAILURE | 9 / 7 / 0 / 0 |
| CONFIRM_COUNT / COMMIT_COUNT / APPLIED / EXPLICIT_OFF | 9 / 9 / 1 / 0 |

序号 0x161 表明第七次进入中在 Apply 行按右，随后到期，最后一条 0x162 仍在活动页。终末 confirmed OFF 没有独立应用回执，`high_off` 是限时收尾，结果 0，终末 ACTUAL=0、双槽验证通过、文本恢复 0x3f。最终 `E25_PARTIAL_PENDING_REVISION`，日志检查器判失败，原因是最后设置修订仍待应用，不能算设置矩阵通过。七进六次清理、一次 owner 更换，与画布重建路径相符。机主确认波轮与半按可用且重入配置保留；仅靠汇总不能唯一映射每次物理动作。

**当前必须先 OFF。** 选择 OFF、Apply、退出，等到 `E25_SOURCE_OFF_VERIFIED` 或 `E25_UI_OFF_VERIFIED`，再重入选择目标模式。若窗口所剩无几，保留本轮完整终止日志，在新开机会话继续。仅调整已运行 Mode 2 的 MED/HIGH 走现有亮度请求路径，不受跨模式规则限制。

**自动直切可行性。** 可以另行实现一个有门控的「恢复并验证 OFF → 等待目标后端前置条件 → 启动目标并核对」流程。Mode 1→2 要按当前真实 MED/HIGH 选择对应 OFF worker，保留来源和 LCD/EVF 校准；Mode 2→1 要核对 UI stock pair 并等到相应 Mode 1 模块的 LCD 条件满足。已验证 HIGH 可正常启停，编排这两阶段不必修改 HIGH 模块或放松显示守卫，但须改安装器的状态机、超时、回执和失败收尾。两个阶段不可原子完成，过渡可能短暂显示原色；出现门槛拒绝时保留最后已验证状态，不盲目重试或回滚。如果要求免面板切换或无缝变色，现有证据无法确认安全实现。验收需覆盖两方向、MED/HIGH 旧目标、阶段拒绝、面板变化和恢复失败。

**中央 OK。** OK1/OK10/OK104 均为 0，全 trace 都没有十进制 1/10/104。7 和 12 只见于 inactive，低标志 0xc 表示 owner/root 守卫通过、phase 空闲，此时无活动 editor。优先做只含一次中央键的录像与 trace 对齐对照，分别在活动草稿和原厂菜单测试，隔开其他操作。如果活动草稿仍没有可对应的这一层回调，应先用只读输入观察确认物理消息是否到达及其上游去向，再考虑 M3 映射；Apply: Right 继续可用。

**星标与望远镜。** 72 次图标调用和零图标错误仍无法证明首帧可见。下一轮对齐首次进入前后的画面、首个 paint 与原厂刷新，确认是首个合格回调太晚还是绘制后被覆盖，再设计按 owner/代际受控的补绘并验证回滚。原创望远镜未接入设备构建，现有压缩数据 1868 B，超过 1020 B blob 余量，且纹理接口与资源生命周期尚未验证；需独立资源路径与预算。

当前 OFF 门槛与延期行为符合设计。这轮没有必须改的代码，沿用 ELF SHA256 `22ee350c187a2a939db61eda4bf0524761b6454e0e90f4fdf4bd3a00d18088b4`。只归档并更新说明；未连接设备。
