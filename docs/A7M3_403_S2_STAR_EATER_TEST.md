# A7M3 4.03 — S2 吃星只读测试
目的：获取真实运行中的长曝缺陷校正阈值、DFE 前端降噪覆盖值、拍摄曝光编码。不是关吃星补丁，不修改 RTOS、Flash 或备份参数。本次不启用 R4；冷启动原厂 4.03。

## 1. Windows 准备
Mac 上文件：`work/a7m3-403/s2_se_probe/a7m3_s2_se_probe.ko`（相对于原 Codex new-chat 根目录）。
复制到 Windows 的 C:\A7M3 下。文件 3516 字节，SHA256:
`7ab2b39c6afd9f31547b70d7aaabf3b8ba000af088533c03f2dccc23cffd6554`

PowerShell：
```powershell
cd C:\A7M3
Get-FileHash .\a7m3_s2_se_probe.ko -Algorithm SHA256
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
进入 > 后先输入 shell。确认版本、机身空闲，/tmp_network 仍是 tmpfs：
```sh
cat /proc/mounts | /bin/busybox grep tmp_network
cat /proc/uptime
ls -l /tmp_network/a7m3_s2_se_probe.ko
```
若不是 tmpfs 或已存在不同文件，停止。不要写 /tmp 或 /etc，它们是 Flash。Ctrl+C 返回 PMCA 平台提示符 >；若会话退出，重新进服务模式并重查。

## 2. 传输，只写 tmpfs
在 >：
```
push a7m3_s2_se_probe.ko /tmp_network/a7m3_s2_se_probe.ko
pull /tmp_network/a7m3_s2_se_probe.ko s2_verify.ko
```
在单独 PowerShell 核对 s2_verify.ko SHA256 与原文件相同，再返回 > 输入 shell。

## 3. 初始探针
在 Linux #，相机空闲时执行：
```sh
/sbin/insmod /tmp_network/a7m3_s2_se_probe.ko
dmesg | /bin/busybox grep a7m3_s2_se_probe
```
正常是 MATCH A=... B=... C=... Tv_latched=... DFE_byte=... override_hi=...; sample only, no patch。insmod 报 Operation canceled 是设计行为，模块故意拒绝常驻。任何 SIGNATURE_FAIL / SNAPSHOT_FAIL / UNSTABLE 或相机异常，停止，保留日志，不强制加载。
在 MATCH 后可以继续下一步。

## 4. 不重启，拍摄并在拍完后重复只读探针
原厂未压缩 RAW、单拍、ISO100、机械快门、长曝降噪关。镜头盖盖好。沿用之前同一会话可拍摄和执行 shell 的方法；不要在快门打开、写卡、相机忙时运行探针。每次拍完且写卡完成后，按顺序复用第3步两行命令。每组仅需1张，分别记录：
- 初始（未拍）
- 3.2s
- 4s
- 30s
- BULB 30/31s（可选）

同一启动会话是关键；若必须重启才能进入 service shell，先停止第4步，报告情况，保留第3步初始值。不强行维持 USB 连接，不在拍摄过程写入任何内存。
将各次 MATCH 行和对应曝光标在一起。这些值不是滤波是否关闭的实拍结论，只用于筛选候选。无需重复拍摄原先的 50 张暗场。

## 5. 完成
该模块从未常驻，也没有修改原厂设置；正常退出/关机即可。保留原始日志。后续独立 A/B 写入测试将在确认运行值、数据路径和恢复策略后单独提供。
