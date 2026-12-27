# E15 — 分类/页面/设置行原生选择与导航采集（4.03）
E14 实机确认第七星形图标、55 次回调、原厂槽及图标恢复。星形为原厂第六分类资源 0x020cc117，本轮不再显示重复星形。
E15 一次运行完成两项：(1) 真正菜单回调内使用原厂 CmnViewSettingNode 方法验证完全独立的 7 分类、1 扩展页、5 设置行，8 轮进入第七分类、逐行选择、返回第六/第一分类；(2) 实机六分类的计数/选择缓存及选中节点属性采样，包括每个选中页最多六行。仅测试私有树，绝不把私有树发布到原厂活动 root，不能实际选择第七分类或更改拍摄参数。只有临时 callback slot RAM 挂钩，回调边界和回滚沿用 E13/E14。没有 Flash/MMIO 写入。原生选择调用首次在真实 UI 线程运行，仍有异常或重启风险。
## Windows 一次测试
复制 tests/e15_navigation/e15_preview.elf 至 C:\A7M3，先正常关机再开机，关闭自动休眠，避免正在写卡或曝光。PowerShell：
```powershell
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
平台 >：
```
push e15_preview.elf /tmp_network/e15_preview.elf
shell
```
BusyBox #：
```sh
(trap '' HUP; /tmp_network/e15_preview.elf) </dev/null >/tmp_network/e15.log 2>&1 &
```
Ctrl+C 返回 >，输入 exit，立即进入 MENU。启动后：
- 0–45 秒：从第一个原厂分类逐个向右移动至第六个，每类停 3–5 秒；其中分类页和设置行上下移动几次。
- 45–65 秒：选一个非全屏设置弹窗，打开再取消，进入显示屏亮度全屏页再取消（不要修改设置）。
- 70–90 秒：保持 MENU，左右移动两三次，触发回调恢复。90 秒后退出菜单。
重新进入 serviceshell，在平台 >：
```
pull /tmp_network/e15.log e15.log
```
放入 A7M3 TEST。预期 E15_PASS_PRIVATE_NAV_STOCK_RESTORED、E15_CYCLES=00000008、E15_TAB_MASK=0000003f（若未覆盖所有分类，仍保留现有结果，不重复，仅报告缺项）。E15_PASS 只证明私有树选择和原厂 slot 恢复，真实第七分类导航未接通。若 STOP 或异常重启，不重复，正常关机；如卡死沿用已有断电恢复流程。E15_PRIVATE_TREE_OK_EXTERNAL_RESTORE 表示私有树通过但仅外部确认恢复 slot，仍应关机清除临时页。
## 构建
ARM ELF32 交叉编译通过，独立 blob 0x9c4 字节，无代码 section relocation；无 ARM 实机执行。相机 firmware 4.03 exact file size/FNV 检查；不能用于其他版本。

## 2026-12-27 实机结果
**PASS（私有树范围内）**。证据 tests/e15_navigation/e15.log，SHA256 e547fe6103edaaa351907fff15e10aeb7a8745c9f8fcb7dc46c203b8dce5087b。
- 188 次回调，8/8 导航循环，32 个状态采样，六分类 mask=0x3f。
- E15_ERROR=0，STAGE=5，E15_STOCK_SLOT_VERIFIED，E15_RESTORED=1，最终 E15_PASS_PRIVATE_NAV_STOCK_RESTORED。
- 取得前五个分类当前页属性，第六分类 PAGE_SAMPLE_SKIPPED。前五个设置行均 ROW_SAMPLE_SKIPPED，不能宣称真实行属性验证通过；这类跳过不影响独立树导航验收。
- 无需重复 E15；未发布真实第七分类，未执行真实功能，未验证正常关机/析构所有权。
