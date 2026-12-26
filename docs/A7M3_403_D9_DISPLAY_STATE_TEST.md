# D9 原厂显示切换状态探针（仅 A7M3 4.03）

D8 已验证正常拍摄界面以及 MENU 红色，回放后恢复白色。脚本不自动 OFF。D9 只读取 RAM 候选状态，不写目标内存、不访问 MMIO、不改变颜色。比较各显示状态，不证明面板供电。当前 D8 OFF/D3 已确认原厂矩阵。

## Windows
复制 Mac 上本次编译的 `work/a7m3-403/d9_display_state/a7m3_d9_display_state.ko` 到 Windows `C:\A7M3`。大小 3016 bytes。

```powershell
cd C:\A7M3
Get-FileHash .\a7m3_d9_display_state.ko -Algorithm SHA256
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
预期 SHA256：390008f11069e3766bf8502543d885c41ba615c31c1c4be643c0d1dbc8e7d481

平台 shell `>`（若已在 BusyBox，Ctrl+C 回平台 shell）：
```
push a7m3_d9_display_state.ko /tmp_network/a7m3_d9_display_state.ko
shell
```

BusyBox `#`：
```sh
/sbin/insmod /tmp_network/a7m3_d9_display_state.ko
dmesg | /bin/busybox grep a7m3_d9_display_state
```
预期 MATCH；Operation canceled 是正常主动退出。其他结果停止，不重复加载其他模块。不要使用 D7 ON。本次不修改颜色。

## 三种模式采样
BusyBox 下运行一次（每次仅一个后台任务）：
```sh
(trap '' HUP; echo D9_START; cat /proc/uptime; /bin/busybox sleep 25; echo D9_SAMPLE; cat /proc/uptime; /sbin/insmod /tmp_network/a7m3_d9_display_state.ko; echo D9_END) </dev/null >/tmp_network/d9_shoot.txt 2>&1 &
```
Ctrl+C 返回平台 shell，输入 exit 返回 Windows。立即让相机停在普通拍摄界面并保持约 35 秒；不要拍照。回到 serviceshell，输入 shell，随后：
```sh
cat /tmp_network/d9_shoot.txt
dmesg | /bin/busybox grep a7m3_d9_display_state
```
重复上述步骤，分别在 MENU 和回放中保持同样时间，后台命令文件名改为 d9_menu.txt、d9_play.txt。每次重新进入 service shell 后读取相应文本和 dmesg。三组日志按模式标注；如未能在 25 秒内进入目标状态，标为无效样本。不得把 dmesg 与 /proc/uptime 的数值直接相减。只读模块无需 OFF。
