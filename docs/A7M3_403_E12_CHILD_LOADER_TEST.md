# E12 — 自有测试子进程加载器验证（A7M3 4.03）

E11B 已通过三轮原厂节点构造、七分类选择、属性查找和析构。E12 改为验证 ARM/Thumb 调用与停止/恢复机制：测试程序只能操作自己 fork 的单线程子进程，无 PTRACE_ATTACH、无外部 PID 参数，不访问 im.elf 的内存，不读写 Flash、Backup、MMIO。脚本只读 im.elf 的进程身份及启动时间。采用已通过 E10B 的同一 SO。真实相机主进程的多线程加载、锁、生命周期和 UI 绑定未验证。

**注意：** 本机 Sony 异常监控曾因独立测试 ELF 崩溃而重启相机。E12 使用正常 SIGSTOP 返回门，不故意触发非法指令或空指针异常；仍属首次实机验证。若断线、重启、STOP 或异常，停止，不重复执行。无需拍摄或切换显示。

## Windows 操作（一次）

把项目 `tests/e12_child_loader` 下三个文件复制到 `C:\A7M3`，可用 SHA256.txt 校验。若当前在 BusyBox #，按 Ctrl+C 返回平台 >。

平台 >：
```
push e12_child_loader.elf /tmp_network/e12_child_loader.elf
push e12_model.so /tmp_network/e12_model.so
push e12_run.sh /tmp_network/e12_run.sh
shell
```

BusyBox #：
```sh
/bin/busybox sh /tmp_network/e12_run.sh >/tmp_network/e12.log 2>&1
```

正常情况下数秒内结束，内部 20 秒超时。无需手动 cat。Ctrl+C 回平台 >：
```
pull /tmp_network/e12.log e12.log
```

将 e12.log 放进 A7M3 test。

## PASS 判据

- E12_OWN_CHILD_STOPPED
- E12_GPR_VFP_SAVED
- E12_THUMB_ARM_RETURN_OK
- 三次 E12_CHILD_DLOPEN_MODEL_DLCLOSE_OK
- E12_CONTEXT_RESTORED
- E12_PASS_OWN_CHILD_ONLY
- E12_PROCESS_EXIT=0
- E12_CAMERA_EPOCH_BEFORE 与 AFTER 相同，E12_RUN_END

STOP 表示未证明该能力，不是实际菜单修改失败。通过也只说明独立单线程测试子进程的上下文和函数调用机制可用，不等于真实主进程可安全注入。

## 实机结果
2026-12-27：全部 PASS，三轮加载/模型/卸载、完整上下文恢复，epoch 101→101，耗时 0.07s。转 E13。
