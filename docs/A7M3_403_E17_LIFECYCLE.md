# E17 — 合并菜单生命周期验收（只读）

E16 已成功获得唯一 ViewSettingMenu 以及六行原厂属性，无需重复。原厂 0x21e3a6–0x21e3b8 在菜单清理路径把 view+0x134 的分类编号以一字节交给 BackupManager::Bkup_Write，只有正值条件，未在此处检查 <=6。需要避免把实验编号 7 交给该路径。E17 一次采集确认所有原厂类别属性（特别是 0x13）、全屏子菜单、关闭菜单、重新打开菜单时的对象/状态。采集期间不改变任何拍摄设置，不写进程内存、Flash 或原厂配置，不加载模块。

## Windows

将 tests/e17_lifecycle/e17_lifecycle.elf 放进 C:\A7M3。相机 4.03，正常开机，关闭自动休眠。无需之前测试文件。

PowerShell：
```powershell
cd C:\A7M3
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```

平台提示符：
```text
push e17_lifecycle.elf /tmp_network/e17_lifecycle.elf
shell
```

BusyBox：
```sh
(trap '' HUP; /bin/busybox sleep 30; /tmp_network/e17_lifecycle.elf; echo E17_RC=$?) </dev/null >/tmp_network/e17.log 2>&1 &
```

从命令执行时开始计时，Ctrl+C 后在平台输入 exit。保持 LCD，不触发 EVF。

| 时间（秒） | 操作 |
|---|---|
| 10–45 | 打开原厂 MENU，停留任一正常分类 |
| 45–70 | 进入已有全屏子菜单（例如显示屏亮度），不修改值 |
| 70–95 | 返回原厂 MENU |
| 95–120 | 退出 MENU，保持拍摄界面 |
| 120–155 | 重新打开 MENU，保持不动 |

由于首次扫描耗时未知，各阶段存在数秒偏移；日志记录实际 uptime。155秒后重新进入 serviceshell，在平台提示符（不要进入 shell）执行：
```text
pull /tmp_network/e17.log e17.log
exit
```

将 e17.log 放入 A7M3 TEST。若出现 STOP、重启或无日志，反馈一次即可，无需重复或还原。此程序只读，但旧内核下仍不能排除异常。若结果显示某个阶段采集时间与操作不同，先按日志分析，不默认要求重测。

期望输出：SIGNATURES_OK、5个 STAGE、各分类属性、OWNER_SAME/OWNER_ABSENT_OR_REUSED、E17_END_READ_ONLY。仅验证结构与生命周期，不代表七分类功能已实现；本地构建通过，等待实机。

## 实机结果
E17_END_READ_ONLY / E17_RC=0。旧 owner 0x26ed1cd0 关闭后消失，重新进入为 0x28802130；六分类属性齐全。stage1 与 stage2 相同，不能据此辨别全屏。
