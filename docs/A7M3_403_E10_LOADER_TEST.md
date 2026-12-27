# E10 — 一次性加载 ABI / 菜单生命周期自检（4.03）

**E10 实机已发生异常监控（PC=0），疑似重启。旧版本停止使用，不要再次运行本手册命令。** 本地堆栈与 ELF 已定位为独立 SO 的内部 PLT/GOT 跳转。修订构建已消除内部 JUMP_SLOT；等待确认相机恢复正常，未实机验证。以下保留历史操作作为故障记录。

E8 已结束结构采集。E10 独立进程验证原厂 glibc 2.11.2 的 ARM/Thumb 动态装载和原创菜单模型的状态切换、六到七类事务、拒绝进入非法状态、退出后恢复、模拟原厂数据变化时拒绝发布、100 次模型循环及 3 次 dlopen/dlsym/dlclose 循环。不是 im.elf 内挂钩，也不会在屏幕显示 Astro 标签；没有重复 E8 数据采样。**不操作相机进程内存、MMIO、Flash、相机设置或图像，只有 tmpfs 文件和测试进程自有内存。** 主机动态加载及 ASan/UBSan 验证通过，ARM 二进制已构建，但尚未在 4.03 实机运行。过去的独立进程异常曾导致相机重启，故首次先在不拍摄、不写卡时运行，不保证无故障。

## 1. Windows 准备

将本仓库 `tests/e10_menu_runtime` 内三个文件 `e10_loader.elf`、`e10_model.so`、`e10_run.sh` 复制到 `C:\A7M3`。SHA256.txt 用于主机文件校验。正常开机，电量充足、退出回放、关闭休眠；镜头盖开关不限。无 U13/E8 依赖，不需要之前的 .ko 或 .raw。不要同时注入其他补丁。

PowerShell:

```powershell
cd C:\A7M3
Get-FileHash e10_loader.elf,e10_model.so,e10_run.sh -Algorithm SHA256
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```

与 SHA256.txt 比较。平台 `>`:

```text
push e10_loader.elf /tmp_network/e10_loader.elf
push e10_model.so /tmp_network/e10_model.so
push e10_run.sh /tmp_network/e10_run.sh
shell
```

## 2. 单次运行

BusyBox `#`，执行并显示完整日志（同步，通常应较快，不用退出 service mode 计时）：

```sh
/bin/busybox sh /tmp_network/e10_run.sh >/tmp_network/e10.log 2>&1
cat /tmp_network/e10.log
```

成功应包含：

```text
E10_RUN_START
E10_CAMERA_EPOCH_BEFORE=...
E10_PROCESS_OK
E10_LOAD_MODEL_CLOSE_OK
E10_LOAD_MODEL_CLOSE_OK
E10_LOAD_MODEL_CLOSE_OK
E10_PASS_ISOLATED_ONLY
E10_PROCESS_EXIT=0
E10_CAMERA_EPOCH_AFTER=...
E10_RUN_END
```

前后 epoch 须相同。若 STOP、非 0、异常断线、超过约 15 秒仍不返回，停止本轮，不反复执行。相机能响应时 Ctrl+C；如重启，待相机正常开机再连接，记录现象。不强制任何 USB 复位、不更改驱动、不写 Flash。

## 3. 取回

Ctrl+C 退出 BusyBox 到平台 `>`，不要在 BusyBox 中输入 pull。

```text
pull /tmp_network/e10.log e10.log
exit
```

将 `e10.log` 放到 A7M3 test。相机屏幕原色且没有 Astro 新菜单是本轮正常现象。若异常导致 tmpfs 丢失，只保留 PowerShell 原始文本，不重试。

## 后续验收（非本轮指令）

通过后才能继续设计 im.elf 内无构造器载荷的实际调用和原厂 UI owner-thread 入口。下一次可见菜单的验收要同时测试：原厂六标签、进入新增 Astro 页、光标导航和返回、关闭 MENU、再次打开、切 EVF/LCD、原厂根恢复，无新增对象遗留；首次不接真实拍摄控制。显示和 14bit 后续联合验收不能替代原厂菜单生命周期。
