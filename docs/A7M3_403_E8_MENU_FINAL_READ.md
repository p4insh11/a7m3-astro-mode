# E8 — 合并最终菜单结构采集（4.03，只读）
E7 已证实真实菜单根和 PAS_MenuListTab 实例。E8 不再分开读 14 个图标，合并为一次 7076-byte 连续区域，完整实机复核七组对象、原厂 six-child root、对象身份和计数；排除高端映射整数溢出。禁止相机内存、Flash、MMIO 写入。采集文件仅 tmpfs。
将 tools/e1_menu_probe/e8_probe.sh 复制到 C:\A7M3。
PowerShell:
```powershell
cd C:\A7M3
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
平台 >:
```text
push e8_probe.sh /tmp_network/e8_probe.sh
shell
```
BusyBox #:
```sh
/bin/busybox sh /tmp_network/e8_probe.sh BATCH </dev/null >/tmp_network/e8.log 2>&1 &
cat /tmp_network/e8.log
```
每隔几秒查看日志，看到 WAIT_MENU_READY 立即 Ctrl+C -> exit，打开 MENU，保持 LCD 至 READY 后 200 秒；不拍摄、不切 EVF。STOP 则直接取回日志。关闭休眠。
重新连接服务模式，平台 >:
```text
pull /tmp_network/e8.log e8.log
pull /tmp_network/e8.raw e8.raw
exit
```
放入 A7M3 test。离线工具 analyze_e8.py 在完整合法数据上应报告 E8_SEVEN_SLOTS_MATCH，此结果仅表示原厂七槽对象匹配，不代表扩展功能完成。若失败或部分完成，保留日志，不自动重试。语法、4.03 固件特征及合成解析器测试通过；尚未上机。

## 实机结果（2026-12-27）
E8_PARSE_OK 7828，七对 vptr 全部匹配，末次 count=6，E8_SEVEN_SLOTS_MATCH。采集验收 PASS，不需要重测。后续 E9 离线状态模型及 ABI 研究见 research/a7m3-403/extension_menu/README.md。没有相机菜单写入或可安装补丁。
