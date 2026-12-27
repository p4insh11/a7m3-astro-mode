# E4：原厂菜单注册表定位（只读，一轮）
仅 A7M3 4.03。E3 正常结束但主堆未匹配控件。E4 只读固定锚点及原厂注册表的有限对象头，禁止写进程内存、MMIO、Flash，不加载模块。原厂显示，镜头盖可盖，关闭自动休眠；无需拍摄。

## 1. 准备
将项目 `tools/e1_menu_probe/e4_probe.sh` 复制到 Windows `C:\A7M3`，保持 LF 行尾。

PowerShell：
```powershell
cd C:\A7M3
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```

平台 `>`：
```text
push e4_probe.sh /tmp_network/e4_probe.sh
shell
```

BusyBox `#`：
```sh
/bin/busybox sh /tmp_network/e4_probe.sh CHECK
```

必须见 PRECHECK_OK；decoder=0 也允许，以固定锚点采集。STOP 则停止，发日志。

## 2. 一次操作
```sh
/bin/busybox sh /tmp_network/e4_probe.sh BATCH </dev/null >/tmp_network/e4.log 2>&1 &
```

从执行起计时，Ctrl+C 返回平台 `>`，输入 exit。
- 0–15 秒：退出 service mode，留在 LCD 拍摄界面。
- 15–70 秒：打开 MENU，停在设置（工具箱）分类，不要切换 EVF。
- 70–95 秒：打开显示屏亮度等原厂选项弹窗，不调整设置。
- 95 秒后：取消弹窗，退出 MENU，重新连接 service shell。

目标采样 30/80 秒；如 lookup 时间超限或视图类型不匹配，照常取回，不重复。

## 3. 取回
重新运行 PowerShell 的 serviceshell，平台输入 shell，BusyBox：
```sh
cat /tmp_network/e4.log
ls -l /tmp_network/e4.raw
```
Ctrl+C 返回平台 `>`（不要在 BusyBox 输入 pull）：
```text
pull /tmp_network/e4.log e4.log
pull /tmp_network/e4.raw e4.raw
exit
```

将两个文件放到 A7M3 test。若 raw 不存在，只传 log。无需重复测试。E4_END 表示批次结束，不代表找到控件。
