# E6 LayoutMaster 子布局精确验证（只读）
仅 A7M3 4.03。E5 确认真实菜单 Layout/Converter，目标 widget 通过 LayoutMaster 间接查找而非直接 hash。E6 只走已确认分支，并检查 master 类型、子注册表、目标 ID 和 vptr；不修改 RAM、MMIO、Flash，不加载模块。

优先直接在 service mode 读取，不必离开 service mode 或重复切换显示。如果直接读取未找到目标，可以改用同一脚本的定时模式。镜头盖可盖，关闭休眠。

## 1. 准备
将 `tools/e1_menu_probe/e6_probe.sh` 复制到 `C:\A7M3`。

PowerShell：
```powershell
cd C:\A7M3
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
平台 `>`：
```text
push e6_probe.sh /tmp_network/e6_probe.sh
shell
```
BusyBox：
```sh
/bin/busybox sh /tmp_network/e6_probe.sh READ >/tmp_network/e6.log 2>&1
cat /tmp_network/e6.log
```
脚本自行 precheck，预计数秒至最多约一分钟。出现 E6_TARGET_FOUND 即取回，不用执行下一节。STOP 或 E6_PARTIAL 也有研究价值。

## 2. 仅当直接读取中出现 LAYOUTER_ABSENT/GROUP_ABSENT 且未重启时，可选普通菜单模式
保留第一轮日志（文件名不覆盖）：
```sh
/bin/busybox cp /tmp_network/e6.log /tmp_network/e6_service.log
/bin/busybox cp /tmp_network/e6.raw /tmp_network/e6_service.raw
/bin/busybox sh /tmp_network/e6_probe.sh BATCH </dev/null >/tmp_network/e6.log 2>&1 &
```
Ctrl+C 返回平台，exit。0–15 秒退出 service mode，15–90 秒保持 MENU 普通页面；25 秒采样，最迟 80 秒停止进一步读取。90 秒后重新连接。如果其他 STOP/TYPE_UNKNOWN/MASTER_ABSENT 等，只取现有记录，不重复。

## 3. 取回
Ctrl+C 返回平台 `>`（如果已在平台，直接输入）：
```text
pull /tmp_network/e6.log e6.log
pull /tmp_network/e6.raw e6.raw
exit
```
如果执行过第二节，退出之前额外 pull e6_service.log/raw：
```text
pull /tmp_network/e6_service.log e6_service.log
pull /tmp_network/e6_service.raw e6_service.raw
```
放进 A7M3 test。只有 E6_TARGET_FOUND / WIDGET_MATCH_READONLY 才代表已捕获候选控件，但尚未验证菜单扩展功能。

## 实机 READ 结果（2026-12-27）
148 bytes 解析通过，layouter ID 匹配，但 group buckets 全零，GROUP_ABSENT。已满足第 2 节 BATCH 的条件；无需再执行 READ。普通 MENU 保持开启直至 90 秒。若冷启动导致原脚本丢失，则重新 push 同一脚本；现有本地 READ 日志已保留，勿覆盖。
