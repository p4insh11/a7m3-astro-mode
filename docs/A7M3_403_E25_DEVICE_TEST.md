# E25 — ASTRO 原生第七分类设备原型验收（ILCE-7M3 4.03）


## 本轮只做分阶段复测

先冷启动，核对本页 ELF 哈希，从绝对路径加 `--discover` 运行，输出到独立日志。只打开 MENU 等 `E25_DISC_ONLY_DONE`，取回日志后再判断是否需要安装测试。此模式只读打开目标内存，完成布局检查后直接退出。下方完整交互验收暂缓。

仅在独立复审通过后，另一次冷启动用 `--menu-smoke` 做安装测试。打开 MENU 看第七槽原厂星标，立即退出到取景。不导航、不改值。该模式安装后约 20 秒发出清理请求，跳过显示后端提交。只有无宿主或回调错误、已发布且图标恢复证据完整才输出 `E25_SMOKE_STOCK_RESTORED`。若只确认根、manager 与槽已恢复，短测仍未通过，记录 `E25_SMOKE_INCOMPLETE_RESOURCES_RESTORED`。自定义图标创建和释放已暂时从回调关闭，旧望远镜验收项暂不适用。

两次分别保留完整日志。若后台退出前出现 `E25_WD_ATTACH_DETACH_UNCONFIRMED`，表示初始 attach 等待超时且显式 detach 未获确认。若服务环境仍能应答，先立即 pull 到主机另存，再做其他处理。断电会清除临时日志。留意 `E25_INSTALL_BEGIN`、`E25_ARMED_NATIVE_MENU`、`E25_WD_FIRST_ENTER/EXIT`、`E25_WD_PHASE_TIMEOUT` 及实际操作时间。看门狗只请求已有所有权门控的清理，无法抢占已经阻塞的原厂函数。


## 当前版本

当前产物为**原生第七分类两项目菜单 + 原创望远镜/四角星图标原型**（RAM-only，机主已接受一次实机异常重启风险，不写 Flash、不持久化）：

- ELF：`tests/e25_menu/e25_preview.elf`
- SHA256：`6f68d6eff59b4eecabdd7fce52747accf25971da3e57a11b7d695af094701365`
- blob：3984 B（上限 4096 B，余 112 B），动态段无 TEXTREL，blob 范围内 0 个重定位；ELF 文件大小 140564 B。
- 图标载荷：ELF 内 `.text.e25icon` 辅助代码 760 B + `.rodata.e25icon` 两帧 96×66 RGBA4444 纹理 25344 B，不新增 `/tmp_network` 外部文件。
- 运行 RAM：11 页匿名映射共 45056 B：页 0 blob RX；页 1 marker RW（3888 B）；页 2 原厂树/属性/manager 替身数据 RW（`struct e25_native` 1288 B）；页 3 图标辅助代码 RX；页 4–10 纹理数据 RW。blob 仍复用现有 ptrace/mmap 注入外壳与构建链；本轮不创建动态 ImageData，但匿名映射沿用旧版不 unmap 行为。
- 上一版原生星标 ELF 备份为 `tests/e25_menu/e25_preview_native_star.elf`，SHA256 `a72f49de267c8b10f8ff341a70694739a3b892329cad4502f44e0cb8c161ecd0`，已核对。
- 更早第十轮私有页版备份为 `tests/e25_menu/e25_preview_r10.elf`，SHA256 `a6df7d58d7c1b9f41c28311b7cb33460276a363dcfd12ebc5d5dc96e786d9150`，保留。
- 主机回归：C 13 组（既有回归 12 组和根头/恢复门控用例 1 组）通过；Python 63 项（生命周期模型 25、旧日志检查 14、原生发布/守卫/图标/发现及 ELF 载荷契约 24）通过。本轮未连接相机、未执行设备操作。

### 本版菜单与行为

1. 在原厂顶部分类栏六类末尾追加第七类 **ASTRO**，原六类顺序和各自页面/行/游标逻辑不变。第七槽优先使用**原创望远镜/四角星图标**（未选中/未聚焦灰色 normal 纹理，选中白色 selected 纹理），由 blob 在每次原厂控件更新后放置于 `(533,0,91,66)`；动态图像创建/校验/填充任何一步失败时自动回退原厂星标（未选/未聚焦 `0x020cc117`，选中 `0x020cc12f`），不中断菜单；全屏原厂子页隐藏分类栏与返回重绑未单独验证。
2. 只保留两项，均为原厂两值行（无旧 Apply 行、无四字段私有页）：
   - **Astro Mode**：`OFF` / `ON`。`ON` 固定请求 **Mode 2 MED**（LCD UI 暖红、取景画面原色、EVF 保持原色）；`OFF` 请求恢复原厂原色。
   - **14-bit Bulb**：`OFF` / `ON`，仅沿用现有 B 门 TEST 模拟，不接管曝光控制、不连接真实 14-bit B 门后端。
3. 交互沿用原厂分类/页/行模型：顶部分类栏左右切大分类（第 6 类右到 ASTRO；第 1 类顶栏左可回绕到 ASTRO），页内上下移行/回到分类栏；页内左右是原厂翻页语义（本类仅 1 页，无可见换页）。选中设置行后按原厂编辑/确认手势切换选项；若原厂打开二级选项列表，上下选 `OFF`/`ON` 后中央确认。物理按键到“进入/切换选项”的确切映射尚未在原生行上实机确认，需按观察记录。
4. 两个扩展设置 ID 为 `0x7f01`（Astro Mode）、`0x7f02`（14-bit Bulb），均大于原厂 manager 上限 `0x269`。只在 RAM 命中这两个 ID；其它 ID 全部透传原厂 manager 包装函数。仅替换 manager vtable 的 get(+0x0c)、disable(+0x34)、value-disable(+0x38)、set(+0x44)、exec(+0x54) 五槽；grays/其它槽保留原厂。
5. 保存隔离：事件/关闭/清理路径对上锁的 `view+0x134`、`view+0x14c`、`view+0x155` 做复位/核对，只有 ASTRO 场景或非法分类时才夹紧上一分类并清条件保存字节；普通原厂分类保存语义保持不变。关闭虚拟槽 `VU+0x87b6e4` 在进入原厂退出保存前把分类 7 夹回最近合法原厂分类（默认 6），避免分类 7 进入退出保存键 `0x01070af9`；条件保存键 `0x010708b9` 在进入/离开/退出 ASTRO 前清标志；`0x01071baf` 路径不由两个扩展 ID 触发。未挂钩 `Bkup_Write` 本身。
6. 发布/撤销：installer 预先在数据页构造第七分类节点、单页、两行、四个 OFF/ON 选项、属性表和 manager 替身 vtable。首次活动菜单渲染回调中，在**同一原厂控件更新边界**内：先核对 manager 原厂 vptr 并替换为替身 vtable（原厂 vptr 为 0 时推迟到菜单打开后的首次渲染再核对替换）、保存第七槽原厂图标 ID/标志、把原厂根子表换成 7 项数组并把 count 置 7，再调用原厂刷新/渲染，随后核对根/借用根/三层缓存（count=7、选中分类编号一致）；失败立即回滚原六类并置错误。150 秒限时或错误时先冻结回调（`request=1/2`），等待原厂渲染/关闭回调或菜单关闭后，恢复原厂根六项/选中分类、还原第七槽图标和文本、恢复 manager vptr 与三个回调槽并逐项读回核对。

### 原创图标接入与回退

- 纹理由 `tools/e25_menu/make_icon_texture.py` 从 `assets/astro_icon/astro-icon-{normal,selected}.png` 离线生成：原图 91×66，纹理宽按 16 对齐为 **96×66**（列 91–95 全透明），每像素 16-bit 小端 `(R4<<12)|(G4<<8)|(B4<<4)|A4`（format 7），灰度通道 8-bit 按 `(c+8)//17` 量化（normal 160→9、selected 255→15；alpha 每态 6006 像素中 298 个改变，最大误差 8/255）。两帧共 25344 B，SHA256 `3c9963025592df07f394cdfb4de6193ca6cee5b5fd8a3bc5526e9602a027e041`。
- 目标进程内由页 3 辅助函数调用原厂 `ResourceManager::createImage`（libObj+0x5df608，format 7）创建动态 ImageData，经 `GraphicsImage::sys_getInternalObject` 与内部位图锁定接口写入两帧纹理，再用原厂 `GEN_Icon::setImage` 显示；成功后在菜单退出/清理时恢复原厂星标 ID/标志、零矩形并析构动态 ImageData。接口地址/调用顺序、与 `GEN_QRCode`/`GEN_CacheInsImg` 的对照见[图标接入记录](../research/a7m3-403/E25_TELESCOPE_ICON.md)。
- 格式 7 = RGBA4444、96 宽行 stride=192、动态 res_id 在 `GEN_Icon` 路径可用、96 宽纹理在 91×66 布局内的缩放/裁切、纹理直通 alpha（非预乘）和动态资源释放时序均为基于 4.03 反汇编/调用点推断，**未实机证实**；任何图标失败由回退保护兜底，但不得据日志通过把未出现的自定义图标判为完整通过。

### 原生渲染与保存相关标记

installer 最终日志新增/复用字段（八位十六进制）：

- `E25_NATIVE_PUBLISH`：成功通过缓存核对的发布次数；`E25_NATIVE_VERIFY_FAIL`：发布核对失败并回滚次数（应为 0）。
- `E25_NATIVE_ENTER` / `E25_NATIVE_LEAVE` / `E25_NATIVE_RENDER`：进入/离开 ASTRO 分类与 ASTRO 页渲染计数（成功验收需非零）。
- `E25_NATIVE_LABEL_RENDER` / `E25_NATIVE_LABEL_RESTORE` / `E25_NATIVE_LABEL_MASK`：两行标题/值四个标签的原厂文本写入、恢复/确认与最终未恢复位（最终应为 0）。
- `E25_NATIVE_ICON_RENDER` / `E25_NATIVE_ICON_RESTORE` / `E25_ICON_RENDER` / `E25_ICON_RESTORE`：第七槽图标放置与恢复计数（成功需非零；`E25_ICON_ERROR` 应为 0）。自定义图标另见下列字段，回退原厂星标时 `E25_ICON_ERROR` 仍为 0。
- `E25_NATIVE_ICON_OPS`：页 3 图标辅助函数入口地址（应为非零匿名映射地址）；`E25_NATIVE_ICON_CUSTOM_CREATE` / `_FAIL` / `_RELEASE`：动态图像创建成功、创建失败、释放计数。
- `E25_NATIVE_ICON_CUSTOM_SEEN` / `_READY` / `_FAILED`：normal(bit0)/selected(bit1) 两态位图；正常完整流程最终 `SEEN=00000003`、`READY=00000000`、`FAILED=00000000`、`FAIL=00000000`、`CREATE>=2`、`RELEASE>=2`；`E25_NATIVE_ICON_CUSTOM_ID_NORMAL` / `_SELECTED` 为最后动态 res_id，应非 0 且非 `ffffffff`（不等于原厂 `020cc117/020cc12f`）。
- `E25_RESTORE_MASK`：本版定义为四位标签恢复/原厂重绘确认（bit0-3）加第七槽图标原 ID 恢复确认（bit5），完整值 `0000002f`。`E25_BOTH_STOCK_SLOTS_VERIFIED` 核对事件/渲染两槽，`E25_NATIVE_CLOSE_SLOT_VERIFIED` 核对关闭槽；`E25_NATIVE_ROOT_STOCK`、`E25_NATIVE_MANAGER_STOCK`、`E25_NATIVE_SLOTS_STOCK` 为最终三项核对结果（均应为 1）。
- `E25_NATIVE_SAVE_GUARD` / `E25_NATIVE_CLOSE_GUARD`：保存字段修改/夹紧次数，用于确认 ASTRO 进入、切换或退出确实经过护栏。
- `E25_NATIVE_MANAGER_PATCH`：manager 替身 vptr 安装次数（正常为 1）。
- `E25_NATIVE_CACHE_UNCONFIRMED`、`E25_RESTORE_UNCONFIRMED`、`E25_STOP_*`（含新增 `E25_STOP_ICON_PAYLOAD/CODE/TEXTURE/CACHEFLUSH/MPROTECT`）、`E25_NATIVE_VERIFY_FAIL`、`E25_MENU_ERROR`、`E25_MENU_ICON_ERROR`：任一出现即本轮失败/未确认，按下方停止规则处理。
- 最终标记 `E25_PASS_NATIVE_MENU_STOCK_RESTORED` 表示程序通过（本版额外要求两态自定义图标创建并释放、无失败）；`E25_PARTIAL_CUSTOM_ICON` 表示原厂菜单/槽恢复成功但自定义图标回退/未完成；`E25_PARTIAL`、`E25_PARTIAL_PENDING_REVISION` 或缺少终止标记表示未确认/部分通过。
- 旧版 `tools/e25_log_check/check.py` 只针对第十轮及之前的私有页日志（要求 `restore_mask=3f` 等），不适用于本版原生日志；本版按本文清单人工核对。`E25_ACTIVE_EVENT` 直方图在本版未由 blob 记录（为空属预期）。

## 部署与预检（Windows，同 E23B/E24B/E25 旧流程）

Windows 端需自备 `C:\A7M3\pmca-console-v0.18-22-ga82f5ba-win.exe`，仓库未附带。约束：只做本轮一次 RAM-only 实验；不写 Flash、不持久化、不自动启用、不发布网络；不叠加其他实验。

1. **先正常关机再开机**，清除上次 RAM 状态。电量充足、关闭休眠、点亮 LCD、确认相机空闲、未写卡；本轮不拍摄/写卡。
2. 进入服务环境后只读确认 `/tmp_network` 是 tmpfs 且 `/tmp_network/e25.state` 不存在。若文件仍存在或挂载不明，停止本轮，不手动删文件、不在同一次开机重试。
3. 将 `tests/e25_menu/e25_preview.elf` 复制到 Windows `C:\A7M3`，用 `certutil -hashfile e25_preview.elf SHA256` 核对文首 SHA256 `6f68d6eff59b4eecabdd7fce52747accf25971da3e57a11b7d695af094701365`。哈希不符不上传。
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

## 实机验证步骤（约 150 秒窗口内）

**重要：显示后端只在原厂菜单关闭且无活动 ASTRO 页后派发。** 每次切换 `Astro Mode` 并退出 MENU 后，至少等 8–10 秒，不要立刻重开菜单；等待日志出现对应后端/显示标记后再重入。若在等待期间打开菜单，程序会记录 `E25_COMMIT_REFUSED_CONTEXT` 并停止，按失败处理。**到 150 秒前请先退出 MENU 回到取景**；若此时仍在 MENU/ASTRO，需要再按一次方向/MENU 触发渲染或关闭回调完成清理，否则会报 `E25_STOP_ACTIVE_POWER_CYCLE`。

1. **进入与图标原生外观**：打开 MENU，逐类左右移动核对原厂 1–6 类顺序和页面正常；到第 6 类第 1 页顶部分类栏按右一次，进入最右侧第七 ASTRO 分类（或从第 1 类顶栏左回绕）。观察：其余原厂分类仍显示原厂图标；最右第七槽应显示原创灰色望远镜/四角星（未选中），进入 ASTRO 后应切换为白色（选中），退出/切回第 6 类恢复灰色；若显示原厂星标或缺失，记录画面并检查日志 `E25_NATIVE_ICON_CUSTOM_FAIL/FAILED`、`E25_PARTIAL_CUSTOM_ICON`，不得把回退星标判为自定义图标通过。页面为单页两行 `Astro Mode` / `14-bit Bulb`，当前值均为 `OFF`，没有旧 Apply 行和四字段页面；记录是否出现原厂二级列表/底部说明文字（当前说明/选项资源为原厂占位，若出现非自定义说明请记录，不视为通过项）。
2. **行导航**：在 ASTRO 页上下移动两行，核对选中行随原厂高亮变化；按左返回第 6 类（原厂分类切换），再进入核对仍为 7 类且原六类正常。
3. **Astro Mode ON**：选中 `Astro Mode`，按原厂编辑/确认手势切到 `ON`（若弹出选项列表，选 `ON` 后中央确认）。核对值显示 `ON`，记录按键效果与事件日志。按 MENU 退出菜单，等待 8–10 秒：
   - 日志应出现 `E25_UI_MODE_ARMED`（或相应派发/应用记录），随后在 LCD 上触发 `E25_UI_CAL_LCD1 → E25_UI_CAL_EVF → E25_UI_CAL_LCD2_OK`，再出现 `E25_UI_LCD_MED` 与 `E25_UI_APPLIED`，三处 UI 样本本地/邻接应为 `ff101080`。
   - 观察：实时取景/取景画面保持原色，EVF 保持原色；LCD 菜单 UI 为 MED 暖红（可重新打开 MENU 观察菜单 UI 颜色）。若出现 `E25_UI_*` 失败/未知 dirty 值，记录并停止该轮。
4. **重入保留与 OFF 恢复**：重开 MENU，重新进入 ASTRO（若菜单回到原厂分类，按步骤 1 进入），核对 `Astro Mode` 仍为 `ON`。选中该行切到 `OFF`，按 MENU 退出，等待 8–10 秒，核对日志 `E25_UI_OFF_VERIFIED`（或超时时的 `E25_TIMEOUT_OFF_RESULT=0`）、`E25_UI_STOCK_PAIR_OK` 与最终 UI 样本 `ffffffff`；观察 LCD UI、取景画面、EVF 均恢复原厂原色，原厂菜单可用。
5. **14-bit Bulb TEST**：重新进入 ASTRO，选中 `14-bit Bulb` 切到 `ON`，观察值变为 `ON`；退出 MENU 等待 5–8 秒并核对日志无真实曝光/拍摄副作用（后端只记录 `E25_COMMIT_NO_CHANGE` 或等价干跑回执；不接管曝光）。重入核对 `ON` 保留，再切回 `OFF`、退出重入核对 `OFF` 保留。该过程不得触发实际曝光、写卡或 B 门控制。
6. **保存与恢复观察**：切回原厂第 6 类或退出 MENU；核对日志无 `E25_STOP_*`、`E25_HOOK_CHANGED`、`E25_NATIVE_VERIFY_FAIL`、`E25_MENU_ERROR`、`E25_MENU_ICON_ERROR`；记录 `E25_NATIVE_SAVE_GUARD` / `E25_NATIVE_CLOSE_GUARD` > 0、`E25_NATIVE_MANAGER_PATCH=1`、`E25_NATIVE_PUBLISH >= 1`、`E25_NATIVE_ICON_RENDER/RESTORE > 0`、`E25_NATIVE_LABEL_RENDER/RESTORE > 0`、`E25_NATIVE_ICON_CUSTOM_CREATE >= 2`、`E25_NATIVE_ICON_CUSTOM_RELEASE >= 2`、`E25_NATIVE_ICON_CUSTOM_FAIL=0`，并观察原厂分类/页恢复与无异常重启。正常关机重开后确认原厂菜单、原厂图标/分类栏与颜色正常（RAM 状态清除）。
7. **到点收尾**：保持相机开机至约 150 秒，日志应出现 `E25_DEADLINE`、`E25_CLOSE_REQUESTED`；在退出 MENU/回取景后，应依次看到 `E25_BOTH_STOCK_SLOTS_VERIFIED`、`E25_NATIVE_CLOSE_SLOT_VERIFIED`、`E25_NATIVE_RESTORE_VERIFIED`、`E25_PASS_NATIVE_MENU_STOCK_RESTORED`。核对最终：
   - `E25_NATIVE_ROOT_STOCK=00000001`、`E25_NATIVE_MANAGER_STOCK=00000001`、`E25_NATIVE_SLOTS_STOCK=00000001`；
   - `E25_NATIVE_LABEL_MASK=00000000`、`E25_RESTORE_MASK=0000002f`；
   - `E25_NATIVE_ICON_RENDER`/`E25_NATIVE_ICON_RESTORE` > 0、`E25_NATIVE_ENTER`/`LEAVE`/`RENDER` > 0；
   - `E25_NATIVE_ICON_OPS != 00000000`、`E25_NATIVE_ICON_CUSTOM_SEEN=00000003`、`E25_NATIVE_ICON_CUSTOM_READY=00000000`、`E25_NATIVE_ICON_CUSTOM_FAILED=00000000`、`E25_NATIVE_ICON_CUSTOM_CREATE >= 00000002`、`E25_NATIVE_ICON_CUSTOM_RELEASE >= 00000002`、`E25_NATIVE_ICON_CUSTOM_FAIL=00000000`；最后动态 ID 应非零/非 `ffffffff` 且不为原厂星标 ID；
   - `E25_ERRORS`、`E25_ICON_ERROR`、`E25_ACTUAL`、`E25_BACKEND_ERROR`、`E25_FAILURE`、`E25_NATIVE_VERIFY_FAIL` 均为 0；`E25_REVISION == E25_APPLIED_REVISION`。
   若出现 `E25_PARTIAL`、`E25_PARTIAL_CUSTOM_ICON`、`E25_PARTIAL_PENDING_REVISION`、`E25_RESTORE_UNCONFIRMED_POWER_CYCLE`、`E25_STOP_ACTIVE_POWER_CYCLE` 或缺少终止标记，保留日志判未确认/部分通过/失败。

## 失败与保护规则

- 任一身份/映射/FNV/根/manager vtable/槽读回不符、发布核对失败、渲染缓存或标签/图标布局不符、恢复核对失败，程序立即停止交互并记录未确认；不继续盲按，不自动重开。自定义图标创建/填充失败不置菜单错误，自动回退原厂星标并由 `E25_NATIVE_ICON_CUSTOM_FAIL`/`E25_PARTIAL_CUSTOM_ICON` 标记；若出现图标失败，保留日志并停止把图标项判为通过。
- 所有写入仅在 RAM 与匿名页；不调用 Flash/Backup 写入，不持久化配置，不自动启用显示或 B 门功能，不发起网络连接。
- 若发生意外重启、菜单卡死或原厂功能异常：不要重试，正常关机（卡死时按既有断电恢复流程），重新开机核对原厂菜单与原色；保留 `e25.log` 和操作时间线。
- 本版原生行编辑物理按键、二级弹窗/说明文字、全屏子页隐藏与返回重绑、长时间重复进出以及保存路径所有旁路仍未实机证明，详见[原生可行性审查与实现记录](../research/a7m3-403/E25_NATIVE_MENU_REWORK.md)。自定义图标的格式 7/stride/动态资源生命周期/缩放和首帧可见性假设见[图标接入记录](../research/a7m3-403/E25_TELESCOPE_ICON.md)。

## 历史版本（私有页，已由本版替代）

第十轮私有页版（当前备份 `e25_preview_r10.elf`，SHA256 `a6df7d58d7c1b9f41c28311b7cb33460276a363dcfd12ebc5d5dc96e786d9150`，blob 3076 B）及更早轮次（`e25f.log`、`e25g.log-1`、`e25h.log` 等）记录保留在 `tests/e25_menu/`。旧版为四字段私有画布、Apply 行和右键切换，不是原生第七分类；本轮代码已移除该私有页实现。旧日志检查器 `tools/e25_log_check/check.py` 继续用于历史日志，不用于本版原生日志。
