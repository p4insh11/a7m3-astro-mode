# E23 — Mode 2 菜单实际控制（ILCE-7M3 4.03）

E22 Mode1 两档和两次关闭实机功能通过；最后槽恢复日志未收到。E23 保留原 Mode1 后端，新增 Mode2（仅 UI 红，原色取景/真实照片/EVF），数字红色强度 MED/HIGH，允许 Mode2 开启时直接换档，不涉及实际背光。新进程直接复用 U20 已验证的对象、目标颜色、dirty 位与身份守卫，读取物理签名和面板指示，不写物理内存、不写有效缓存、不写 Flash。新开机第一次开启先等待同次启动 LCD→EVF→LCD 的稳定采样，才允许首次颜色写入；无需手工制作 U13 文件。菜单仍借用原厂第一分类画布。相机端组合与 C 读写方式尚未实机验证；运行期间用户态 native dirty 并发风险未消除。

## Windows 一次上传
相机正常关机重启，关闭休眠，打开镜头盖，有一张照片，电量足，不拍摄/写卡/改其他参数。原厂第一、第六分类停在第1页、退出 MENU。复制 tests/e23_display/e23_preview.elf 至 C:\A7M3。
```powershell
cd C:\A7M3
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
平台 >：
```
push e23_preview.elf /tmp_network/e23_preview.elf
shell
```
BusyBox #：
```sh
(trap '' HUP; /tmp_network/e23_preview.elf) </dev/null >/tmp_network/e23.log 2>&1 &
```
Ctrl+C，exit，计时。

1. 0–25s：第六星标分类第一页顶部分类栏右一次进入 ASTRO；Display 右两次 OFF→LCD red→UI red；Brightness 保持 MED；左一次，MENU 退到取景。
2. 25–45s：退出 MENU 后保持 LCD 至少8秒；看 EVF 5秒，再返回 LCD 保持5秒。首次校验前不应变色；回到 LCD 后 UI 应红、取景原色。
3. 45–65s：MENU、回放已有照片、放大对焦，确认文字红、照片及取景原色。再看 EVF 5秒（UI 原色），返回 LCD 5秒（UI 红）。第二次实际 EVF 切换用于验收。
4. 65–85s：再进入 ASTRO，不改 Display；下、右一次 MED→HIGH，左、MENU。保持 LCD 等待8秒，应 UI 更亮但取景原色。
5. 85–105s：再次进入 ASTRO，首行右一次 UI red→OFF，左、MENU，等待10秒，确认原色。
6. 120秒后重新连接，直接在平台 >：`pull /tmp_network/e23.log e23.log`。若无最终汇总，平台 exit 后保持拍摄界面，再等至245秒取回完整日志。成功时会在两档、实际 EVF 更新、主动关闭后提前结束，不要求再等超时。若未变红，不重复选项，等待超时取日志。
任何异常，停止交互，正常关机重启后再恢复实验。禁止叠加其他补丁。

日志预期：CAL_LCD1/CAL_EVF/CAL_LCD2_OK、UI_LCD_MED、UI_EVF_WHITE、UI_LCD_HIGH、UI_STOCK_PAIR_OK、UI_OFF_VERIFIED、BOTH_STOCK_SLOTS_VERIFIED、PASS_UI_MENU_RESTORED。UI_LEVELS=3，UI_EVF_UPDATES>=1，UI_OFF_COUNT>=1，ACTUAL=0，BACKEND_ERROR=0。视觉结果仍需用户确认。若出现 STOP/REFUSED，不再继续尝试参数，保留日志并关机重启。

## 离线验证
原 E22 嵌入模块契约保留；ARM blob 小于4096字节，直接分支均在 blob 内，嵌入资产逐字节验证。test_ui_backend.c 模拟 LCD→EVF→LCD 首次只读、MED/EVF/LCD/HIGH/恢复、签名失配、对象失配、外部未知色值拒绝。模拟不等于实机。

## 实机 E23（2026-12-27）
日志确认同次启动 LCD→EVF→LCD 只读校验通过，UI MED=ff101080、HIGH=ff1818c0 实际本地色值更新；HIGH 写入后相邻字段仍显示 MED，不能证明最终视觉/有效缓存跟随。未记录校验后的第二次 EVF 切换，未收到第三次 OFF 提交、退出汇总、原厂槽恢复。用户报告 85 秒天文菜单消失。不能将其归因于正常提前结束（条件尚未满足），也不能仅凭截断日志定位原因。E23B 保留原有写入/身份守卫，增加导航拒绝及活跃态日志、绝对 uptime 超时、菜单错误自动恢复。
