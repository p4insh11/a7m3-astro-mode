# E5 原厂菜单控件精确查找（一次只读验证）
仅 ILCE-7M3 4.03。E4 确认原厂注册表锚点，但 wrapper 指向 ViewStlrec，不是菜单。E5 改用固件静态确定的两种 Layouter、三个 group ID、目标 widget ID，验证原厂对象类型与范围后才采样控件字段。不注入模块、不写进程内存、MMIO、Flash。镜头盖可盖，关闭休眠，保持原厂显示和 LCD。

## Windows
复制项目 `tools/e1_menu_probe/e5_probe.sh` 至 `C:\A7M3`，保持 LF。

PowerShell：
```powershell
cd C:\A7M3
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
平台 `>`：
```text
push e5_probe.sh /tmp_network/e5_probe.sh
shell
```
BusyBox `#`：
```sh
/bin/busybox sh /tmp_network/e5_probe.sh CHECK
```
必须出现 PRECHECK_OK 且 decoder=1；否则停止，把输出发回。不使用 E4 旧地址绕过检查。

## 一轮操作
```sh
/bin/busybox sh /tmp_network/e5_probe.sh BATCH </dev/null >/tmp_network/e5.log 2>&1 &
```
从执行命令开始计时。Ctrl+C 返回平台，输入 exit，回到相机普通拍摄。
- 0–15 秒：退出 service mode；
- 15–125 秒：打开 MENU 任一普通分类，保持菜单页面不动（**不要进入二级弹窗，不要遮挡 EVF**）；
- 125 秒后：退出菜单，重新连接。
35 秒开始查找，最迟 115 秒停止进一步读取；只做一次。即使没有找到控件，仍取回日志。

## 取回
重新 serviceshell，在平台输入 shell，BusyBox：
```sh
cat /tmp_network/e5.log
ls -l /tmp_network/e5.raw
```
Ctrl+C 返回平台 `>`：
```text
pull /tmp_network/e5.log e5.log
pull /tmp_network/e5.raw e5.raw
exit
```
放入 A7M3 test。如果 raw 不存在，仅取 log。E5_END 只代表结束；WIDGET_MATCH_READONLY 代表目标 vptr 及采样通过，仍不能视为菜单注入已成功。若出现 TYPE_UNKNOWN、ABSENT、TIME_LIMIT 等记录，不重试，不使用地址写入。
