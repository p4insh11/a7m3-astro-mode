# A7M3 4.03 Mode 2 功能验收 — 2026-12-27

**阶段判定：RAM 原型功能验收 PASS，不是持久化部署验收。** U15/U16/U17 与 U20 联合证据；不再单独重复基本颜色测试，下一轮结合机内菜单。

## U20 实机结果

- 新启动进程 epoch 101，U13 LCD→EVF→LCD 通过，IO_SELFTEST_OK、PRECHECK_OK、POLL_INTERVAL 0.25。
- LCD tint ff101080；两次采样的其他两个颜色字仍为 ffffffff；EVF 时目标恢复 ffffffff。
- 用户确认真实照片回放、放大画面保持原色，测试最终自动恢复。
- 日志 APPLIED LCD、APPLIED EVF、RESTORE_ALREADY、STOCK_PAIR_OK、U20_END；E2 记 U20_EXIT 0。无 GUARD_FAIL / STOP / RESTORE_UNCONFIRMED。
- 最后一轮 LCD 请求出现在活动终止前约 0.31 秒，没有再次 APPLIED LCD；这轮不能单独证明该次返回 LCD 的染色，U16 先前验证了切换。集成后再测。
- U19 堆上界限制问题的修订通过本轮回归，但没有采样到本轮堆最大值，不能证明曾再次长到 0x403000。

## 功能范围

| 项目 | 判定 |
|---|---|
| LCD UI 红、取景原色 | PASS（U11/U15/U16/U20） |
| 实际照片回放及放大画面原色 | 用户实机确认 PASS（U20） |
| EVF 原色、自动面板切换 | PASS（U15/U16/U20；末次 LCD 再染色留集成） |
| 亮度 | U17 实测，25% 低档不采用；中档可用 |
| 定时退出和原色恢复 | U20 PASS |
| 开机自动生效、长时间运行、休眠唤醒、机内菜单开关、与 14bit 联合 | 未验收 |

本轮没有重新做 Mode 2 RAW 定量比较，也不声称已测试所有配置。脚本仅用于 ILCE-7M3 4.03 RAM 实验，仍需原厂对象识别、进程生命周期及失败回退。禁止强行越过守卫。无 Flash 写入。

## 本地证据（原始文件不随仓库发布）

| 文件 | bytes | SHA256 |
|---|---:|---|
| u20.log | 1116 | 560256e98303719326398200c03f03875d33274ffa511c718c53d41be6717104 |
| u20.samples | 140 | a02833044ca05889817c5c132dc5405ac8ffe90683b6cf1377dd6fd8e45c5e63 |
| e2.raw | 18624 | 56cad38037b9fbc8d955689690cad86883dec75ab9496d77d07d3f4ccb554bfe |
| e2.log | 6190 | 6dde85bea51927517bb7ae13e6cc52c8195305fc5a2ef6660dd00e317fba1e39 |
| u13.log-1 | 34 | 040feccf7862278e74cafa9f51573c8a59959b15095a6c4bcf5ef61e054d9831 |

下一步：E2 已确认真实根节点及初始化时机；继续只读分析菜单属性，设计原创 Astro Mode 菜单，集成两种显示模式和亮度、默认 EVF 原色。持久化需独立验收。
