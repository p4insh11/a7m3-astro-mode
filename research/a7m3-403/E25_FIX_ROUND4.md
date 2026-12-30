# E25 第四轮诊断修订

[第三轮实机日志](../../tests/e25_menu/e25c.log) 471 行、98 条追踪。Apply 真正产生三次确认与 seq/revision 3，最终 confirmed 为 Mode 1 HIGH、EVF ON、Bulb OFF。覆盖掩码 0x07 未记录对 Bulb 的编辑，无法确认机主口述的每次按键。安装器退出后派发最后快照，`DESIRED=2`，HIGH 模块返回 `PATCH_REFUSED signature/state/source mismatch; no write`。模块把签名、LCD 起始阶段和 LCD gate 的拒绝合并到同一句，现有日志无法细分。Mode 2 未派发，不能判定它的后端坏。Applied revision 0，failure 1。

后端错误 2 使安装器请求关闭并卸载 ASTRO。双槽已核实，六主标签恢复 0x3f、图标恢复 3，最终 `E25_RESTORE_UNCONFIRMED_POWER_CYCLE` 表示显示后端状态仍未获证实。没有证据表明关机请求或双槽恢复失败。序号 0x41 是分类 1 页 1 行 0 的 Left（inactive、双守卫通过、phase 空闲），0x42 又收到 Left（active、owner 相等、双守卫通过、phase 空闲）。live 计数第二进第二出，证实反向入口有效但随即退出。两条记录没有按键时间，无法区分重复输入和用户再按。

## 实现与交付审查

- 反向进入后忽略首次页内方向操作或确认前的 Left；MENU、关闭请求及正向入口的 Left 仍走原路径；关闭请求依赖后续事件或渲染回调完成清理。入口仍要求原厂分类 1 页 1 顶栏和原守卫，计数器帮助核对。首次编辑前若需退出，按 MENU。重复 Left 在已有其他页内操作后仍可能退出，这是当前边界。
- HIGH worker 将新鲜、明确的 `PATCH_REFUSED … no write` 与一般拒绝、已开启、部分应用、缺新日志分开。只增加诊断，保留原始签名/状态守卫、后端失败停止及恢复未确认结论。没有在不知实际来源时继续跑、放行写入或声称 HIGH 已修复。Mode 2 的 armed 回执只表明请求启动，实际需校准后的 UI 日志和画面。
- 本地 A7R3 的 `src/modules/a7r3_native_tab7.c` 构建原生子树，保留六个原节点并替换根子表和 count，原厂绘制与导航为基础，配合列表刷新、文案及动作机制；卸载先归一化第七类选中索引，再恢复 count、子表和槽。`src/entries/demo_native_tab7.c` 管理工作线程和启停。A7M3 当前复用第一页画布，原生第七类路线适合独立做根、控件与缓存一致性验证；改菜单架构不会消除显示来源守卫拒绝。此次沿用私有页，未移植任何 R3 专用产物。
- 主机自检：trace 对账；反向门控不改变 request/MENU 退出；状态结构大小编译断言；worker 六种日志分类用替身验证；C 9 组、Python 39 项；无 TEXTREL，PLT 重定位保留，blob 3052 B；检查器正确判定旧日志失败。新哈希 `cf452ebe6aba05ab941367b697bc474cc7371107c15965ae37157b4d242ababc`，旧 ELF 备份为 `tests/e25_menu/e25_preview_r3.elf`。主机测试不覆盖相机事件时序或来源现场状态。
- 下次先单独验证反向进入及 Mode 2 MED，跟踪 UI 校准、实际颜色与恢复。Mode 1 HIGH 仍需独立的只读现场证据区分签名、来源和 LCD 状态，不能用再跑同路径替代诊断。未连接设备。

交付前审核发现本轮可能覆盖重入编辑，且连续 Left 屏蔽无次数上限，已在[第五轮审核修订](E25_FIX_ROUND5.md)中处理。
