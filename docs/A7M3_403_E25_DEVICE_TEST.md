# E25 第七分类设备验收（ILCE-7M3 4.03）

当前 ELF 为 `59239d88d8e5fe5c87004df9be88cbb43fd01b743bd2d2c34e812b56605a62d3`，55,700 B，两次独立构建逐字节一致。主 blob 4092 B，辅助代码 1004 B。动态段无 TEXTREL、RELCOUNT，两段拷贝代码均无动态重定位。当前两行及模块联动通过主机检查，尚未上机。历史占位版已验证直退与核心归还，重开后仅增加 `PUBLISH_VERIFIED` 的历史日志不足以证明进入了第七类。

使用[操作手册](A7M3_403_E25_OPERATION_MANUAL.md)的冷启动、空闲和回执约束。每次按 MENU 关闭后固定等 **12 秒**，重开后等 **5 秒**，先按 **上**到顶部分类栏，再按第 6 类 **右**或第 1 类 **左**进入第七类。第一轮 15 秒打开 MENU，150 秒前最终退出，160 秒后取日志。阶段间独立冷启动。

## 画面和操作

| 阶段 | 操作 | 预期 |
| --- | --- | --- |
| A | 初次进入；查看两行、上下导航和星标；第七类按 MENU 直退；再打开并进入第七类 | `14-bit Bulb` 和 `Disable Star Eater` 均显示原厂 OFF。正常和选中星标、上下导航、两次进入和关闭均可见。没有模块调用 |
| B | 第一行确认 ON、关闭、等待并重入；确认 OFF、关闭、等待并重入 | 两行值分别为 ON/OFF，再恢复 OFF/OFF。R4 启用与恢复各有本次回执 |
| C | 第二行确认 ON、关闭、等待并重入；确认 OFF、关闭、等待并重入 | 两行值分别为 OFF/ON，再恢复 OFF/OFF。Lim28 启用与恢复各有本次回执。完成 S5 风险复核及批准后才执行 |

第 1 行 proc ID 为 `0x7f02`，第 2 行为 `0x7f03`。原厂 manager 只在这两个扩展 ID 上读写菜单状态，确认之后的目标状态与模块已核验状态分别记录。两行独立，暖红 UI 后端未参与这一轮。

## 事后日志判据

- **两个标题与值**。核对眼见标题及原厂 OFF/ON 值，`E25_TEXT_BULB_HITS` / `E25_TEXT_LIM28_HITS` 都应大于 0，`E25_TEXT_REENTRY` 为 0。每次 `E25_PUBLISH_VERIFIED` 后的 `E25_MENU_BULB` / `E25_MENU_LIM28` 应与各次重开观察一致。标题命中证明进入了文字回调，实际字形仍须目视。
- **重开导航**。初次进入和每次重入都应有新增的 `E25_LIVE_ENTER`。用随后的 `E25_LIVE_ENTER_AFTER_CLOSE_CYCLE` 将进入事件对应到上次关闭计数。关闭周期、`E25_SESSION_REARM`、发布、进入按顺序核对。选中星标读回为 `020cc12f`，正常资源为 `020cc117`。
- **关闭与模块提交**。先有原厂根和 manager 交还及关闭返回（`E25_CLOSE_PREP=00000003`、`E25_CLOSE_STAGE=00000003`），再有 `E25_SESSION_COMMIT_CYCLE` / `E25_SESSION_COMMIT_REVISION`，随后才有模块回执和 rearm。阶段 A 不应出现提交或任何 `insmod` 回执。
- **R4**。标签 `a7m3_bulb14:`。ON 要求新行 `PATCH_OK changed 96-byte verified; experimental`；OFF 接受 `RESTORE_OK changed` 或 `RESTORE_OK already`，均须有完整 `96-byte verified; experimental`。结果 `E25_BULB_RESULT` 应为 0。
- **Lim28**。标签 `a7m3_lim28:`。ON 接受 `PATCH_OK changed target 00->01` 或 `PATCH_OK already target 01->01`。OFF 接受 `RESTORE_OK changed target 01->00` 或 `RESTORE_OK already target 00->00`。均须有完整 `8-byte window verified; experimental`。结果 `E25_LIM28_RESULT` 应为 0。ON 的 `already` 单独记录，不能计为观察到切换。
- **收尾**。`E25_NATIVE_ROOT_STOCK`、`E25_NATIVE_MANAGER_STOCK`、`E25_NATIVE_SLOTS_STOCK` 均为 1，有 `E25_TEXT_TRIAL_SLOT_RESTORED`，`E25_RESTORE_UNCONFIRMED*` 缺席。正常验证 OFF 后 `E25_ACTUAL`、`E25_MODULE_UNKNOWN`、`E25_RUN_ERROR` 均为 0，applied revision 与确认 revision 相等。若收尾主动 OFF，`E25_RESTORED` 是经回执恢复的模块位掩码，R4 为 1、Lim28 为 2。历史 applied 字段仍表示最后一次菜单提交。
- **旧控件**。`E25_CLOSE_CORE_RESTORED_WIDGET_UNCONFIRMED` 与退出码 2 表示核心读回已确认、旧控件待核验。记录 `E25_WIDGET_UNCONFIRMED_COUNT`，保留完整日志，不写旧控件来补缺失证据。

`REFUSED`、`FAILED`、临界回执、缺少新 dmesg 或任一 `E25_STOP_*` 均停止新提交及重发。仅对已经确认 ON 且状态未变为未知的模块，在安全关闭边界尝试恢复。Linux 侧读回不能证明 RTOS 采纳、跨核同步、实际 RAW 位深或空间滤波效果。Lim28 运行期 8 字节与 CamShadow 写回尚未闭合。曝光或写卡时禁止加载。模块名称与哈希见[离线报告](../research/a7m3-403/E25_DUAL_BACKEND_OFFLINE.md)。
