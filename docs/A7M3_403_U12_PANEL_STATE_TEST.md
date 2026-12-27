# U12：Mode 2 LCD / EVF 分离研究（Windows，2026-12-27）

## 目标及限制

U11 已通过：红色 UI、LCD/EVF 实时取景原色、自动恢复。U12 只读定位原厂 ObjDisplay 对象及面板相关字段，不写相机进程、不加载模块、不改 Flash。冷启动后必须重新定位；不能复用旧地址。仅适用于已验证 ILCE-7M3 4.03。镜头盖可以关闭。关闭相机自动休眠或延长至 30 分钟。连接 USB，选择 MSC。

## 1. 准备资料

从项目 `tools/u12_panel_state/` 复制 `u12a_locate.sh`、`u12b_panel_sample.sh`、`analyze_u12a.py`、`analyze_u12b.py` 到 Windows 的 `C:\A7M3`。保留脚本 LF 换行，不使用记事本另存。

## 2. U12a：冷启动定位（只需一次）

PowerShell：

```powershell
cd C:\A7M3
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```

在 `>` 提示符执行：

```text
push u12a_locate.sh /tmp_network/u12a_locate.sh
push u12b_panel_sample.sh /tmp_network/u12b_panel_sample.sh
shell
```

在 BusyBox 执行：

```sh
/bin/busybox sh /tmp_network/u12a_locate.sh > /tmp_network/u12a.log 2>&1
cat /tmp_network/u12a.log
```

正常结果：`SIGNATURES_OK`、`U12A_END`、655360 字节；任何 STOP 则停止，不运行 U12b。按 Ctrl+C 退到 `>`：

```text
pull /tmp_network/u12a.log u12a.log
pull /tmp_network/u12a.raw u12a.raw
```

将两个文件放入 `A7M3 test`，由我离线定位；或者 Windows 已安装 Python 3 时，在 `>` 输入 `exit`，在 PowerShell 执行：

```powershell
python .\analyze_u12a.py .\u12a.raw
```

仅 `TRIPLE_MATCHES 1` 才继续。记下唯一 `CANDIDATE` 十六进制地址；若无匹配/多个匹配，不猜地址，发送文件等待分析。不关机、不休眠；若会话重启，从 U12a 开始。

## 3. U12b：一轮 LCD→EVF→LCD→EVF→LCD（只读）

仅在 U12a 确认唯一匹配后进行。若回到 PowerShell，重新运行 serviceshell；在 `>` 输入 `shell`。将下方 `0x地址` 替换成实际候选地址，不要照抄占位符：

```sh
/bin/busybox sh /tmp_network/u12b_panel_sample.sh 0x地址 </dev/null >/tmp_network/u12b.log 2>&1 &
```

立即开始计时，Ctrl+C 退到 `>`，输入 `exit`。不要关机。保持拍摄界面，勿按 MENU 或回放。

| 启动后时间 | 操作 |
|---|---|
| 0–45 秒 | LCD，勿遮挡眼感 |
| 45–70 秒 | EVF，确认实际点亮 |
| 70–95 秒 | LCD |
| 95–120 秒 | EVF |
| 120–145 秒 | LCD |

脚本将在约 35/60/85/110/135 秒读取状态（外加最初的 Service 样本）。不会改变颜色。

145 秒后重新进入 serviceshell、`shell`，执行：

```sh
cat /tmp_network/u12b.log
ls -l /tmp_network/u12b.raw
```

应有 `U12B_END`、六个样本共 4272 字节。按 Ctrl+C 返回 `>`，执行：

```text
pull /tmp_network/u12b.log u12b.log
pull /tmp_network/u12b.raw u12b.raw
```

放入 `A7M3 test`，确认每次 EVF/LCD 是否实际点亮。无需拍摄 RAW，无需重复颜色测试。然后可正常关机。

## 说明

U12a 仅抓取普通命名 heap 0x16000–0xb6000 的首段；并非完整堆，不保证找到对象。原厂构造函数/虚表签名须先匹配；U12b 仅在当前 boot 内重新确认三处对象签名。PanelViewPatternMgr 和其他字段的含义须由静态分析 + 两轮实机相关性共同确认。数据包含相机进程 RAM，只在本地分析，不上传 GitHub。脚本已通过本地语法检查，明天首次实机验证。
