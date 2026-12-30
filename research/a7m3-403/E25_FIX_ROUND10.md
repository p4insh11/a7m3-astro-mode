# E25 第十轮 · Mode 2 HIGH 应用与恢复

[实机日志](../../tests/e25_menu/e25g.log) 1124 行、369 条 trace，归档逐字节一致。

- 392–419 行：目标 profile 4，完成 LCD→EVF→LCD 校准，LCD HIGH 写入并读回 `ff1818c0`，相邻缓存跟踪匹配。后续稳定换屏重设面板，LCD HIGH 四次、EVF 白色三次，均有 `E25_UI_APPLIED`。这记录面板更新，单独的 profile 应用计数仍为 1，同档提交走 COMMIT_NO_CHANGE。最终 confirmed/applied 均为 Mode 2 HIGH、EVF OFF、B 门 TEST OFF、rev 4/4、commit 4。
- 943–957 行：最后一次观察到 EVF 后 UI 应用失败，随即两次 dirty 恢复失败，分别来自 tick 失败后的立即恢复及退出清理重试。旧版 TIMEOUT_OFF_RESULT=3 是共用字段，无 DEADLINE。随后关闭并核实双槽与文本掩码 0x3f。终末 actual=4 是未清零的逻辑档位，最终屏幕颜色未知。显示恢复未确认，是本轮实际失败。
- 中央键 OK1/10/104 仍全零。Mode 2 HIGH 着色及前几次换屏通过，本轮恢复失败。历史已验收 Mode 2 MED 明确 OFF、Mode 1 MED/HIGH 着色及正常限时恢复。待验收 HIGH 稳定切屏与 OFF 恢复、星标首入、中央实体键、EVF 暖色后端、原创资源接入及整体验收。

旧代码在 dirty 首读 2、复读 3 时失败；新版接受已请求的重绘，避免重复写。身份匹配、2/3 值域和 stock pair 双白验证均保留。细分失败诊断，错误清理用独立日志项。原日志缺 dirty 值，不能证明现场同一竞态。实际函数的主机替身模拟验证 7 条，包括 2→3、正常写入、原厂消费、未知值、读失败、身份失败及写失败。C 9 组、Python 39 项通过，旧日志仍判失败。新 ELF 哈希 a6df7d58d7c1b9f41c28311b7cb33460276a363dcfd12ebc5d5dc96e786d9150，blob 3076 B，无 TEXTREL。旧 ELF 备份为 tests/e25_menu/e25_preview_r7.elf。本轮未连接相机。

## 第十轮复测结果

[e25h.log](../../tests/e25_menu/e25h.log) 495 行、84 条 trace，逐字节归档。确认 Mode 2 HIGH，confirmed/applied 两者均为 Mode 2、HIGH、EVF OFF、B 门 TEST OFF，revision 和 Apply 次数均为 2。profile 4 派发，LCD→EVF→LCD 校准完成，HIGH 本地值及跟踪相邻缓存均读到 `ff1818c0`。第 215 行已正常离开 ASTRO，机主观察到颜色变化。

第 315 行到限时，随后 stock pair 核实，UI_LOCAL/ADJ1/ADJ2 都为 `ffffffff`。TIMEOUT_OFF_RESULT=0，双槽已核实，文本掩码 `0x3f`，最终 ACTUAL、BACKEND_ERROR、ICON_ERROR 均为 0，检查器判通过。没有 `E25_UI_DIRTY_*` 错误、`E25_ERROR_OFF_RESULT`、部分通过或未确认恢复。本次没有日志证明复读 2→3 的分支实际命中；成功读回证明本次限时恢复完成。

此次通过 HIGH 着色和限时恢复，尚未覆盖 HIGH 明确 Apply OFF 或反复稳定换屏（UI_EVF_UPDATES=0）。三个中央 OK 候选计数仍为 0。更新验收矩阵，现有 ELF 哈希已核对，未改代码或重建。

## E25 最终轮收档

[最终轮日志](../../tests/e25_menu/e25g.log-1) 共 613 行、161 条 trace，逐字节归档。207–250 行记录 profile 3、LCD→EVF→LCD 校准、LCD MED 及跟踪值本地/邻接 `ff101080`。机主确认回放、放大和 EVF 原色；该轮日志没有逐视图或 EVF 更新记录，不能独立对应这些画面。

434–446 行明确派发 OFF，随后两次 `E25_UI_DIRTY_UNEXPECTED=1` 及 `E25_UI_RESTORE_DIRTY_FAILED`，前者导致后端失败停止，后者为收尾重试；`E25_ERROR_OFF_RESULT=3` 后记录 CLOSE_REQUESTED 和双槽核实，无 DEADLINE。按源码，dirty 检查位于本地白值确认之后、stock pair 循环之前。EVF 原色与只影响 LCD UI 及本地已白相容，不能代替 LCD 相关缓存的确认。最终 confirmed OFF rev 2、applied MED rev 1，ACTUAL=3、FAILURE=1，双槽及六标签已恢复，显示恢复未确认。日志检查器判失败。

核心功能可按历史分轮证据归档，末轮恢复和整体验收保留未通过。dirty=1 是真实的协议覆盖缺口，安全拒绝本身符合预期；该值的语义及正确恢复办法无可靠证据。机主停止循环测试，沿用当前 ELF，不接受未知 dirty 值或强写。剩余项为中央键映射、星标首入、原创图标、HIGH 稳定换屏与明确 OFF、B 门 TEST 流程和整体矩阵；EVF 暖色物理后端已放弃。
