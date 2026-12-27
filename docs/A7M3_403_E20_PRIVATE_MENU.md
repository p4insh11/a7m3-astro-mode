# E20 — 可操作的天文菜单原型，ILCE-7M3 4.03

E19 实机成功：96 事件，54 唯一记录，无溢出，左右/上下的代码对应 4/5/3/2；第六分类右键回绕第 1 分类，退出重开两位不同 owner。事件 10 静态通往设置入口，1 通往弹层入口，104 是控件提案，均不可在测试页转发给原厂。本次将三个候选事件仅用于独立测试状态，记录具体来源；不改变拍摄、显示、设置、菜单根、Flash 或备份。不是最终第七分类，仍借用原厂第一分类第一页作为画布，右侧数值和第一分类选中图标仍属原厂，不代表测试值。选中行以标题前 > 标记。第六行 ASTRO TEST - LEFT EXIT。右/左退出恢复，菜单键退出正常。本次首次同时使用两已验证槽以及原厂 getWidget 接口，可能重启；不写 Flash，临时 RAM 状态。

## 操作（一次）

1. 正常关机重开，电池足、不拍摄写卡、关闭休眠。先在相机 MENU 把第一个相机分类切到第1页，再把第六个星标分类切到第1页，按上直到位于分类栏（左右能切换大分类）。退出 MENU。把 tests/e20_proto/e20_preview.elf 放进 C:\A7M3。
2. PowerShell:
```powershell
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
平台 >:
```
push e20_preview.elf /tmp_network/e20_preview.elf
shell
```
BusyBox #:
```sh
(trap '' HUP; /tmp_network/e20_preview.elf) </dev/null >/tmp_network/e20.log 2>&1 &
```
Ctrl+C回到平台 >，exit，同时开始计时。
3. 0–25 秒：打开 MENU，来到第六星标分类第1页，分类栏右键一次，画面应出现 ASTRO TEST 页，首行 > Display: OFF。若没有显示 ASTRO TEST，**不按 OK**，直接跳到取日志。
4. 25–55 秒：若确实显示 ASTRO TEST，先中央确认一次，观察 Display 变化；按下选择 Brightness，中央确认；按下选择 14-bit BULB，中央确认；按上回到 Brightness。始终确认 ASTRO TEST 文字在屏幕，然后才按中央键。所有值只存在测试内存。
5. 55–80 秒：左键退出，确认原文返回。若正常且有时间，右键再次进入，再左键退出；回到正常菜单。
6. 启动 125 秒后，重进 serviceshell，平台 > 直接 pull：
```
pull /tmp_network/e20.log e20.log
```
反馈：是否显示、> 移动、三个测试值变化、左退出恢复、再次进入。若未恢复或异常重启，不重试，正常关机重开（确实卡死时采用已有恢复方式）。E20_PASS_PRIVATE_MENU_RESTORED 是两槽与资源恢复初步证据，需结合视觉/键计数；PARTIAL 或 STOP 不等于完成。若日志 E20_STOP_ACTIVE_POWER_CYCLE，立即正常关机，不做更多菜单操作。

## 构建

ARM 交叉编译成功；复制代码范围小于一页，重定位均内部 PC 相对分支。两槽先核对原始签名和地址，renderer 先发布、input 后发布；仅在 private active 清除之后恢复两槽，匿名页保留。若无法确认退出，不强制把带测试文字的 UI 交还原厂确认键；要求关机。原厂 getter 与 renderer getter 在固定版本路径静态核查；未实机验证联合工作。

## 实机结果
E20_PASS_PRIVATE_MENU_RESTORED；进入/退出各3次，渲染11，上1/下7，VISITED=7，RESTORE_MASK=63，ERROR=0，两槽恢复。OK1/10/104 全零，三个测试值均0，确认值修改未验证。无独立视觉报告。
