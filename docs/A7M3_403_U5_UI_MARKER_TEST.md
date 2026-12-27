# U5 — 独立 UI M 档图标一次标记（实验）
U4 普通取景捕获已确认 RGBA4444 UI 独立图层，84.548% 像素为 0000 完全透明，无实时取景画面。U5 只测试 M 图标附近 42x42 区域中不透明/半透明的中亮及亮灰色像素，原样保留 Alpha，对 A/B 各最多 934 像素做一次短暂暗红标记。仅实际 im.elf PID 163、精确两条已观察到的 /dev/stream 映射及两块 ROI 指纹匹配才写入；若任何不符，拒绝，不尝试其它地址。通过 /proc/163/mem 的现有映射读写 UI 像素，不直接映射物理或 MMIO、不修改指令、Flash 或校准属性，无常驻进程/钩子。GPU/原厂渲染没有暂停，无法保证画面持续显示；可能马上覆盖，自动恢复仅在整区仍与本次写入预期一致时进行，不恢复未知的新帧。测试过后正常切换页面可刷新原厂绘图。只使用 LCD、普通 M 档拍摄界面、同样网格和 DISP 设置，保持唤醒；不要拍摄或切 EVF。尚未实机运行。
 
Mac a7m3-astro-mode/tests/u5_osd_marker/a7m3_u5_osd_marker.elf (5304 bytes). 复制到 C:\A7M3，对照 SHA256.txt。进入 serviceshell，平台 >：
```
push a7m3_u5_osd_marker.elf /tmp_network/a7m3_u5_osd_marker.elf
shell
```
BusyBox：
```sh
ls -l /tmp_network/a7m3_u5_osd_marker.elf
(trap '' HUP; /bin/busybox sleep 30; /tmp_network/a7m3_u5_osd_marker.elf test; echo U5_END) </dev/null >/tmp_network/u5_marker.txt 2>&1 &
```
立即开始计时，Ctrl+C 回到 >，exit；普通 M 档 LCD 拍摄界面（显示左上角 M），保持眼感应器不切换。在 30–34 秒观察 M 是否变成暗红，其他字与取景是否不变。之后可通过 MENU 再退出刷新原厂界面。45 秒后回到 service shell -> shell：
```sh
cat /tmp_network/u5_marker.txt
```
A/B hash=0x70160c9c 是已捕获 ROI 的指纹；REFUSED_* 表示未进入写入（PATCH_STOP 后则可能有部分写入）。MARKER_OK 是像素回读成功，不等于可见显示；RESTORE_OK / RESTORE_NATIVE_STOCK 为恢复或原厂重绘成功。RESTORE_SKIPPED_NATIVE_CHANGED 表示原厂画面已经变化，避免覆盖新帧，菜单切换刷新。异常不要重试、不叠加补丁，保持正常屏确认恢复。没有发生视觉变化也请提供日志。测试不是最终 Mode 2，不安装持久化。
