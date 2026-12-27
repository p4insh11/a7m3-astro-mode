# E24 — B 门菜单提交/半按快门退出（4.03）
E23B 显示闭环与回调恢复已通过。14-bit B 门 R4 曾有9张有效位深实拍通过，但其 RTOS 停止/缓存一致性未证明，且菜单半按退出和曝光空闲守卫仍未确认。E24 是独立干跑版：只测试私有 B 门值与确认/取消，不加载 R4 写模块，启动结束分别用原 R1 只读探针确认原厂96字节。Display/Brightness 在本版固定不操作。正常模式1/2仍在E23B研究产物。未新增拍摄状态写入，只有原 E23B 菜单临时 RAM 回调。仍存在实验风险。

## Windows
正常关机重启、关闭休眠、电量足，不拍摄/写卡。原厂第1/6分类第1页、顶部分类栏，退出 MENU。复制 tests/e24_bulb_menu/e24_preview.elf 到 C:\A7M3。
```powershell
cd C:\A7M3
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
平台 >:
```
push e24_preview.elf /tmp_network/e24_preview.elf
shell
```
BusyBox:
```sh
(trap '' HUP; /tmp_network/e24_preview.elf) </dev/null >/tmp_network/e24.log 2>&1 &
```
Ctrl+C 并 exit，计时。
1. 0–30s：第6分类第一页顶部星标右一次进入 ASTRO。下两次到 BULB TEST，右一次 OFF→ON；下、右使 B Confirm 变 READY。**直接半按快门（不按左，不按 MENU，不全按）**，释放。确认是否返回取景。此举不应提交测试值。
2. 30–65s：再次进入同一 ASTRO 页，检查 BULB TEST 是否 OFF；若是 OFF，重复下、下、右、下、右，左、MENU；等待5秒。此为明确提交模拟 ON。
3. 65–95s：重新进入 ASTRO，检查 BULB TEST 是否 ON；下、下、右切 OFF，下、右 READY，左返回原厂菜单再按 MENU（正常提交 OFF）。等待5秒。
4. 可选：若用户想特别验证左退出之后半按快门是否等同 MENU，第三步最后的 MENU 改为半按快门，记录方式；若没有结束且再次进入显示仍 ON，按上述正常方式 OFF，时间不超过120秒。因为仅干跑，不会修改 B 门。
5. 105–175s：成功时自动提前结束；若失败，保持取景，175秒后重连取完整日志。平台 >：`pull /tmp_network/e24.log e24.log`。如果105秒取回没有最终判定，退出后等到175秒再取回。若 ASTRO 意外消失，不盲按，保持正常取景，报告哪一步以及是否实际半按。
日志预期：R1 STOCK_MATCH 两次、BULB_CANCELED_DRAFT、BULB_DRY_ON_ONLY、BULB_DRY_OFF_ONLY、BOTH_STOCK_SLOTS_VERIFIED、PASS_BULB_DRY_MENU_STOCK_RESTORED。若无 PASS 不推断无风险，正常关机重启。
本版仅模拟状态，B 门实际仍为原厂。不得用此版验证 RAW 位深。下一步需要确认拍摄空闲与避免曝光时自动恢复的机制，再接入已验证 R4。

## 实机 E24（2026-12-27）
用户 65 秒看到 OFF；日志 ENTER=4、LEAVE=3、OWNER_CHANGED=1、CANCELED_DRAFT=1，证明首次未正常退出的旧菜单 owner 被替换且草稿丢弃。ROW2 visited、CHANGE_MASK=4，但 RIGHT=3、COMMIT_COUNT=0，且未记录 pending 状态，因此不能判断后续究竟是额外确认未完成、进入/退出按键路径不一致或其他条件。R1 前后 STOCK_MATCH、两原厂槽、文本0x3f和星标恢复、零错误。功能提交不通过，未发生 B 门修改。E24B 移除额外确认行，沿用 E23B 已验证右键/左键/MENU 提交模型并记录 ARM/PENDING/COMMIT 计数。
