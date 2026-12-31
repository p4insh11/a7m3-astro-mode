# Sony A7M3 4.03 · E25 操作手册

适用于 ILCE-7M3 4.03。状态更新于 **2026-12-31**。需要完整验收标准时，查阅[设备验收文档](A7M3_403_E25_DEVICE_TEST.md)。

## 现在能测什么

- `--discover` 已实机通过。它只读核对根、槽和布局。
- `8b25b8e9…` 的 `--menu-smoke` 已实机通过。星标从首次打开 MENU 起持续可见，退出正常，日志结束于 `E25_SMOKE_STOCK_RESTORED`。
- 旧全模式已实机确认可进入第七类 ASTRO，显示 `Astro Mode` 和 `14-bit Bulb` 两行，初始均为 `OFF`，上下导航正常。
- **待解决：进入 ASTRO 后按 MENU 退出会卡死。** 第七页出现前退出正常。已发生的冻结场次没有取到关闭日志，无法确定锁死阶段。
- 已放弃自定义望远镜图标。第七槽用原厂星标，前景和底框由原厂管理。最新构建增加选中态，仍待实机验证。
- 关闭诊断已完成：`--close-no-labels` 仍冻结，`--close-stock` 可正常退出。最新默认模式在原厂关闭前归还根和 manager，本轮已撤下文字 GOT，页面可显示原厂占位文字。

## 先选对 ELF

文件均在 `tests/e25_menu/`。完整历史校验值见 [SHA256.txt](../tests/e25_menu/SHA256.txt)。

| 仓库文件 | 大小 | SHA256 | 使用场景 |
| --- | ---: | --- | --- |
| `e25_preview.elf` | 117384 B | `6ee106762b8cfac9f87a4e3120bc79c19c02b528ea5de456d27e6582dc4cd490` | 关闭交接与星标回归隔离版，先短测再单轮直退。 |
| `e25_preview_selected_star_68bd9114.elf` | 115160 B | `68bd911412f2a20f062efbe8c1dbf95d30f0c0592b4b6bfd5864c376abf597ce` | 历史选中态构建。 |
| `e25_preview_close_diag_4c8b2eff.elf` | 114920 B | `4c8b2eff9d76af70e519a5310adf4a788b6f9a800534c35c2f799f7fc40ffced` | 已复审的关闭诊断版，用于本轮两种关闭诊断。 |
| `e25_preview_astro_close_freeze_8b25b8e9.elf` | 114456 B | `8b25b8e9809ce9ce3076aab9fb8b574afb7f78fff008e40f5964abbafe0bf382` | 历史星标短测通过件。同一文件的全模式已观察到直退冻结，仅供记录。 |

每轮都在 Windows 核对选中文件的**完整哈希**。设备端统一文件名为 `/tmp_network/e25_preview.elf`，这个文件名不能区分版本。

## 安全与恢复

- 全程 RAM-only。不写 Flash、不持久化、不叠加其他实验。不拍摄或写卡。确保电量充足、LCD 点亮、相机空闲。
- 每轮先正常关机再开机。同一开机只运行一次。确认 `/tmp_network` 为 tmpfs 且 `e25.state` 不存在。已有状态文件或挂载不明就停止。
- `--discover` 只读目标内存。其余模式会安装临时 RAM 钩子。本流程允许通过 `push` 上传核验过的 ELF；不要用 `push` 上传探针脚本。
- 遇到 `E25_STOP_*`、`E25_PARTIAL*`、恢复未确认或实际画面异常，停止按键和后续阶段。先尽可能保存日志，再按恢复流程处理。
- 若相机正常响应，正常关机。若完全冻结且无法正常关机，先尝试取日志，随后按机主既有流程断电、拔电池，重新装电池开机。确认原厂六类、原色和 MENU 操作恢复。断电会清除 tmpfs 日志。

## Windows 操作前准备

1. 将选中的 ELF 复制到 `C:\A7M3`，在该目录将副本命名为 `e25_preview.elf`，保留仓库中的原文件。
2. 在 PowerShell 执行下列命令。先核对哈希，再执行最后一行进入服务环境。

```powershell
cd C:\A7M3
certutil -hashfile e25_preview.elf SHA256
.\pmca-console-v0.18-22-ga82f5ba-win.exe serviceshell
```

3. 相机端预先把原厂第 1 类、第 6 类都停在第 1 页顶栏，再退出 MENU。
4. 在 serviceshell 平台提示符 `>` 输入 `shell`，进入 BusyBox `#`。用以下只读检查确认挂载及状态：

```sh
cat /proc/mounts
ls -l /tmp_network/e25.state
```

确认挂载表里 `/tmp_network` 为 `tmpfs`，且状态文件不存在。按 Ctrl+C 返回平台 `>`，再执行：

```text
push e25_preview.elf /tmp_network/e25_preview.elf
shell
```

## 模式速查

在 BusyBox `#` 只选一条命令。日志独立命名。命令提交后按 Ctrl+C 返回平台，各轮从启动时刻计时。

### 只读发现 · `--discover`

```sh
(trap '' HUP; /tmp_network/e25_preview.elf --discover) </dev/null >/tmp_network/e25d.log 2>&1 &
```

可用关闭诊断版先检查环境。45 秒内打开 MENU，等布局就绪。成功依次见 `E25_DISC_ROOT_READY`、`E25_DISC_TAB_LAYOUT`、`E25_DISC_ONLY_DONE`。取回 `e25d.log`。本模式到达成功标记便退出。

### 原厂星标短测 · `--menu-smoke`

```sh
(trap '' HUP; /tmp_network/e25_preview.elf --menu-smoke) </dev/null >/tmp_network/e25s.log 2>&1 &
```

验证安装、星标及清理，不派发设置后端。45 秒内打开 MENU，只看第七槽，按需用上键到顶栏；不进入 ASTRO、不改值，随即回取景。安装后约 20 秒请求清理。取回 `e25s.log`。当前预期为 `E25_SMOKE_CORE_RESTORED_WIDGET_UNCONFIRMED`；历史完整通过标记为 `E25_SMOKE_STOCK_RESTORED`；核心资源已恢复但证据不齐会输出 `E25_SMOKE_INCOMPLETE_RESOURCES_RESTORED`。

### 关闭诊断 1 · `--close-no-labels`

```sh
(trap '' HUP; /tmp_network/e25_preview.elf --close-no-labels) </dev/null >/tmp_network/e25close.log 2>&1 &
```

**历史诊断使用 `4c8b2eff…`。** 45 秒内打开 MENU。到顶栏后从第 6 类向右进入第七页，也可从第 1 类向左回绕。允许显示原厂占位文字。进入后不移动行、不确认、不改值，直接按 MENU 一次退出。

安装后约 35 秒到期。预期有 `E25_DIAG_CLOSE_NO_LABELS`、关闭阶段及 manager 计数。见 `E25_CLOSE_CORE_RESTORED_WIDGET_UNCONFIRMED` 表示原厂关闭返回，核心恢复已确认，旧控件仍未确认。将完整 `e25close.log` 发回评审。

### 关闭诊断 2 · `--close-stock`

仅在诊断 1 仍冻结、已恢复原厂并另一次冷启动后使用，同样用 `4c8b2eff…`。按钮操作和时限同诊断 1。

```sh
(trap '' HUP; /tmp_network/e25_preview.elf --close-stock) </dev/null >/tmp_network/e25close_stock.log 2>&1 &
```

预期有 `E25_DIAG_CLOSE_STOCK`。原厂关闭前尝试先归还根和 manager，`E25_CLOSE_PREP_FINAL=00000003` 表示两者交还完成。取回 `e25close_stock.log`。核心恢复标记同诊断 1。两种诊断的未确认结果都不能判完整通过。

### 默认模式 · 不带参数 · 先验证页面与单次关闭

```sh
(trap '' HUP; /tmp_network/e25_preview.elf) </dev/null >/tmp_network/e25.log 2>&1 &
```

适用于修复后的完整验收，约 150 秒从启动时算起，包含根发现。每个阶段独立冷启动，150 秒前退出到取景，待收尾后取 `e25.log`。

- A：看两行和导航，不确认、不改值。当前版本只测一次直退，原厂占位文字属预期。
- B：单独验证 Astro Mode ON/OFF。每次操作后退出 MENU，等 8–10 秒及后端确认；详见设备验收文档。
- C：单独验证 14-bit Bulb TEST，不拍摄、不操作 B 门。
- 全模式终止通过标记为 `E25_PASS_NATIVE_MENU_STOCK_RESTORED`。当前直退预期 `E25_CLOSE_CORE_RESTORED_WIDGET_UNCONFIRMED`，表示核心恢复已核验。B/C 及菜单重入暂停。

## 日志判读速查

多数计数和状态以八位十六进制输出。

| 标记 | 看什么 |
| --- | --- |
| `E25_BEGIN` | 进程启动。 |
| `E25_DISC_WAIT_ROOT` / `E25_DISC_ROOT_READY` | 等待 / 已找到可验证原厂根。初始化期间可短暂未就绪。 |
| `E25_DISC_TAB_LAYOUT` / `E25_DISC_ONLY_DONE` | 已核对布局 / 只读发现正常结束。 |
| `E25_DISC_FAIL` / `E25_STOP_DISC_ROOT` | 记下失败阶段。最终未就绪或停止则保留日志。 |
| `E25_INSTALL_BEGIN` / `E25_ARMED_NATIVE_MENU` / `E25_PUBLISH_VERIFIED` | 开始安装 / 已挂钩 / 已验证菜单发布。 |
| `E25_NATIVE_ICON_RENDER` / `E25_NATIVE_ICON_RESTORE` | 星标写入及恢复核验成功次数。 |
| `E25_ICON_SELECTED` / `E25_ICON_LAST_RENDERED_ID` | 最新构建的选中态成功次数和最后绘制资源 ID。选中为 `020cc12f`，离开后为 `020cc117`。 |
| `E25_RESTORE_MASK` | 星标位 `0x20`。全模式还要求标签位，合计覆盖 `0x2f`。 |
| `E25_NATIVE_ROOT_STOCK` / `E25_NATIVE_MANAGER_STOCK` / `E25_NATIVE_SLOTS_STOCK` | 核心恢复三项均应为 1。 |
| `E25_SMOKE_STOCK_RESTORED` / `E25_SMOKE_INCOMPLETE_*` | 短测完整通过 / 证据不足。 |
| `E25_CLOSE_STAGE` / `E25_CLOSE_WAIT_STAGE` | 1 前置、2 原厂关闭、3 已返回、4 取消关闭。宿主轮询可能看不到所有中间值。 |
| `E25_CLOSE_PREP` / `E25_CLOSE_PREP_FINAL` | 关闭诊断 2 的交接。1 尝试、2 根已归还、3 manager 也已验证。 |
| `E25_CLOSE_MGR_STOCK` / `E25_CLOSE_MGR_EXTENSION` | 关闭窗口内替身入口计数，不能证明原厂调用返回。 |
| `E25_CLOSE_CORE_RESTORED_WIDGET_UNCONFIRMED` | 核心恢复已核验，旧控件未确认。 |
| `E25_WD_FIRST_ENTER` / `E25_WD_FIRST_EXIT` / `E25_WD_PHASE_TIMEOUT` | 回调计数和看门狗超时。超时停止；宿主不会强行抢占原厂调用。 |
| `E25_ERRORS` / `E25_ICON_ERROR` / `E25_RUN_ERROR` / `E25_BACKEND_ERROR` | 回调、图标、整轮、后端故障状态；成功应全为 0。诊断模式还应无后端提交。 |
| `E25_STOP_*` / `E25_PARTIAL*` / `E25_RESTORE_UNCONFIRMED*` | 停止或未完整通过。保留日志，暂停后续阶段。 |
| `E25_PASS_NATIVE_MENU_STOCK_RESTORED` | 全模式完整验收通过。 |

## 取日志和故障处理

- **正常**：等待终止标记对应的收尾时间，相机保持开机。回到 serviceshell 平台 `>`，按模式取对应文件。
- **卡死但服务仍应答**：停止按键，立刻取目前完整日志。尤其保留最后阶段、心跳与关闭等待值。
- **服务也不应答**：按上方恢复流程处理，记录文件版本、模式及冻结时间。断电后原临时日志无法补取。
- 提前取回的日志可能只有前半段。若相机正常并仍在收尾，可再次 pull 到另一文件名，避免覆盖现场快照。历史短测日志不能充当冻结轮的日志。

```text
pull /tmp_network/e25d.log e25d.log
pull /tmp_network/e25s.log e25s.log
pull /tmp_network/e25close.log e25close.log
pull /tmp_network/e25close_stock.log e25close_stock.log
pull /tmp_network/e25.log e25.log
```

上面只执行本轮对应的一行。

## 本轮实测和下一步

旧 `f6cb2d50…` 的默认模式已实机通过第七页导航、选中星标和直退，文本为原厂占位。恢复证据为 CLOSE_STAGE=3、CLOSE_PREP=3、三个核心恢复位均为 1 及旧控件未确认；`--menu-smoke` 仍冻结。旧通过件备份为 `e25_preview_stageA_placeholder_f6cb2d50.elf`。

1. 复审后用新版冷启动测 `--menu-smoke`，只开原厂 MENU 看第七槽并早些直接退出。新版短测关闭前先归还核心资源，预期 `E25_SMOKE_CORE_RESTORED_WIDGET_UNCONFIRMED`，不能视为旧控件已恢复。
2. 另一次冷启动，以 `--text-trial` 运行并把输出存到独立日志。进入 ASTRO，看两个标题后直接退出，不确认、不改值。值和弹窗仍由原厂资源提供，本轮只试标题。
3. 取回日志，期望 `E25_TEXT_HITS` 非零、`E25_TEXT_REENTRY=0`、`E25_TEXT_TRIAL_SLOT_RESTORED` 及关闭阶段/交接均为 3。控制项 OFF/ON 的完整文本和 B/C 仍等待后续验证。

```sh
(trap '' HUP; /tmp_network/e25_preview.elf --text-trial) </dev/null >/tmp_network/e25text.log 2>&1 &
```

平台 `>` 取回 `pull /tmp_network/e25text.log e25text.log`。冻结时优先保留日志。

原厂星标短测已获准先冷启动验证。文字试验需另轮复审后进行。关闭门控置位后新增文本调用转回原厂，若已有试验调用仍运行则取消关闭并保留钩子。仅原厂 lazy 指针或其解析后的同一真身可通过槽复核。
