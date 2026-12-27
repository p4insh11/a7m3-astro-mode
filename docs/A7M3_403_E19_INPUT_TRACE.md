# E19 — 一次采齐真实菜单输入 (ILCE-7M3 4.03)

E18: 17 次回调，六标题 mask=0x3f，用户见到新文字，切出后原文恢复。原厂 root/count 未变，回调 slot 恢复。因页面/对象/资源守卫之一进入 phase4（无详细错误位），未确认六标题逐项恢复及行移动。不要重测 E18。

E19 仅记录真实 ViewSettingMenu 实例处理事件之前的标量（事件编号、模式、分类、页、行、锁及对象标记），不保存旧对象供解引用。原厂函数始终接收原参数，原厂行为完全不拦截。不修改菜单文字、设置、导航、Flash、Backup 属性。使用与 E18 同类临时 RAM 回调安装机制，另一个原厂槽位首次实机使用，仍有重启风险。93 秒左右自动恢复 slot，不回收匿名映射。

## 一次操作（Windows）

相机正常关机重开、充足电量、停止拍摄/写卡，关闭自动休眠。将 tests/e19_input_trace/e19_preview.elf 放入 C:\A7M3。PowerShell:

```powershell
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```

平台 >:

```
push e19_preview.elf /tmp_network/e19_preview.elf
shell
```

BusyBox #:

```sh
(trap '' HUP; /tmp_network/e19_preview.elf) </dev/null >/tmp_network/e19.log 2>&1 &
```

Ctrl+C 返回平台 >，exit。正常相机操作：

- 0–25 秒：打开 MENU，选第六分类（星标原厂分类），停在分类栏，右一次、左一次；如果不方便，不必强求，记下实际动作。
- 25–50 秒：进入一个有正常菜单行的分类，按下、上各一次，再选中“显示屏亮度”并按中央 OK 进入，不修改值；按 MENU 返回。
- 50–75 秒：退出到取景，再进入 MENU，左右各移动一次。
- 110 秒后重新连接 service shell；在平台 > 拉回：

```
pull /tmp_network/e19.log e19.log
```

E19_END_INPUT_TRACE_STOCK_RESTORED = 安装及收集结束，slot 已恢复；并不等于方向/确认键全覆盖，需分析实际日志。如果异常重启、STOP 或日志缺失，不要重试，正常关机重开；卡死时遵循既有恢复方式。

## 静态核查

ViewSettingMenu 主 vptr 0x87b600 的 +0xf8（0x87b6f8）R_ARM_RELATIVE 指向 0x21fd8f Thumb 分发表；事件 2/3/4/5 尾调下/上/右/左路径。输入确认/取消需实机相关性；104 是候选 widget proposal，不能直接当 OK。记录所有事件，不把编号解释为按键，直到与有序测试匹配。ARM wrapper 保留调用参数和 LR，直接尾跳原函数，代码块 556 字节，数据 3860 字节，無外部代码重定位；原函数签名、库 FNV、vptr、原厂根以及 E18 原厂槽位先核对。仅设备端临时 RAM，未经实机测试。

## 实机结果
E19_END_INPUT_TRACE_STOCK_RESTORED，96事件、54唯一、零溢出。2/3/4/5确认方向；事件4从6回绕1，5返回6；事件15后出现新owner。1/104本轮未出现，10记录一次，静态确认为设置入口。
