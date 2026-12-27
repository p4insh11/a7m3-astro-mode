# E21 — 独立测试值与第七星标 (4.03)

E20 实机 PASS：进入/退出各 3 次，渲染 11 次，上下移动 1/7 次，行 mask 0x07，标题恢复 0x3f，两槽恢复，err=0。确认候选事件 1/10/104 均为零，三项数值未变化，不能称确认功能通过。E21 改为右键切换，左键退出，保留中央候选及所有 active 事件统计；可同时检验第七星标。使用 E14 的预留控件和第六分类已知 selected 星资源，真实选中条仍在原厂第1分类，不改原厂 root。右侧原厂显示值仍为画布遗留，不代表测试设置。独立值在一次实验内保留，关机清除，全部仅内存，未接入实际显示、B门或其他拍摄功能。选中行靠 > 标记。

## Windows（一次）

正常关机重开、关闭休眠、电量足，不拍摄/写卡。第1和第6分类先各切到第1页，按上直到分类栏。退出菜单。

将 tests/e21_proto/e21_preview.elf 放入 C:\A7M3。

PowerShell:
```powershell
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
平台 >:
```
push e21_preview.elf /tmp_network/e21_preview.elf
shell
```
BusyBox #:
```sh
(trap '' HUP; /tmp_network/e21_preview.elf) </dev/null >/tmp_network/e21.log 2>&1 &
```
Ctrl+C 回到平台 >，exit，开始计时。

- 0–20s：打开 MENU，选第六星标分类第1页，在顶部分类栏按右一次。确认 ASTRO TEST 页出现，并观察最右是否有第七星标。 
- 20–50s：仅在 ASTRO TEST 页内，首行右一次（Display OFF→LCD red）；下、右（Brightness MED→HIGH）；下、右（14-bit BULB OFF→ON）。这些是模拟值，相机画面不会实际变红。
- 50–65s：左键退出，观察原厂文字及第七图标是否恢复；有时间右键再次进入看数值是否保留，再左退出。不必按中央确认键。若没有测试页或视觉异常，不再按右，直接取回日志。
- 105s 后重连 service shell，平台 >：
```
pull /tmp_network/e21.log e21.log
```
反馈：三项值变化、第七星标、退出恢复。E21_PASS_PRIVATE_MENU_RESTORED = change_mask=7，文本恢复及图标 ID 恢复通过、两槽恢复、无错误；视觉仍需确认。若异常、日志 STOP 或未恢复，正常关机重开，不重复。此为 E14/E20 两已验证路径的组合，selected 星资源与右键分支首次联合实测，仍有实验风险。

## 后端集成前提

菜单值与已应用的功能状态分离：测试值不是实际状态；下一版需要命令请求、机外或独立 worker 执行、状态读回及失败恢复。Mode1 D17/D18 需具体机身状态守卫；Mode2 U20 依赖本次启动的对象身份与 U13 面板证据，不能把旧堆地址跨开机复用；BULB14 的实机 RAM patch/off 需独立状态验证，不和显示补丁一并盲开。优先在此菜单验收后选择一个已验证功能做第一条实用闭环，随后再补其他。

## 实机结果（2026-12-27）

E21_PASS_PRIVATE_MENU_RESTORED：enter=1、render=6、down=2、right=3、leave=1、visited=7、change_mask=7，三个独立私有值均为1；六文本恢复、图标恢复、两原厂槽恢复、错误和未知退出均为0。日志证明星图标资源调用与恢复成功，不单独证明其视觉效果。下一轮 E22 才将菜单请求关联实际显示后端。
