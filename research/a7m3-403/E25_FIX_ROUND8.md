# E25 第七轮实机收尾复核

[实机日志](../../tests/e25_menu/e25e.log) 1089 行、334 条 trace，归档逐字节一致。检查器判通过。

- 103–294 行：Mode 2 请求 profile 3，LCD→EVF→LCD 校准后记录 LCD MED 与 UI 应用，机主看到暖色。
- 516–528 行：Apply OFF 后退出，UI stock pair 恢复，三项取样均为白，`E25_UI_OFF_VERIFIED`。
- 707–716 行：Mode 1 请求 profile 1，`med_on` 返回 `PATCH_OK changed stage=5`、`ON_RESULT=0`。这次证实 **MED**，HIGH 未派发。内核装载提示 Operation canceled 与实验模块的返回约定并存，worker 以本次新鲜的 PATCH_OK/RESTORE_OK 状态为准。
- 884–918 行：第五次进入后最后几条 trace 仍为 active。910 行程序命中约 150 秒上限；911–916 行恢复 Mode 1 MED 至原厂 stage 0，返回 0；917 行打印关闭请求，918 行双槽核实。关闭请求是在恢复前写入，文本标记在恢复后才打印。最终排出的序号 0x14e 是 active 下的 Down（事件 2），汇总同样记录最后退出事件 2，符合关闭请求借事件完成清理。两槽恢复后，本次开机不会再次安装 ASTRO。
- 五进五出、文本恢复掩码 `0x3f`、图标恢复五次。1023 行 `E25_BACKEND_ERROR`、1031 行 `E25_ICON_ERROR` 后的值均为 0，属于终末统计。没有提前错误退出或恢复未确认。revision 与 applied revision 均为 5，`ACTUAL=0` 记录收尾后状态。

**已验收**：逐项 Apply、Mode 2 经校准后的 LCD MED、明确 OFF、Mode 1 MED 及正常限时恢复。**待验收**：星标首入可见性、无需 EVF 的首次校准方案、中央 OK 映射、Mode 1 HIGH 与 Mode 2 HIGH/EVF 等全矩阵。本轮 `UI_LEVELS=1`、`UI_EVF_UPDATES=0`，三个 OK 计数均为零；反向入口本轮计数也为零，沿用第六轮单项证据。日志通过不代替完整交互验收。

本次是预期限时行为，窗口对多步骤验收确实偏紧。先拆分为独立开机会话，保留每轮原厂恢复证据。若后续必须连贯验证完整流程，可单独评审具有硬上限的配置窗口、剩余时间提示和主动收尾入口，同时留有超时自动关闭。当前没有取消硬上限或调整驻留时间的实机必要性，不改源码或重建。现有 ELF SHA256 `22ee350c187a2a939db61eda4bf0524761b6454e0e90f4fdf4bd3a00d18088b4`，blob 3076 B，无 TEXTREL；本轮复跑日志检查器和 ELF 静态核对，沿用原构建 C 9 组与 Python 39 项结果。
