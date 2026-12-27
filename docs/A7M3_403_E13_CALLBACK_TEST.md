# E13 — 实机原生菜单回调和自动恢复

E12 三轮子进程调用、动态加载、GPR/VFP 恢复实机通过，耗时 0.07 秒，im.elf epoch=101 未变。E13 首次对真实菜单进程的一个已核实 vtable slot 进行临时挂钩。无 dlopen、无持久化、无根树/拍摄设置/Flash/MMIO 修改。首先校验 4.03 的 viewUnified2、libObj、libc 文件长度和 FNV、真实 ARM SVC、native 布局签名、根结构和原 vtable 槽。仅对固定 im.elf PID 163 使用短时 ptrace 系统调用，分配 8 KiB 匿名 RAM（代码 RX，数据 RW），每次恢复并核对 GPR/VFP。回调确认真实 PAS_MenuListTab vptr、root、两组第七控件 vptr、root count 后记录参数、原始计数、第七控件和实际调用线程 TID，以有界 CAS 恢复槽，再 tail-call 原厂函数。超时 60 秒核对并恢复原槽；代码页保留至正常关机，不抢先 unmap。该包首次实机测试，局部异常仍可能触发 Sony 监控重启；异常停止后不重复执行。

## Windows 一次测试

将 tests/e13_callback/e13_callback.elf 复制到 C:\A7M3，可对照 SHA256.txt。确保相机没有拍摄、正在写卡或休眠。仅使用本包，不再运行旧 E12/E11B。如果当前在 BusyBox #，Ctrl+C 返回平台 >。

平台 >：
```
push e13_callback.elf /tmp_network/e13_callback.elf
shell
```

BusyBox #：
```sh
(trap '' HUP; /tmp_network/e13_callback.elf) </dev/null >/tmp_network/e13.log 2>&1 &
```

Ctrl+C 返回平台 >，输入 exit。退出 service mode 后立即进入 MENU，左右切换两三个原厂分类，再退出菜单。保持相机开机，等待脚本启动后约 65 秒。无需拍摄或进行任何其他操作。这一轮不应出现可见新标签。

PowerShell：
```powershell
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```

平台 >：
```
pull /tmp_network/e13.log e13.log
```

放入 A7M3 TEST。

预期 E13_ARMED_ONE_SHOT、E13_STOCK_SLOT_VERIFIED、E13_PASS_CALLBACK_STOCK_RESTORED。额外记录 E13_CALLBACK_TID 等。E13_TIMEOUT_NO_CALLBACK 表示未捕获匹配且外部恢复成功，不是菜单损坏。E13_STOP_*、E13_RESTORE_UNCONFIRMED 或重启均停止，不重试。若仍能正常进入 shell 且怀疑恢复未完成，执行一次：
```sh
/tmp_network/e13_callback.elf restore
```
该模式仅依据相同进程 epoch、精确代码参数及映射身份恢复原槽；若不能确认，正常关机或必要时按用户已有断电恢复流程，不尝试其他写入。不要删除 e13.state 或再次运行本包；下次正常重启 RAM 状态消失。

## 当前边界

E13 通过只证明实际 UI 回调、控件与回滚，尚不新增第七标签。下一轮才尝试原厂六分类与新增独立分支的真实布局和导航事务。E13 交叉编译、静态反汇编、ELF 检查通过，未运行在实机上；没有将 E12 单线程结果等同于 im.elf 多线程安全证明。

## 实机结果
2026-12-27 PASS：实际回调命中、根 count=6，两组第七控件 vptr 匹配，原厂 slot 自动恢复（SELF_RESTORE_STATUS=1），原始日志 tests/e13_callback/e13.log。E13 不必重复。
