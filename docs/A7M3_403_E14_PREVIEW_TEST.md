# E14 — 第七分类图标预览与原厂回滚（A7M3 4.03）

E13 实机 PASS，已证明真实菜单回调及 slot 自动恢复。E14 在原生回调中对私有七节点影子树执行原厂 count/index 只读查询，再使用原厂预留第七 icon 的 native setter/placement 显示一个重复的原厂分类图标。影子树从不绑定到 live widget；原厂六分类根、导航、设置、拍摄与 Flash 不修改。第七图标暂时不可选，不是最终扩展菜单。测试结束于原生回调内恢复原 icon ID 并隐藏第七槽，恢复原 vtable slot。若无匹配回调则不能确认显示恢复，必须重启。不释放仍可能在途的匿名 RAM 页。

## Windows 操作（只需一次）

将 tests/e14_preview/e14_preview.elf 复制到 C:\A7M3（SHA256 见同目录）。相机电量充足、未拍摄/写卡、尽量关闭自动休眠。先正常关机再开机，以清除 E13 的 RAM 状态；只使用 E14。Windows PowerShell 执行：

```powershell
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```

平台 >：
```
push e14_preview.elf /tmp_network/e14_preview.elf
shell
```

BusyBox #：
```sh
(trap '' HUP; /tmp_network/e14_preview.elf) </dev/null >/tmp_network/e14.log 2>&1 &
```

Ctrl+C 回到平台 >，输入 exit。立刻进入 MENU，切换一次正常分类，查看最右边是否多一个图标。不要尝试选择第七图标。停留 MENU，启动后约 40 秒切换两三个原厂分类以触发恢复；观察第七图标是否消失、原厂分类是否正常。启动后约 80 秒再切换一次，约 110 秒后退出菜单。

重新进入 serviceshell，在平台 >（不是 BusyBox #）：

```
pull /tmp_network/e14.log e14.log
```

放入 A7M3 TEST，报告：第七图标有无/位置、六分类切换是否正常、图标是否消失。有异常或意外重启，不要重试；正常关机（若确实卡死，遵循已有断电恢复流程）。如已恢复但日志显示未确认，仍应正常关机。确认成功标志 E14_PASS_SHADOW7_PREVIEW_RESTORED；它不证明第七分类导航已实现。实际显示情况以用户肉眼观察为准。

## 边界
交叉编译和静态审计通过，未实机运行 E14。首次调用原厂控件 setter/placement 并在实际菜单回调中查询独立七节点候选，仍存在固件异常或重启风险。为减少风险，这次仅一个图标，不改动 bar 及共享菜单根，也不附加 14bit/天文显示设置。

## 实机结果（2026-12-27）
E14_PASS_SHADOW7_PREVIEW_RESTORED。55 次回调命中 (0x37)，error=0，私有树 count=7，原厂 root=0x15b1d3dc 前后一致，实际 widget count=6，原 icon ID 与 slot 回滚均核实。用户反馈左右移动、非全屏子菜单中第七图标持续显示；进入全屏子菜单（如显示屏亮度）时图标消失。这符合分类栏从视图中隐藏这一解释，尚未独立验证全屏退出后的生命周期。本轮不重跑。
