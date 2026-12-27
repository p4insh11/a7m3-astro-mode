# E3：机内扩展菜单控件定位（一次只读测试）

仅 ILCE-7M3 4.03。已通过的 Mode 2、回放原色、14bit 等不重复测试。先让相机保持原厂显示，关闭或延长休眠，电量充足。镜头盖可以盖上。本轮不拍摄、不修改任何设置（只打开选项后取消），不加载内核模块、不写进程内存、不读写 MMIO 或 Flash。

## Windows 准备

从项目 `tools/e1_menu_probe/e3_probe.sh` 复制到 `C:\A7M3\e3_probe.sh`（保持 LF）。

PowerShell：

```powershell
cd C:\A7M3
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```

平台 `>`：

```text
push e3_probe.sh /tmp_network/e3_probe.sh
shell
```

BusyBox `#`：

```sh
/bin/busybox sh /tmp_network/e3_probe.sh CHECK
```

必须看到 PRECHECK_OK；否则停止，并发送输出，不强行修改地址。

## 唯一一轮操作

BusyBox `#`：

```sh
/bin/busybox sh /tmp_network/e3_probe.sh BATCH </dev/null >/tmp_network/e3.log 2>&1 &
```

启动计时器，按 Ctrl+C 回到平台 `>`，输入 exit 退出到 PowerShell。之后在相机上：

| 启动后时间 | 操作 |
|---|---|
| 0–15 秒 | 回到普通拍摄状态，保持 LCD，别挡 EVF 感应器 |
| 15–55 秒 | 进入 MENU，选择任一分类，例如拍摄设置 1，保持菜单显示 |
| 55–90 秒 | 切换到设置分类（工具箱图标），保持菜单 |
| 90–115 秒 | 打开一个原厂选项（例如显示屏亮度），不要更改值，保持选项弹窗 |
| 115 秒后 | 取消弹窗，退出 MENU，重新连接 service shell |

采样目标为 30、70、105 秒。首次扫描如果未在下一采样前结束，将记录 STOP_SCHEDULE_OVERRUN；无需再重复。若器材进入休眠、状态异常或操作来不及，照常取日志。

## 取回（一次）

PowerShell 同上重新进入 serviceshell，平台 `>` 输入 shell，BusyBox：

```sh
cat /tmp_network/e3.log
ls -l /tmp_network/e3.raw
```

后按 Ctrl+C 回到平台 `>`：

```text
pull /tmp_network/e3.log e3.log
pull /tmp_network/e3.raw e3.raw
exit
```

将文件放进 A7M3 test。若 raw 不存在，只取 log，不重跑。预期 E3_END；即使 SCAN_END hits=0，也有研究价值（控件可能不在普通主堆），不可当成可注入证明。

## 安全边界

脚本仅在当前进程身份和三个固定 ELF 映射匹配、两个代码签名和布局槽一致时工作。扫描普通命名堆最多 8 MiB，128 KiB 分块，最多 8 个精确匹配，候选仅采集 vptr、计数、14 个图标/条控件 vptr 和尾部 28 字节，不跟踪指针，不返回完整堆。根和 popup GOT 固定读取 44 字节 / 状态；最终数据包含 176 字节 + 每次候选 132 字节。只在 tmpfs 保存临时文件。机器若重启则样本失效；所有测试脚本待实机验证，不能将未发现解释为不存在。仅用户本人私下分析，原始记录不上传 GitHub。
