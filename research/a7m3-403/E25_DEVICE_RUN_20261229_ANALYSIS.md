# E25 修订版实机复测分析 · 2026-12-29

**整机交互验收失败，程序正常收尾并核实原厂双槽恢复。** 四次进入、四次退出，三个中央 OK 候选均未进入确认分支，四次草稿取消，确认与应用 revision 都停在 0。本轮保留诊断，未修改源码或重建。

[归档原始日志](../../tests/e25_menu/e25.log) 共 570 行、7308 字节，与机主原文件字节一致，SHA-256 为 `cd33a1d9c78910f07d6caa117107d17f6bb5379d10bb20c52fae79b41ac9f782`。本地 ELF SHA-256 为 `de7cdcbbbb59f31c25aa727753c9d55111159c730a234242fa242fa24402cef65cf97`，与[测试文档](../../docs/A7M3_403_E25_DEVICE_TEST.md)及本地清单一致。日志没有记录相机端执行文件的哈希。

## 时间线

下表用十六进制表示原始 uptime、尝试编号和地址。心跳对应相机开机秒数，不能直接与机主操作时间或文件修改时间对齐。导航、进出计数来自轮询快照，末尾是收尾后汇总。

| 日志行 | 事件 |
| --- | --- |
| 1–8 | `E25_BEGIN → E25_EPOCH=0x65 → E25_VU=0x150b6000 → E25_ANON_MAPPING=0x30000000 → E25_ARMED_PRIVATE_MENU`。 |
| 9–26 | `E25_HEARTBEAT_UPTIME` 为 `1a6/1b0/1ba`，`ACTIVE=0`。 |
| 27–122 | `E25_NAV_ATTEMPT` 为 `01–06`，分类依次 1–6；首次页 `0e`，其余页 1。 |
| 123–168 | `E25_LIVE_ENTER=1`；心跳 `1c4/1ce/1d8/1e2/1ec/1f6` 均 active=1；`E25_LIVE_LEAVE=1` 后心跳 `200` 为 active=0。 |
| 169–248 | 尝试 `07/08/0a/0b/0c`，分类 1/2/4/5/6，页均为 1。未打印编号 `09` 的快照，轮询只打印当时的最新计数，不能补填分类或结果。 |
| 249–270 | `E25_LIVE_ENTER=2`；心跳 `20a/214/21e` 均 active=1；`E25_LIVE_LEAVE=2`。 |
| 271–302 | 尝试 `0d`，分类 6 页 1；`E25_LIVE_ENTER=3`，心跳 `228/232` 均 active=1，随后 `E25_LIVE_LEAVE=3`。 |
| 303–400 | 尝试 `0e–13`，分类 1–6、页均为 1；`E25_LIVE_ENTER=4`。 |
| 401–403 | `E25_DEADLINE → E25_CLOSE_REQUESTED → E25_BOTH_STOCK_SLOTS_VERIFIED`。主循环已退出，第四次退出只有最终计数。 |
| 404–463 | `ENTER/LEAVE=4/4`，`RENDER=43`，`UP/DOWN/RIGHT=9/13/16`，`OK1/OK10/OK104=0/0/0`，`VISITED=0x0f`，`RESTORE_MASK=0x3f`，`ERRORS/UNKNOWN_EXIT/OWNER_CHANGED=0`。确认与应用四字段均为 0，`REVISION/APPLIED_REVISION/INFLIGHT/FAILURE=0`，`DRAFT_CANCELED=4`，`CONFIRM_COUNT=0`，`LAST_EXIT_EVENT=2`，`WHEEL_UNKNOWN_FINAL=0`。 |
| 464–509 | 重打最后导航快照 `13`（分类 6 页 1），无新增尝试。`UI_LEVELS/LCD_UPDATES/EVF_UPDATES/OFF_COUNT=0`；`COMMIT_COUNT/APPLIED/RESTORED/EXPLICIT_OFF/PROFILES/ACTUAL/BACKEND_ERROR=0`；`CHANGE_MASK=0x01`，`ICON_RENDER/ICON_RESTORE/ICON_ERROR=43/4/0`。 |
| 510–570 | 输出 15 对事件汇总，最后为 `E25_PASS_MENU_STOCK_RESTORED`。 |

所有心跳 `ERR=0`。所有已打印导航快照均为 `MODE=1`、`ROW=0`、`ROOT_CATEGORY=CATEGORY`、`BLOCKED=GUARD_FAIL=0`。全日志无 `E25_LIVE_OWNER_CHANGED`、`E25_LIVE_UNKNOWN`、实时 `E25_WHEEL_UNKNOWN`、`E25_LEFT` 或 `E25_ICON_SET`。当前源码没有后两个独立日志标记，左退出分支处理事件 5，图标调用汇总到 render/restore/error。没有 Mode 2 预检、启动、校准、更新、应用或失败日志，也没有 hook 改变、提交上下文拒绝、异常停止或恢复未确认标记。

`E25_ACTIVE_EVENT/E25_EVENT_COUNT` 按事件号输出，以下均为十进制（事件 × 次数）：0×3、2×14、3×24、4×35、5×1、7×3、12×3、15×2、26×15、28×15、32×3、35×75、36×14、111×25、112×11。名称虽为 ACTIVE，计数点位于 owner/root 与 phase 检查之后、active 分支之前，且只统计小于 128 的事件，因此混有私有页外事件，也缺失未到计数点的事件。程序没有逐键时间戳或活动页关联，不能从汇总反推操作顺序。方向处理计数也有不同口径，例如事件 4 的 35 次包含 19 次导航尝试和 16 次页内右键。[preview.c:121–189](../../tools/e25_menu/preview.c#L121) · [installer.c:349–368](../../tools/e25_menu/installer.c#L349)

## 五个现象

1. **顶部无图标。已证实原创图标未接入，原厂星标的实际可见性缺失。** 原创 RGBA 资源和解码只进入主机测试，`build.sh` 未将其加入设备构建。设备 `paint` 调用 `icon_set`，使用临时原厂星资源，检查资源 ID 后调用布局；恢复检查原 ID。43 次图标 render、4 次 restore 和零错误证明相应代码路径执行，计数不测屏幕像素或可见性。E14 有机主观察到普通分类栏第七星、进入全屏子页后消失的证据。E21 记录了选中星资源与恢复，真实焦点仍在原厂第一分类，视觉需独立验收。若机主指星标占位也缺失，当前只可将观察页面、顶栏是否可见及原厂布局/刷新列为待核对，不能判定原厂资源坏或渲染失败。[E14 实机记录](../../docs/A7M3_403_E14_PREVIEW_TEST.md#实机结果2026-12-27) · [E21](../../docs/A7M3_403_E21_PRIVATE_VALUES.md) · [preview.c:40–60、72–91](../../tools/e25_menu/preview.c#L40) · [e25_astro_icon.inc](../../tools/e25_menu/e25_astro_icon.inc) · [build.sh](../../tools/e25_menu/build.sh)
2. **中央按键无效。已证实确认分支未执行，物理键映射缺失。** 页内接受十进制 1/10/104（十六进制 01/0a/68），三项分支计数与汇总均无命中，`CONFIRM_COUNT=0`。推断实键可能使用另一个 ID、通过别的输入路径，或发生在 active/owner/root/phase 不满足时。入口汇编会把未消费事件交回原厂；phase 忙时也可能消费候选而未到计数点。事件 7/12 或通知类 ID 都缺少与按键配对的证据，不能据此改映射；wheel unknown 为 0 也无法验收真实拨轮。[entry.S:6–13](../../tools/e25_menu/entry.S#L6) · [preview.c:121–193](../../tools/e25_menu/preview.c#L121)
3. **B 阶段 Mode 2 MED 退出无变色。已证实停在确认之前。** `CHANGE_MASK=1` 表示进入过显示行编辑分支，无法恢复当次草稿值或时序。右键改草稿，OK 才能写 confirmed；revision 变化才增加 `seq`，退出未确认则取消草稿。安装器在菜单关闭后看到新 seq 才复核上下文，依次 dispatch → `apply_snapshot` → complete，成功时更新 applied revision。日志无 seq 增量、派发回执或 UI 活动，此次未启动 Mode 2。实际 Mode 2 还需 LCD 预检，`ui_tick` 观察稳定 LCD→EVF→LCD 校准后才写 UI 颜色；即使将来出现 applied revision，仍需 UI 更新和可见效果核对。当前无法用本次日志评价后端颜色路径是否正常。Mode 2 应观察 LCD 菜单/UI，取景原色是预期。[preview.c:147–186](../../tools/e25_menu/preview.c#L147) · [e25_lifecycle.inc:123–166](../../tools/e25_menu/e25_lifecycle.inc#L123) · [installer.c:236–248、294–325](../../tools/e25_menu/installer.c#L236) · [ui_backend.inc:68–110](../../tools/e25_menu/ui_backend.inc#L68)
4. **重入显示 OFF。已证实符合未确认草稿取消。** `DRAFT_CANCELED=4`，最终 `confirmed.mode=applied.mode=0`，两 revision 均为 0；亮度字段 0 是 MED 编码。重入创建编辑代际并清空草稿字段，渲染没有对应草稿时读 confirmed；再次编辑才从 confirmed 初始化草稿，OFF 时亮度与 EVF 逻辑禁用。没有已确认值在重入时丢失的证据，主机跨重入回归通过。[preview.c:64–70、135–154](../../tools/e25_menu/preview.c#L64) · [e25_lifecycle.h:16–33](../../tools/e25_menu/e25_lifecycle.h#L16) · [e25_lifecycle.inc:84–103](../../tools/e25_menu/e25_lifecycle.inc#L84)
5. **多次尝试后菜单消失。已证实第四次进入后触发限时收尾；机主首次见到消失的相对时间缺失。** 主循环在可读 uptime 下从安装后约 150 秒截止，写关闭请求；关闭请求阻止新进入，事件或渲染回调清理页面，inactive 后核实两槽恢复。最后退出记录 2 在正常活动页是 Down，作为退出事件符合关闭请求分支，不能将它解释成日常 Down 会退出。最终四进四出、六文本恢复掩码 `0x3f`、四次星标恢复、owner 变化和错误均为 0。没有证据指向 owner 替换、hook 异常、后端故障或重启。若消失发生在截止之后且仅涉及 ASTRO，正常限时收尾足以解释；若早于截止，或原厂 MENU 同时打不开，仍需当时的界面与动作证据。[preview.c:93–118、124–159](../../tools/e25_menu/preview.c#L93) · [installer.c:278–292、331–368](../../tools/e25_menu/installer.c#L278)

## 待机主确认

- 缺的是原创望远镜图标、最右侧额外星标，还是整个顶栏（含原厂六项）。首次进入前、ASTRO 内、退出后各是什么画面，是否进入过全屏子页。
- 按中央键时是否仍在 ASTRO 设置页，选中哪一行，按前是否可见草稿 `*`，按后有无变化。阶段 A/B 的右键次数、波轮、中央键、左、MENU 与半按的顺序是什么。
- Mode 2 MED 的文字出现在带 `*` 的编辑态、已确认行，还是原厂右侧残留区域。退出后查看的是 LCD 的菜单/UI、取景图像还是 EVF，有无 LCD/EVF 切换。
- 第一次不能进入发生在启动后约多少秒，当时原厂 MENU 是否仍可用，回到第 6 分类第 1 页顶栏是否仍无法进入，是否发生休眠或重启。若已有现场视频、分阶段笔记或部署时的哈希记录，优先用它们对齐。

## 主机验证及下一步

日志检查器返回 pass，其 revision 相等检查在 0=0 时也成立，事件表只检查存在。结合机主记录，本次只通过程序收尾与原厂槽恢复。C 生命周期回归 9 组通过，Python E25 日志检查器 11 项、生命周期模型 25 项通过。现有 ELF 静态核对 blob 为 4024 B（4096 B 上限余 72 B），动态段无 `TEXTREL`，24 项动态重定位均为 blob 外的 `.rel.plt` 跳转槽。没有新 ELF，现有哈希清单沿用。

先用已有现场证据对齐按键、可见星标和首次消失时间。若后续单独安排验收，应在同一轮的限时窗口内先验证一次有可见草稿的中央确认与回执，再检查 LCD UI 和重入；单凭最终恢复标记不放行。此次只在主机上归档和分析，没有连接相机或执行设备操作。
