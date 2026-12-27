# E22 — 天文菜单首次实际控制显示（4.03）

E21 私有菜单验收通过。E22 独立进程运行，菜单只发布请求；明确左键退出天文页，再按 MENU 离开原厂菜单后，等待约2秒，检查进程身份、原厂槽状态、菜单代际和命令范围，再调用 D17/D18 已实机验证的原样模块。默认 OFF/MED；红屏为 LCD 全屏红（并非只改 UI），EVF 原色；亮度 MED/HIGH 是数字色彩强度，而非背光，Mode2/BULB/测光/滤波未接入。仍借用原厂页面，不是真正的第七分类根。

## 实机步骤（一次上传、一次取回）

正常关机重新开机，关闭休眠，镜头盖打开，电量足，不拍摄/写卡/改原厂设置，不叠加任何其他实验。原厂第1和第6分类各切至第1页，停在分类栏，退出 MENU。将 tests/e22_display/e22_preview.elf 复制到 C:\A7M3。

PowerShell:
```powershell
cd C:\A7M3
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
平台 >:
```
push e22_preview.elf /tmp_network/e22_preview.elf
shell
```
BusyBox #:
```sh
(trap '' HUP; /tmp_network/e22_preview.elf) </dev/null >/tmp_network/e22.log 2>&1 &
```
立即 Ctrl+C 返回 >，exit；开始计时。若出现异常，停止操作，正常关机重启恢复。

1. 0–30s：进入 MENU，第六星标分类第1页，顶部分类栏右一次进入 ASTRO。首行右一次（OFF→LCD red），下、右（MED→HIGH），左一次回原厂分类，再按 MENU 退到拍摄界面。不要在天文页直接按 MENU 提交。
2. 30–55s：退出 MENU 后保持 LCD 原色至少8秒（等待应用），看 EVF，再回 LCD。应为 EVF 原色/LCD 高亮红；可观察 MENU 和回放，再回拍摄界面，不修改参数。
3. 55–90s：再次从第六分类栏右一次进入 ASTRO，首行右一次（LCD red→OFF），左、MENU；等待8秒，切 EVF 再回 LCD，应恢复原色。
4. 如果高档及恢复正常，90–150s 可再进 ASTRO，首行右一次，下一行右一次将 HIGH→MED，左、MENU；等待8秒，切 EVF 再回 LCD，应为较低红色。再回 ASTRO 首行右一次 OFF，左、MENU，等待8秒，切 EVF 再回 LCD。如果时间紧或第一次不成功，直接跳过此步，不重复尝试。
5. 最迟190秒退出 MENU，保持普通取景。约200秒后停止接收新请求，若仍有已确认属于本轮的红屏自动恢复上游源表，然后恢复两个原厂回调槽；源矩阵恢复后仍可能要切换 EVF/LCD 才恢复颜色。245秒后才重新连接，平台 >:
```
pull /tmp_network/e22.log e22.log
exit
```
正常关机重开，确认原色。若卡死按之前已确认的断电恢复方法（先确认无写卡），不要重复启动实验。

## 判定
E22_COMMIT_DESIRED: 0=OFF / 1=MED / 2=HIGH。
E22_SOURCE_ON_VERIFIED/OFF_VERIFIED 仅表示源矩阵日志确认，并非画面读回。
E22_PROFILES: 0x2=MED，0x4=HIGH，0x6=两档。E22_EXPLICIT_OFF 为用户菜单主动关闭成功次数，E22_ACTUAL=0、E22_BACKEND_ERROR=0、E22_BOTH_STOCK_SLOTS_VERIFIED、E22_PASS_MENU_AND_SOURCE_RESTORED 是完整单档闭环；两档另看 profiles=6、explicit_off=2。实际画面、EVF、回放另由用户观察。
任何拒绝则停止新请求，不对未知矩阵反复写入；失败状态需正常关机重启。不在线程回调中执行 insmod。命令执行方式 system() 与组合时序尚未实机验证。已有模块写 RAM 五次半字非 RTOS 原子；本轮不刷 Flash、不写 backup、不直接写 MMIO，不能完全排除原厂间接持久行为。单档切换只能先 OFF、面板切换确认后再 ON。本阶段不承诺持续部署。

## E22 实机结果（2026-12-27）
四次提交顺序 HIGH→OFF→MED→OFF，D18/D17 两次 PATCH_OK、两次 RESTORE_OK 均为 changed，worker 结果均为0。用户确认 HIGH/MED 红色、MED 较暗、两档 EVF 原色、回放/放大、两次 OFF 原色恢复全部通过。实际功能闭环 PASS。上传日志止于第二次 SOURCE_OFF_VERIFIED，缺少超时后的两原厂槽恢复段，因此不声称本轮回调槽收尾已由日志确认；E23 必须关机重启后独立验证。
