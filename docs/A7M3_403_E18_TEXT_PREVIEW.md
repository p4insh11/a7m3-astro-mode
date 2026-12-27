# E18 — 原生菜单文字可视化（4.03，实验）

仅测试原厂第一个分类第 1 页的六个标题控件；前五行依次显示 TEST: Red display、TEST: Red intensity、TEST: 14-bit BULB、TEST: Metering、TEST: RAW filter，第六行显示 TEST ONLY - NO OK。右侧原厂数值不变，不代表天文配置。此阶段没有第七分类导航或设置绑定。绝对不要按中央确认键；不改变分类、页码、拍摄设置或进入子菜单。仅验证字形与高亮，以及原厂标题恢复。无 Flash 写入，实验 RAM 回调可能导致重启。仅 ILCE-7M3 4.03。

1. 相机正常关机重开，确保电量足，关闭自动休眠，不拍摄/写卡。把 `tests/e18_text_preview/e18_preview.elf` 复制到 Windows C:\A7M3。
2. PowerShell 在 C:\A7M3 执行：

```powershell
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```

平台 >：

```
push e18_preview.elf /tmp_network/e18_preview.elf
shell
```

BusyBox #：

```sh
(trap '' HUP; /tmp_network/e18_preview.elf) </dev/null >/tmp_network/e18.log 2>&1 &
```

3. Ctrl+C 回到平台 >，exit。马上打开 MENU，用左右键切到第一个相机分类，第 1 页。到达后不再左右移动。0–35 秒观察是否出现 TEST 标题；仅在该页上下移动 1–2 行（不要到顶部/底部，不按 OK），查看高亮。
4. 启动后 40–95 秒仍在同一页，每隔约 10 秒上下移动一行触发原厂刷新及恢复，观察标题是否恢复。105 秒后退出 MENU。若未恢复、异常或重启，不要重跑，正常关机、重开恢复 RAM。
5. 重新连接 serviceshell，在平台 > 取回（不是 BusyBox #）：

```
pull /tmp_network/e18.log e18.log
```

记录 TEST 文字是否可见、上下高亮是否正常、原厂文字是否恢复。日志 E18_PASS_LABEL_CALLS_RESTORED 只证明 native 文本调用及六个资源 ID/回调 slot 恢复，不证明实际视觉或独立导航。任何 STOP/UNCONFIRMED 都需要关机重开，不要重复测试。

## 构建结果

ARM 交叉编译成功；复制的代码小于 4096 字节、内部唯一代码重定位为 PC 相对调用。独立导航模型 59049 个五步序列通过（主机模拟；没有相机输入绑定）。首次实机文本 setter 仍有风险。测试仅在所有真实 popup / GEN_Label vptr、类别、页和资源 ID 守卫匹配时才执行。

## 实机结果
E18_HITS=17，ROW_MASK=0x3f，ROOT_BEFORE=ROOT_AFTER，COUNT_AFTER=6，STOCK_SLOT_VERIFIED。用户确实短暂看到自定义文字，切页后自动恢复原文。PHASE=4、ERROR=1、RESTORE_MASK=0，无法定位是哪一个守卫触发，也无法确认逐项 restore 或行高亮。文字渲染证实，无须重复。
