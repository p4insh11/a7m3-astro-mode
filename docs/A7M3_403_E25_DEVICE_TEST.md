# E25 — ASTRO 原生第七分类设备原型验收（ILCE-7M3 4.03）

上手步骤、版本选择与紧急取日志见 [E25 操作手册](A7M3_403_E25_OPERATION_MANUAL.md)。


## 当前验收进度

只读发现和原厂星标短测已通过。实机日志为 `tests/e25_menu/e25s_stock_star_pass_2026-12-30.log`，4078 B。星标从首次打开 MENU 起持续可见，退出正常。日志以 `E25_SMOKE_STOCK_RESTORED` 结束，星标渲染 8 次、恢复 1 次，根、manager 和槽恢复均为 1，运行、图标及后端错误均为 0。短测未进入 ASTRO 页，因此 `E25_RESTORE_MASK=00000020` 只包含星标恢复位。随后阶段 A 能进入 ASTRO 和上下导航，但直接从 ASTRO 按 MENU 冻结。随后关闭二分表明 `--close-stock` 能退出，下一轮先用最新版短测，再各自冷启动验证页面文字与关闭。

## 当前版本

当前产物为**原生第七分类两项目菜单 + 原厂第七槽星标**（RAM-only，机主已接受一次实机异常重启风险，不写 Flash、不持久化）：

- ELF：`tests/e25_menu/e25_preview.elf`
- SHA256：`6ee106762b8cfac9f87a4e3120bc79c19c02b528ea5de456d27e6582dc4cd490`
- blob：3856 B（上限 4096 B，余 240 B），动态段无 TEXTREL，blob 范围内 0 个重定位；ELF 文件大小 117384 B。
- 辅助代码 884 B，使用原厂图标资源。
- 匿名映射 4 页共 16384 B，分别承载主 blob、marker、原厂树替身和辅助代码。
- 上一版原生星标 ELF 备份为 `tests/e25_menu/e25_preview_native_star.elf`，SHA256 `a72f49de267c8b10f8ff341a70694739a3b892329cad4502f44e0cb8c161ecd0`，已核对。
- 更早第十轮私有页版备份为 `tests/e25_menu/e25_preview_r10.elf`，SHA256 `a6df7d58d7c1b9f41c28311b7cb33460276a363dcfd12ebc5d5dc96e786d9150`，保留。
- 主机回归：C 14 组（含原厂图标资源与根头/恢复门控）通过；Python 67 项（生命周期模型 25、旧日志检查 14、原生发布/守卫/图标/发现及 ELF 载荷契约 28）通过。本轮未连接相机、未执行设备操作。

### 菜单设计与当前限制

当前默认模式未安装文字 GOT，使用原厂占位文字。默认模式在原厂关闭前交还根和 manager；短测固定常态星标。旧控件仍按未确认记账。

1. 在原厂六类后追加 ASTRO，第七槽星标放在 (533,0,91,66)。原厂渲染后定位并应用星标，并验证星标控件类型。
2. 只保留两项，均为原厂两值行（无旧 Apply 行、无四字段私有页）：
   - **Astro Mode**：`OFF` / `ON`。`ON` 固定请求 **Mode 2 MED**（LCD UI 暖红、取景画面原色、EVF 保持原色）；`OFF` 请求恢复原厂原色。
   - **14-bit Bulb**：`OFF` / `ON`，仅沿用现有 B 门 TEST 模拟，不接管曝光控制、不连接真实 14-bit B 门后端。
3. 交互沿用原厂分类/页/行模型：顶部分类栏左右切大分类（第 6 类右到 ASTRO；第 1 类顶栏左可回绕到 ASTRO），页内上下移行/回到分类栏；页内左右是原厂翻页语义（本类仅 1 页，无可见换页）。选中设置行后按原厂编辑/确认手势切换选项；若原厂打开二级选项列表，上下选 `OFF`/`ON` 后中央确认。物理按键到“进入/切换选项”的确切映射尚未在原生行上实机确认，需按观察记录。
4. 两个扩展设置 ID 为 `0x7f01`（Astro Mode）、`0x7f02`（14-bit Bulb），均大于原厂 manager 上限 `0x269`。只在 RAM 命中这两个 ID；其它 ID 全部透传原厂 manager 包装函数。仅替换 manager vtable 的 get(+0x0c)、disable(+0x34)、value-disable(+0x38)、set(+0x44)、exec(+0x54) 五槽；grays/其它槽保留原厂。
5. 保存隔离：事件/关闭/清理路径对上锁的 `view+0x134`、`view+0x14c`、`view+0x155` 做复位/核对，只有 ASTRO 场景或非法分类时才夹紧上一分类并清条件保存字节；普通原厂分类保存语义保持不变。关闭虚拟槽 `VU+0x87b6e4` 在进入原厂退出保存前把分类 7 夹回最近合法原厂分类（默认 6），避免分类 7 进入退出保存键 `0x01070af9`；条件保存键 `0x010708b9` 在进入/离开/退出 ASTRO 前清标志；`0x01071baf` 路径不由两个扩展 ID 触发。未挂钩 `Bkup_Write` 本身。
6. 发布/撤销：installer 预先在数据页构造第七分类节点、单页、两行、四个 OFF/ON 选项、属性表和 manager 替身 vtable。首次活动菜单渲染回调中，在**同一原厂控件更新边界**内：先核对 manager 原厂 vptr 并替换为替身 vtable（原厂 vptr 为 0 时推迟到菜单打开后的首次渲染再核对替换）、保存星标的资源 ID、标志、位置、尺寸及 WidgetMode、把原厂根子表换成 7 项数组并把 count 置 7，再调用原厂刷新/渲染，随后核对根/借用根/三层缓存（count=7、选中分类编号一致）；失败立即回滚原六类并置错误。150 秒限时或错误时先冻结回调（`request=1/2`），等待原厂渲染/关闭回调或菜单关闭后，恢复原厂根六项/选中分类、还原第七槽图标和文本、恢复 manager vptr 与三个回调槽并逐项读回核对。

### 原厂星标与布局恢复

文首构建根据原厂分类游标切换星标资源。第七类选中时预期最后读回 `020cc12f`，移回原厂分类后预期 `020cc117`。记录 `E25_ICON_SELECTED` 与 `E25_ICON_LAST_RENDERED_ID`，并对照实际画面。前者是选中态核验成功次数，后者是最后绘制值，并非退出恢复后的 ID。

若出现 `E25_ICON_FAILURE_STAGE` 或 `E25_ICON_FINAL_STAGE`，保留完整日志。短测下 `E25_RUN_ERROR` 记录整轮错误，`E25_BACKEND_ERROR` 为 0。

短测成功要求星标控件的资源、标志、位置、尺寸与 WidgetMode 经恢复并读回。任一值不符时图标恢复位不置位。


### 原生渲染与保存相关标记

installer 最终日志新增/复用字段（八位十六进制）：

- `E25_NATIVE_PUBLISH`：成功通过缓存核对的发布次数；`E25_NATIVE_VERIFY_FAIL`：发布核对失败并回滚次数（应为 0）。
- `E25_NATIVE_ENTER` / `E25_NATIVE_LEAVE` / `E25_NATIVE_RENDER`：进入/离开 ASTRO 分类与 ASTRO 页渲染计数（成功验收需非零）。
- `E25_NATIVE_LABEL_RENDER` / `E25_NATIVE_LABEL_RESTORE` / `E25_NATIVE_LABEL_MASK`：两行标题/值四个标签的原厂文本写入、恢复/确认与最终未恢复位（最终应为 0）。
- `E25_NATIVE_ICON_RENDER` / `E25_NATIVE_ICON_RESTORE` / `E25_ICON_RENDER` / `E25_ICON_RESTORE`：第七槽图标放置与恢复计数（成功需非零；`E25_ICON_ERROR` 应为 0）。恢复计数仅在全部快照字段核对成功后递增。
- `E25_NATIVE_ICON_OPS` 为辅助函数入口。
- `E25_RESTORE_MASK`：本版定义为四位标签恢复/原厂重绘确认（bit0-3）加第七槽星标资源与布局恢复确认（bit5），完整值 `0000002f`。`E25_BOTH_STOCK_SLOTS_VERIFIED` 核对事件/渲染两槽，`E25_NATIVE_CLOSE_SLOT_VERIFIED` 核对关闭槽；`E25_NATIVE_ROOT_STOCK`、`E25_NATIVE_MANAGER_STOCK`、`E25_NATIVE_SLOTS_STOCK` 为最终三项核对结果（均应为 1）。
- `E25_NATIVE_SAVE_GUARD` / `E25_NATIVE_CLOSE_GUARD`：保存字段修改/夹紧次数，用于确认 ASTRO 进入、切换或退出确实经过护栏。
- `E25_NATIVE_MANAGER_PATCH`：manager 替身 vptr 安装次数（正常为 1）。
- `E25_NATIVE_CACHE_UNCONFIRMED`、`E25_RESTORE_UNCONFIRMED`、`E25_STOP_*`（含新增 `E25_STOP_ICON_PAYLOAD/CODE/CACHEFLUSH/MPROTECT`）、`E25_NATIVE_VERIFY_FAIL`、`E25_MENU_ERROR`、`E25_MENU_ICON_ERROR`：任一出现即本轮失败/未确认，按下方停止规则处理。
- `E25_PASS_NATIVE_MENU_STOCK_RESTORED` 为完整验收标记。
- 旧版 `tools/e25_log_check/check.py` 只针对第十轮及之前的私有页日志（要求 `restore_mask=3f` 等），不适用于本版原生日志；本版按本文清单人工核对。`E25_ACTIVE_EVENT` 直方图在本版未由 blob 记录（为空属预期）。

## 部署与预检（Windows，同 E23B/E24B/E25 旧流程）

Windows 端需自备 `C:\A7M3\pmca-console-v0.18-22-ga82f5ba-win.exe`，仓库未附带。约束：只做本轮一次 RAM-only 实验；不写 Flash、不持久化、不自动启用、不发布网络；不叠加其他实验。

1. **先正常关机再开机**，清除上次 RAM 状态。电量充足、关闭休眠、点亮 LCD、确认相机空闲、未写卡；本轮不拍摄/写卡。
2. 进入服务环境后只读确认 `/tmp_network` 是 tmpfs 且 `/tmp_network/e25.state` 不存在。若文件仍存在或挂载不明，停止本轮，不手动删文件、不在同一次开机重试。
3. 按手册选择模式对应的 ELF，复制到 Windows `C:\A7M3` 并将副本命名为 `e25_preview.elf`。使用 `certutil -hashfile e25_preview.elf SHA256` 核对所选版本的完整哈希。哈希不符则停止。
4. 原厂第 1、6 分类都先停在第 1 页顶部分类栏（按上到分类栏），退出 MENU。
5. `cd C:\A7M3` 后运行 `.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell`；平台 `>`：
   ```
   push e25_preview.elf /tmp_network/e25_preview.elf
   shell
   ```
   BusyBox `#`：
   ```sh
   (trap '' HUP; /tmp_network/e25_preview.elf) </dev/null >/tmp_network/e25.log 2>&1 &
   ```
   Ctrl+C 返回平台 `>`，输入 `exit` 回到 PowerShell，**从启动时刻开始计时**。正常情况下程序在约 150 秒进入收尾，之后等待回调/清理与收尾轮询；若每次回调/收尾较慢，约 220 秒后再取日志。
6. 取日志：重新进入 serviceshell/平台 `>` 后 `pull /tmp_network/e25.log e25.log`。保持相机开机，避免重启丢失 `/tmp_network` 日志。出现 `E25_STOP_*`、`E25_RESTORE_UNCONFIRMED*`、`E25_NATIVE_CACHE_UNCONFIRMED`、`E25_NATIVE_VERIFY_FAIL`、`E25_MENU_ERROR`、`E25_HOOK_CHANGED` 或菜单/取景异常、意外重启时立即停止交互，保留日志，正常关机重启确认原色；同一开机不重跑。若日志尚无终止标记且相机正常，稍后重取。

本次重跑须先完成独立审核。沿用上述步骤，只启动一次。启动后打开原厂 MENU，让根布局在 45 秒观察窗口内就绪。日志依次应出现 `E25_DISC_WAIT_ROOT`、`E25_DISC_ROOT_READY`、`E25_DISC_TAB_LAYOUT`、`E25_ARMED_NATIVE_MENU`、`E25_PUBLISH_VERIFIED`。`E25_STOP_DISC_ROOT` 表示观察窗口内未发现可验证根，尚未安装钩子。若见 `E25_DISC_FAIL`，保留后一行的阶段名。读取失败的字段组不输出占位值。复核失败发生在写入资产和申请目标映射前。保留全部 `E25_DISC_*` 日志，根索引 1/2/5/6 分别为子表、计数、根深度与分类游标。以绝对路径运行且不带参数，工作目录不限。若再次出现 `E25_STOP_PREFLIGHT`，立即取回完整日志，保留 `E25_PREFLIGHT_FAIL` 后一行的原因及可选的 `E25_PREFLIGHT_INDEX`。出现 `E25_EPOCH` 表示已通过这一阶段，继续按下面步骤验收。

原厂根游标在取景与首次打开时是否落在 1–6，以及实测 depth 与扩展节点固定使用 2–5 是否兼容，均待实机验证。

`E25_DISC_CHILD_CHANGED` 表示发布前六个现行子项或根身份核对失败。`E25_WIDGET_RESTORE_UNCONFIRMED` 表示控件或视图换代，旧控件的文字或图标状态无法确认恢复。通过身份检查的新 view 关闭也可触发受控清理，根、manager 和槽的恢复标记与旧控件未确认标记可同时出现。出现任一标记时停止菜单交互，保留日志，按前述停止规则处理。

## 本轮最小验收

`f6cb2d50…` 的默认模式阶段 A 实机完成占位页面导航、选中星标及直退；短测仍卡死。证据归档 `tests/e25_menu/e25log_stageA_placeholder_pass_2026-12-31.log`。新版首先冷启动复测 `--menu-smoke`，只看原厂 MENU 第七槽，随即退出。预期结束为 `E25_SMOKE_CORE_RESTORED_WIDGET_UNCONFIRMED`，核心恢复与旧控件分开判读。

另一次冷启动用 `--text-trial` 仅观察两个标题后直退，不改值。该模式只装 VU 单一文字槽，值及弹窗暂用原厂资源，关闭前归还并复核文字槽。核对 `E25_TEXT_HITS` 非零、`E25_TEXT_REENTRY=0`、`E25_TEXT_TRIAL_SLOT_RESTORED` 与 CLOSE_STAGE/PREP 均为 3。阶段 B/C 及完整 OFF/ON 文本测试继续暂停。

## 历史关闭诊断（已完成）

先用已经复审的 `tests/e25_menu/e25_preview_close_diag_4c8b2eff.elf` 做本节关闭诊断，避免混入选中图标变化。该文件 SHA256 `4c8b2eff9d76af70e519a5310adf4a788b6f9a800534c35c2f799f7fc40ffced`，在主机核对后可按部署步骤以相同设备文件名上传。星标选中态另用文首构建，等关闭诊断后再验。


复审后先冷启动，用 `--close-no-labels`，将输出重定向到 `/tmp_network/e25close.log`。进入第七页后不改值，直接按 MENU 一次。此构建停用了回调内标签写入，因此可能显示原厂占位文字。不要按文字验收。两个诊断模式均不派发设置后端，安装后约 35 秒到期。

仅当前一轮仍冻结且完成安全恢复后，另一次冷启动用 `--close-stock`，日志改为 `/tmp_network/e25close_stock.log`。操作相同，但保存护栏之后、原厂关闭之前会尝试按所有权恢复根与 manager。对比：

- `E25_CLOSE_STAGE` 值 1、2、3 分别为前置、原厂关闭、原厂关闭返回。轮询可能跳过中间值。
- `E25_CLOSE_PREP` 值 1 为尝试原厂树交接，2 为根恢复，3 为 manager 原厂 vptr 也读回并清除安装标记。仅第二模式应达到 3。
- `E25_CLOSE_MGR_STOCK`、`E25_CLOSE_MGR_EXTENSION` 是关闭窗口内替身入口观测计数。回调阻塞时看门狗先打超时标记；收尾阶段每约 5 秒输出 `E25_CLOSE_WAIT_STAGE`，不会强制解除原厂线程。
- `E25_CLOSE_CORE_RESTORED_WIDGET_UNCONFIRMED` 表示原厂关闭返回且核心资源已复核，控件仍未确认。本轮不是阶段 A 完整验收。

若卡死而 serviceshell 仍应答，保持开机，回到平台 `>` 后立即 `pull /tmp_network/e25close.log e25close.log`。保留完整日志和按键时间。若服务也不响应，按既有恢复流程处理；断电会清临时日志。

## 分阶段全模式验收（当前暂停）

三个阶段各自冷启动，使用同一个 ELF，按部署步骤**不带参数**运行。150 秒从程序启动计，包括最多 45 秒的根发现窗口。每轮在 150 秒前退出 MENU 回到取景，等待该轮收尾并取回完整 `e25.log`，主机分别保存。先判定阶段 A，再做阶段 B；B 通过后另开一轮做阶段 C。

### 阶段 A · 只看页面和导航

1. 冷启动并运行 ELF。45 秒内打开 MENU，等发布后按上到顶部分类栏。从第 6 类按右进入 ASTRO，或从第 1 类按左回绕。
2. 确认第七槽显示原厂星标。ASTRO 只有 `Astro Mode` 和 `14-bit Bulb` 两行，两行均为 `OFF`。用上下键核对行高亮。回到顶栏后按左回第 6 类，再进入 ASTRO，复查两行和星标。
3. **不按确认键，不改任何值。** 在 150 秒前按 MENU 退出到取景，保持开机直到收尾。取回完整 `e25.log`，同一开机不重跑。

判读日志：

- 启动及发布见 `E25_ARMED_NATIVE_MENU`、`E25_PUBLISH_VERIFIED`；最终 `E25_NATIVE_PUBLISH` 非零。
- `E25_NATIVE_ENTER`、`E25_NATIVE_LEAVE`、`E25_NATIVE_RENDER`、`E25_NATIVE_LABEL_RENDER`、`E25_NATIVE_LABEL_RESTORE`、`E25_NATIVE_ICON_RENDER`、`E25_NATIVE_ICON_RESTORE` 均应非零。记录 `E25_NATIVE_SAVE_GUARD`、`E25_NATIVE_CLOSE_GUARD`；它们只在实际修正字段时增加，单项为 0 不单独判失败。
- `E25_NATIVE_LABEL_MASK=00000000`，`E25_RESTORE_MASK` 应覆盖 `0x2f`，通常显示 `0000002f`。低四位是标签恢复或原厂重绘确认，bit 5 是星标恢复。全模式明确要求这五位，即使本轮没有改设置。
- `E25_DEADLINE`、`E25_CLOSE_REQUESTED` 后应有 `E25_BOTH_STOCK_SLOTS_VERIFIED`、`E25_NATIVE_CLOSE_SLOT_VERIFIED`、`E25_NATIVE_RESTORE_VERIFIED`、`E25_PASS_NATIVE_MENU_STOCK_RESTORED`。最终 `E25_NATIVE_ROOT_STOCK`、`E25_NATIVE_MANAGER_STOCK`、`E25_NATIVE_SLOTS_STOCK` 均为 1。
- `E25_ERRORS`、`E25_ICON_ERROR`、`E25_ACTUAL`、`E25_RUN_ERROR`、`E25_BACKEND_ERROR`、`E25_FAILURE`、`E25_NATIVE_VERIFY_FAIL` 均为 0，且 `E25_REVISION == E25_APPLIED_REVISION`。阶段 A 另要求 `E25_COMMIT_COUNT=0`。没有 `E25_UI_*` 后端操作属预期。
- 缺最终通过标记，或出现 `E25_PARTIAL*`、`E25_STOP_*`、`E25_RESTORE_UNCONFIRMED*` 时，保留日志并暂停后续阶段。

### 阶段 B · Astro Mode ON/OFF

1. 阶段 A 通过后冷启动，仍不带参数。进入 ASTRO，把 `Astro Mode` 切到 `ON`，核对显示值。若出现原厂选项列表，选择 `ON` 后中央确认。`14-bit Bulb` 保持 `OFF`。
2. 按 MENU 退出到取景，等待 8–10 秒并等后端确认。显示后端只在菜单关闭时派发，过早重开可能触发 `E25_COMMIT_REFUSED_CONTEXT`。按 LCD → EVF → LCD 的顺序完成校准，预期日志为 `E25_UI_MODE_ARMED`、`E25_UI_CAL_LCD1`、`E25_UI_CAL_EVF`、`E25_UI_CAL_LCD2_OK`、`E25_UI_LCD_MED`、`E25_UI_APPLIED`。观察 LCD 菜单 UI 为 MED 暖红，取景画面与 EVF 保持原色。
3. 派发确认后重进 ASTRO，核对 ON 保留。切回 `OFF`，退出到取景并等待 8–10 秒，核对 `E25_UI_OFF_VERIFIED`、`E25_UI_STOCK_PAIR_OK` 以及原厂原色。若到点才自动恢复，记录 `E25_TIMEOUT_OFF_RESULT=0`，但仍缺主动 OFF 验收证据。
4. 150 秒前退回取景，并按阶段 A 的根、槽与图标/标签恢复终止标记收尾。此阶段允许产生提交。出现校准或后端失败标记时保留日志并停止。

### 阶段 C · 14-bit Bulb TEST

1. 阶段 B 通过后冷启动，仍不带参数。保持 `Astro Mode=OFF`，仅将 `14-bit Bulb` 切到 `ON`。退出到取景，等待约 8–10 秒并核对 `E25_COMMIT_NO_CHANGE` 或等价干跑回执。全程不拍摄、不写卡、不操作 B 门。
2. 重入核对 ON 保留，切回 `OFF`，退出等待提交后再重入核对 OFF 保留。150 秒前回到取景，按阶段 A 的恢复终止标记收尾。此阶段允许产生提交，预期无暖色后端应用，`E25_ACTUAL=0`。

## 失败与保护规则

- 任一身份/映射/FNV/根/manager vtable/槽读回不符、发布核对失败、渲染缓存或标签/图标布局不符、恢复核对失败，程序立即停止交互并记录未确认；不继续盲按，不自动重开。
- 所有写入仅在 RAM 与匿名页；不调用 Flash/Backup 写入，不持久化配置，不自动启用显示或 B 门功能，不发起网络连接。
- 若发生意外重启、菜单卡死或原厂功能异常：不要重试，正常关机（卡死时按既有断电恢复流程），重新开机核对原厂菜单与原色；保留 `e25.log` 和操作时间线。
- 本版原生行编辑物理按键、二级弹窗/说明文字、全屏子页隐藏与返回重绑、长时间重复进出以及保存路径所有旁路仍未实机证明，详见[原生可行性审查与实现记录](../research/a7m3-403/E25_NATIVE_MENU_REWORK.md)。原厂星标在本轮短测的首次打开已实机可见；ASTRO 页两行与导航尚待阶段 A 验收。

## 历史版本（私有页，已由本版替代）

第十轮私有页版（当前备份 `e25_preview_r10.elf`，SHA256 `a6df7d58d7c1b9f41c28311b7cb33460276a363dcfd12ebc5d5dc96e786d9150`，blob 3076 B）及更早轮次（`e25f.log`、`e25g.log-1`、`e25h.log` 等）记录保留在 `tests/e25_menu/`。旧版为四字段私有画布、Apply 行和右键切换，不是原生第七分类；本轮代码已移除该私有页实现。旧日志检查器 `tools/e25_log_check/check.py` 继续用于历史日志，不用于本版原生日志。

若见 `E25_STOP_CLOSE_CANCELLED_POWER_CYCLE`，关闭未发生，宿主保留仍可能被控件引用的资源与钩子。停止操作、尽可能取日志后按恢复流程冷启动。只有显式 `--text-trial` 安装单一 VU 文字槽。

菜单退出事件出现后，阶段 5 表示原厂关闭尚未确认。宿主保持清理等待，活动扩展树不会因事件到达而被拆除。

原厂星标短测已获准先冷启动验证。文字试验需另轮复审后进行。关闭门控置位后新增文本调用转回原厂，若已有试验调用仍运行则取消关闭并保留钩子。仅原厂 lazy 指针或其解析后的同一真身可通过槽复核。
