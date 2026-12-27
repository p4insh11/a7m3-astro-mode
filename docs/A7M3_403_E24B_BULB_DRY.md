# E24B — 最短 B 门菜单干跑（4.03）
本轮仅两次提交，沿用 E23B 的右键切换、左键离开、MENU退出。不再需要额外确认行，不重复半按取消测试。R1只读签名前后验证，无R4写模块、显示后端或拍摄写入。若正常提交仍失败，用 ARM/PENDING/COMMIT 日志定位；不能据此宣称 B 门位深变化。

## Windows
正常关机重启；关闭休眠，不拍摄/写卡。第1、6分类都置于第一页、顶部分类栏，退出MENU。复制 tests/e24b_bulb_menu/e24b_preview.elf 到 C:\A7M3。
```powershell
cd C:\A7M3
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
平台 >：
```
push e24b_preview.elf /tmp_network/e24b_preview.elf
shell
```
BusyBox：
```sh
(trap '' HUP; /tmp_network/e24b_preview.elf) </dev/null >/tmp_network/e24b.log 2>&1 &
```
Ctrl+C，平台 exit，同时计时。
1. 0–25s：MENU，原厂第六分类第1页顶部星标右一次进入ASTRO；下两次选中 BULB TEST，右一次 OFF→ON；**直接左一次再按 MENU**（不按快门、不再按下）。
2. 等5–8秒，再次进入 ASTRO（如原厂不在第六分类，先移到第六分类顶部）。检查 BULB TEST 是ON；若ON，下两次、右一次 OFF，左、MENU。若仍OFF，不反复操作，退出MENU等日志。
3. 成功后提前结束。60秒后可取日志；若没有最终结论，退出服务模式等到110秒再取回。平台 >：`pull /tmp_network/e24b.log e24b.log`。
预期 E24B_ARM_COUNT=2、COMMIT_COUNT=2、BULB_DRY_ON_COUNT=1、OFF_COUNT=1、STATE=0、BOTH_STOCK_SLOTS_VERIFIED、BULB_STOCK_FINAL_OK、PASS_BULB_DRY_MENU_STOCK_RESTORED。不符合不重复启动。正常关机重启后结束测试。

## 实机结果（2026-12-27）
E24B_PASS_BULB_DRY_MENU_STOCK_RESTORED。两次左键 ARM 和事件15提交均成功（ON→OFF），DRAFT 状态最终0，PENDING_LOST=0；进入/退出各2次，右2、下4、render8、restore mask=0x3f、星标恢复2次、原厂两槽恢复、零错误。前后 R1 STOCK_MATCH。结合 E24 的 owner 变化和草稿取消结果，私有 B 门选项的正常提交与直接半按退出取消分别验证通过。E24 未提交的具体原因仍不能由旧日志唯一确定；E24B 简化流程成功。B 门实际 R4 接入及曝光空闲保护尚未验证。
