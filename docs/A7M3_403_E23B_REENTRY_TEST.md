# E23B — Mode2 菜单再次进入与恢复诊断（4.03）
E23 的 MED/HIGH 本地色值通过，未证明第三次进入和关闭；85 秒菜单消失。E23B 不放宽既有原厂页面/所有权/颜色守卫。记录每次原厂右键进入尝试的 mode/category/page/row/root/blocked 等条件、原厂 owner/root 拒绝计数、实时入/退/错误、10秒 heartbeat、两个原厂槽状态；菜单错误自动执行受守卫的颜色恢复，125秒 uptime 期限结束后恢复。成功的两档、实际 EVF 更新、显式 OFF 后提前收尾。该版没有事先证实是某项特定故障，不保证菜单一定能再进入。

## 一轮测试
正常关机重启，关闭休眠，LCD 点亮；不拍摄、不写卡、不叠加其他实验。原厂第1和第6分类都在第1页，停在顶部分类栏后退出 MENU。复制 tests/e23b_display/e23b_preview.elf 到 C:\A7M3。
```powershell
cd C:\A7M3
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```
平台 >:
```
push e23b_preview.elf /tmp_network/e23b_preview.elf
shell
```
BusyBox:
```sh
(trap '' HUP; /tmp_network/e23b_preview.elf) </dev/null >/tmp_network/e23b.log 2>&1 &
```
Ctrl+C 后在平台 > 输入 exit，计时。
1. 0–20s：进入第6分类第1页顶部分类栏（星标处，不是下方设置行），右一进入 ASTRO，Display 右两次到 UI red，MED 不改，左、MENU。
2. 20–40s：LCD 等8秒，EVF 看5秒，回 LCD 等5秒，首次校验后 UI 应红。
3. 40–55s：再次看 EVF 5秒、再回 LCD 5秒，确认切换原色/红色（这次切换必须在已变红之后）。
4. 55–75s：重新进入 ASTRO，下、右切 HIGH；左、MENU，等待8秒。
5. 75–100s：第三次 MENU，明确将选中位置停在第6分类顶部分类栏、第1页，右一次进入 ASTRO。若仍然不出现，不继续盲目按键；记录所在页/选中行和颜色，按 MENU 回正常拍摄。若出现，Display 右一次到 OFF，左、MENU，等待10秒确认原色。
6. 110–175s：成功时提前结束；如未成功，保持普通拍摄，等待175秒后再连服务模式。直接在 >: `pull /tmp_network/e23b.log e23b.log`。若110秒后取回且缺少最终 E23B_BOTH_STOCK_SLOTS_VERIFIED 或 STOP/最终判定，退出再等待175秒取完整日志。
若出现任何异常停止交互，正常关机重启，确认原色。若菜单无法进入，最后日志需包含 NAV / HEARTBEAT / 最终恢复记录。
E23B 仅 RAM；沿用E23后端，未新增对原厂设置的写入；不写Flash，无实际背光调节。宿主模拟测试通过，ARM blob 3996B，直接分支范围及嵌入模块逐字节检查通过。实际 UI 并发/重新进入仍需实机。

## 实机结果（2026-12-27）
E23B_PASS_UI_MENU_RESTORED：三次进入、三次退出，8次渲染、change_mask=3、UI_LEVELS=3、LCD 更新3次、EVF更新1次、主动关闭1次、最终 local/adj1/adj2均 ffffffff、恢复 mask=0x3f、星标恢复3次、两原厂槽验证、零错误。延迟跟踪 MED/HIGH 两个本地与相邻缓存均匹配。用户提出半按快门可能直接退出 MENU；本轮未专门验证该退出路径，不能将前一 E23 异常归因于快门。
