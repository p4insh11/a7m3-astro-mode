# E7 — 最终子布局控件定位（仅 4.03，只读）
E6 菜单模式成功命中 LayoutMaster 和 nested_layouter。超时发生在匹配节点已经捕获后、重复读取 key 前，未证明内层布局不存在。EVF 在菜单打开前短暂切换不影响这份已获取的证据。
E7 复用完整动态查找，合并节点的 key/next 采集，内层 ID 固定校验 5c239777/7f3ae7ef，Converter vptr VU+896260，getter VU+30a371；不复用上轮对象地址。原厂 getter 只返回 no-master sentinel 984516c0。只读，禁止写入相机内存或 Flash，不执行相机内部函数。离线语法和签名校验通过，尚未实机验证。

1. 将 tools/e1_menu_probe/e7_probe.sh 复制到 Windows C:\A7M3，关闭休眠，镜头盖可盖。
2. PowerShell:
```powershell
cd C:\A7M3
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
3. 平台 >：
```text
push e7_probe.sh /tmp_network/e7_probe.sh
shell
```
4. BusyBox #：
```sh
/bin/busybox sh /tmp_network/e7_probe.sh BATCH </dev/null >/tmp_network/e7.log 2>&1 &
cat /tmp_network/e7.log
```
等待约 15–30 秒，再 cat /tmp_network/e7.log，直至出现 WAIT_MENU_READY；如果 STOP，直接拉取日志，不继续。
5. 从 WAIT_MENU_READY 起尽快 Ctrl+C → exit；打开 MENU，保持 LCD、不要切换页面或触发 EVF。采样在 READY 后 30 秒开始，155 秒预算，等待到 READY 后约 200 秒，再进 service mode（不是从首次启动脚本起计时）。
6. 平台 > 直接取回：
```text
pull /tmp_network/e7.log e7.log
pull /tmp_network/e7.raw e7.raw
exit
```
仅有日志则只拉日志。放入 A7M3 test。
目标 E7_TARGET_FOUND / WIDGET_MATCH_READONLY；任何 E7_PARTIAL 或 STOP 也保留。E7_PARTIAL_TIMEOUT 表示时间耗尽而非控件缺失。尚未设计菜单写入。

## 实机结果
活跃 PAS_MenuListTab vptr、根指针与 count=6 匹配；前五对 icon/bar 采集成功，后续 ash 整数范围错误导致 E7_PARTIAL（不是超时）。详见 research/a7m3-403/extension_menu/README.md。无需马上重跑；后续集中在七标签布局和菜单原型。
