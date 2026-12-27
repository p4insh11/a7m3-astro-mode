# E0 — native extension menu, ILCE-7M3 4.03 (2026-12-27)

Goal: a minimal original Astro Mode tab, not a reproduction of upstream UI assets. Off / full LCD red / UI-only red, red intensity, EVF stock, later verified B-mode 14bit control. Use local A7R3 reference checkout 1709ae7 for architecture (native settings tree, widget-layout hook, process manager dispatch, strings, reversible lifecycle). Do not reuse its offsets or plugin binaries. Initially RAM-only prototype with no imaging controls, no Flash/config changes; persistent deployment separate. Keep feature-level experimental state distinct from a usable menu frontend.

## First offline mapping

Source is the user's verified 4.03 usr dump, viewUnified2.so SHA256 f561a1e5fa0d10d55727dd4a10ced97c9613b698a40b489ff9317634485e5129 and libObj.so 14280d24a3fef4e2c629dc15cd87d732e28cdcec4759c1fd195f14a10653f40e. Values below are ELF VAs, not device RAM addresses; Thumb pointers carry bit0=1. Extracted using llvm-nm -D -C, llvm-readelf -rW, llvm-objdump -d, local ELF section ranges and little-endian readback.

| Native anchor | M3 VA / Thumb pointer | Evidence |
|---|---|---|
| TextSprite::setString(unsigned int) | 0x005f5310 / 0x005f5311 | exported symbol, libObj |
| TextSprite::setString(char const*) | 0x005f54a8 / 0x005f54a9 | exported symbol, libObj |
| text ID GOT | 0x0126b4ec | R_ARM_JUMP_SLOT, same exported symbol |
| text C string GOT | 0x0126afe0 | R_ARM_JUMP_SLOT |
| GEN_Icon::setScalingFlag | 0x0012383e | exported libObj |
| GEN_Icon::setImageFilter | 0x00123a80 | exported libObj |
| ResourceManager::getImageSize | 0x005df8ec | exported libObj |
| PAS_MenuPopup::openMenuPopup | 0x00566358 / 0x00566359 | exported viewUnified2 |
| popup GOT | 0x008e3b4c | R_ARM_JUMP_SLOT |
| CmnViewProcessDataMgr ctor | 0x002f2738 | exported viewUnified2 |
| manager native vptr candidate | 0x0087f720 | ctor at 0x2f274a reads GOT 0x8e9dd4 (R_ARM_RELATIVE initialized 0x87f718), adds 8 and stores; RTTI references name 0x72e874 |
| PAS_MenuListTab vptr candidate | 0x008d5498 | RTTI at 0x8d5650 references name 0x790e0c; pointer at 0x8d5494 following zero top offset |

Manager singleton, menu root, layout/update slot, object member offsets, property keys, renderer resources and entry/injection lifecycle remain unverified. Compare actual M3 constructor/call sites; never infer root from naked count=6. Next E1 read-only: confirm im.elf maps include viewUnified2.so and libObj.so, then bounded native root/vtable identification offline and runtime validation before any target modifications. No new menu patch or hook yet.

## E1 static follow-up and combined device intake

Manager lazy singleton accessor 0x161950: GOT base 0x8e3834, slots 0x8ebd4c/0x8ec440 both R_ARM_RELATIVE initialized 0xa61c14 (guard)/0xa61c18 (instance). Calls __cxa_guard_acquire then CmnViewProcessDataMgr constructor at 0x161972, release, returns instance. Manager vptr expected base+0x87f720. PAS_MenuListTab vptr base+0x8d5498, vtable +0x1ac slot 0x8d5644 points Thumb 0x58308d, native code at 0x58308c calls several layout/update helpers; another caller at 0x58312c dispatches +0x1ac. M3 object member layout not yet established. The 4.03 list-popup correct candidate analogous upstream's hook is PAS_MenuListPopup openMenuPopup GOT 0x8e4d88 -> 0x54fefd, not PAS_MenuPopup 0x8e3b4c (different method).

Static 1319 matched constructor idioms (PC-relative register r8/r1, immediate count and ctor BLX) yield many six-child nodes, including likely per-profile top nodes (child counts pattern [shoot1 pages, shoot2 pages, network, playback, setup, my menu / ordering unverified]). Examples VA root candidates 0xa709a8/0xa63f90/0xa6c2c0/0xa6a480/0xa6bbB8/0xa6c5b8 with child arrays inside 0x8f2000..0x8fb000; no unique active root, no assumption of raw six-category count. Bounded E1 fixed windows: manager guard/vptr, manager vtable, menu tab vtable, popup and text GOT, menu node BSS 0xa63000..0xa71000, menu child arrays 0x8f2000..0x8fb000. Total 94856 bytes per snapshot. Verify text signatures at known manager ctor/accessor, layout function and libObj text setter, per-region maps, exact BSS boundary; read only. No dynamic pointer following or scanning arbitrary RAM. Service/menu/playback/final follow in one run, combined with verified U16 for actual SD photo color regression; cold boot option revalidates U13 via actual LCD→EVF→LCD. Offline analyzer ranks six-child candidates by class consistency, actual child parent links and changes across states; results are leads only. Both scripts syntax checked, no real run yet. See docs/A7M3_403_E1_U19_COMBINED_TEST.md.

E1 user-supplied textual log: actual viewUnified2 bias 0x150b6000, libObj 0x065d8000. All four signature checks and seven captured regions per state passed; SERVICE/MENU/PLAYBACK/FINAL each 94856 bytes, total 379424, E1_BATCH_END. U19 failed separately with STOP_APPLY/RESTORE_STOP_ID during EVF switch after playback; final E1 sample therefore not a proven stock display state. Await binary capture to decode root candidates. Do not repeat E1 intake purely due to U19 failure.

## E1 实机结果与 E2（2026-12-27）

E1 四帧捕获 379424 bytes；唯一随菜单选择变化的六分类根节点为 viewUnified2.so VA 0xa673dc（当次 runtime 0x15b1d3dc），parent=0、depth=1，6 个子节点的子项数为 14/9/3/4/7/6，父指针一致，+0x18 由 1 变 5。管理器 vptr、刷新槽、text GOT 四帧一致；list-popup GOT 可能仍为 lazy stub。CautionConfig.so 节点构造函数 VA 0x68338c、property ctor 0x6835a8，vtable+8 VA 0x918ec8 与当次 vptr 0x1645cec8 推得 base 0x15b44000，待实机地图验证。E2 缩小读取范围到 4656 bytes/状态，只读验证根、六子项、属性描述符和 native vtable；不修改菜单。

## E2 实机 PASS（2026-12-27）

四状态，每帧 4656 bytes，合计 18624，所有签名匹配；CautionConfig.so 基址实证 0x15b44000。SERVICE 时六子节点 parent=0/depth=0，MENU 时全部 parent=0x15b1d3dc/depth=2，根 depth=1/selected=5，PLAYBACK/FINAL 保持；因此确认初始化时机与活跃根。六个子分类分别有 14/9/3/4/7/6 子节点。四状态属性描述符页面完全一致，根属性 records 指针 0x15705d74 count=2；六子节点分别 0x157053b4/0x157053fc/0x15705444/0x1570548c/0x157054d4/0x1570551c count=6，相邻差 0x48 = 6*12；符合原厂 stride。下一步离线解析属性记录、初始化和刷新调用，不盲目新增节点；尚未写入菜单。U20 同批结束成功。

## E3 离线分析（2026-12-27）

E2 解析器 `tools/e1_menu_probe/analyze_e2.py` 已在四帧实机数据上运行通过；原厂属性确认为排序的 12 字节记录，根 2 条、分类各 6 条。分类记录 0x13 值为 0/0/3/1/2/4，0x1d..0x1f 为图标资源；字段语义仍需通过调用验证。CautionConfig 0x6835b2 的二分查询初始上界为 count，存在查询缺失键时读到边界外的可能；原型须考虑完整属性集合、哨兵及对象生命周期，不能直接照抄六分类属性。

原厂 PAS_MenuListTab 0x580b4c 的 own-list 注册、0x581f68 的 setParent 均循环七次，icon 起始 +0xb80、bar +0x1a60，stride 0x220。第七组物理对象已预留。0x581d40 循环根据实际 count 布局，两个坐标表 VA 0x790db4、0x790e34：六组 (x,y,w,h) 为 x=17/103/189/275/361/447、y=0、w=91、h=66；第七组为 (0,0,0,0)。所以直接将 root count 从 6 改为 7 不安全，也不保证显示。需先离线设计七组布局及核对关联背景资源的索引。0x58308c 是原厂布局更新槽；+0x1c8 count、+0x1cc..+0x1dc 计数/选择相关字段。第七组对象构造与实际 active instance 仍待实测。

原厂 process manager 0x2f2764 拒绝超过 0x269 的 ID，菜单项 proc ID 读取属性 0x0e（0x39a672），value ID 读取 0x10，fallback 0x0f（0x39a6c2）。扩展项不能盲用新 ID；初版只实现独立、可撤销的 Astro 页面和原厂路径完整回退（不改变任何拍摄参数），后续接入 Mode1/Mode2/亮度、14bit，各模块独立。当前不制作 live 写入补丁。

E3 以一次只读采集同时观察 MENU_A、MENU_B 和 native popup：已知根 + popup slot、实机 heap widget vptr 匹配候选的七组控件数据。仅普通命名堆，固定 VU 签名、映射、进程起始时间和读取边界 checks；无设备内存访问、无代码加载。若无匹配，只能说明本次范围未发现。脚本/解析器及测试手册已准备，尚未实机运行。详见 docs/A7M3_403_E3_WIDGET_TEST.md。

## E3 实机采集结束；E4 离线定位（2026-12-27）

E3_PARSE_OK 176 bytes，四个状态均完成；主堆 0x16000–0x3fe000，SCAN_END hits=0。四帧根十个 word 完全一致（count=6/depth=1/selected=5），popup GOT 恒为 lazy stub 0x1520d824。不能宣称 E3 已确认活跃 widget 或 popup；E2 根与 E3 实际导航未形成对应证据。

离线查到 PAS_MenuListTab 工厂 0x317c80 → 0x5822ac，分配 0x181b8（98744 bytes），Ctor vptr VA 0x8d5498；转换器注册工厂指针 0x317c81 at 0x8859cc。ViewSettingMenu 多处通过 ID 0xa056f604 取得 widget，随后 Check_PAS_MenuListTab；0x21f10e 调用 openLevel2Popup，0x583032 有条件进入 PAS_MenuListPopup::openMenuPopup。另一分支使用 PAS_MenuListCategorizedItem (0xdabd8bcb)。主堆没有匹配可能是对象未实例化或位于独立分配区域。

ViewSettingMenu ctor 0x213ec4 初始 vptr VA 0x87b600、+0x28 secondary 0x87b778（待实机验证）。CmnViewDisplayIfWrapper::getWidget 0x3ddbc0 → GOT 0x8ede54 → BSS 0xa8733c 内指针。libObj ViewBase::getWidget 0x12e4a8 读取 view +0x74 layouter ID、+0x80..0x94 六 group ID (sentinel 0x35cc4d2e)，下游 WidgetLayouter::getWidget 0x5bc42e；0x5bbe78 经 GOT 0x12740f4 → BSS 0x12f316c 内 registry 指针。0x5b86ce / 0x5b7ca4 两级 16 桶哈希：ID&15，节点 key+8,next+12，第二级 table at layouter+0x14。匹配 group 后 0x5b8102 调用 vptr+0x38，具体 getter 尚未确认。

E4 目标是一次采集固定 GOT/指针、已匹配 view 的 ID、registry buckets 以及有界的匹配 group 头和 getter 槽。仅普通匿名私有 RAM/命名堆或两个签名验证的 ELF 映射，拒绝设备映射，逐次范围与 epoch 检查；链长最多 8，时间预算。BusyBox cmp -l 解码器自检，若不支持则回退固定证据。不是内存注入或功能测试；E4 尚未实机运行。

## E4 实机采集与 E5 定向定位（2026-12-27）
E4_PARSE_OK 240 bytes，decoder=1、epoch=101，三状态 GOT 和注册表桶完全一致。Obj BSS pointer 0x078cb16c → registry 0x00100dd8；VU wrapper 指针 0x28e51f08 vptr 0x1592e328，离线 RTTI VA 0x878510 名称 ViewStlrec，故不是当前菜单视图。停止依赖 wrapper，不重跑 E4。

从 ViewSettingMenu vtable +0xd8 → init 0x21cfe4，0x21d072 调用 ViewBase::setLayoutManagementInformation，常量 Layouter ID 0xaadca2c7，converter factory VA 0x21417d。libObj 0x12e0ec 实证该 ID 写入 view+0x74。独立从 layout converter vtable +8/+0xc（分别返回 layouter/group ID）及 +0x8c（目标 widget→master ID 映射）得到：
- VU vptr VA 0x87af98：layouter 0xaadca2c7，group 0xdfdc8ddd，getter VA 0x20f3c1；
- VU vptr VA 0x87b1a8：layouter 同上，group 0xc4b7be6c，getter VA 0x20f509；
- 备选 VU vptr VA 0x88d440：layouter 0x5c239777，group 0xfd4809cb，getter VA 0x30a649。
三个 getter 对 widget ID 0xa056f604 返回 0x984516c0（no-master sentinel）。libObj LayoutProxy vptr 0x1247fa0 +0x38 = 0x5b7909 → proxy+0x1a8 underlying Layout，Layout vptr 0x1247ef8 +0x38 = 0x5b7409。后者读取 converter at +0x18 并调用 +0x8c，遇 sentinel 0x984516c0 时直接使用原 widget ID，在 layout+0x1c 的 16-bucket hash（0x5b6f40）匹配 key+8,next+12。命中 managed widget node+0x10 为实际 widget pointer（0x5b6618）。由此可在不执行任何相机内部函数的情况下进行有限的只读查找。

E5 使用上述静态 key，不依赖 E4 中的动态地址，验证函数签名、GOT、group/layouter/widget ID、映射与进程 epoch。只接受确切 Layout/Proxy、具体 converter vptr 与 getter 槽，widget vptr 必须为 VU+0x8d5498，且完整 0x181b8 对象须位于同一普通映射；仅采集计数、尾部、第七组在内的 icon/bar vptr。两级注册表与 widget hash 均最多 8 节点/链，时间截止 115 秒。尚未实机测试，任何不匹配均不产生写入候选。详见 docs/A7M3_403_E5_WIDGET_LOOKUP.md。

## E5 实机结果及 E6 修正（2026-12-27）

E5_PARSE_OK 328 bytes，epoch=101。真实菜单 layouter addr 0x28802230，ID 0xaadca2c7；group 0x1abfaa40，ID 0xdfdc8ddd，vptr 0x0781fef8 = libObj+0x1247ef8 (Layout)。converter 0x28144af0 vptr 0x15930f98=VU+0x87af98，+0x8c getter=0x152c53c1。outer widget table 16 桶仅 bucket 7 非空 (0x1abfe1a0)。其他备选组未创建。E5 没有找到 widget，原因不是搜索范围。

**修正 E5 的静态解读**：converter VA 0x20f3c0 首先比较 ID 0xa056f604，命中后 0x20f3c8 预取第二常量 0xd10c3927，并由 0x20f3ca 跳至 0x20f3d2 存储；所以实际 master ID 为 0xd10c3927（低 nibble=7），而非 0x984516c0。后者仅在请求 master 自身时返回。E5 仅非空桶与此吻合。libObj 0x5b748c 查 master ID，0x5b74a0 取 node+0x10，0x5b9dda 通过 master+0x14c 的内嵌 registry、+0x13c/+0x140 的两个 ID 调用同一个 0x5b8854 查找子 widget。LayoutMaster RTTI VA 0x12482b0（name 0xe90789），vptr 0x1248210，dtor 0x5b9be1/0x5b9c0d，析构时清理 +0x14c 表，独立支持该布局。此前 E5 把两个返回分支混淆，已更正，不使用 E5 的 WIDGET_ABSENT 推论。

E6 只走实际存在的 layouter/group/outer converter → master → 子 layouter/group → 精确目标 ID。目标 vptr、完整对象范围、链路和 epoch 均检查；未知子 converter 只记录 getter 指针，不执行；若直接找到精确子 ID 且 vptr 正确才采样第七组控件。READ 模式可先在 service mode 直接采集以省去切换操作；BATCH 仅为 layout 尚未打开时的备选。脚本语法、本地固件签名校对通过，尚未实机验证。参见 docs/A7M3_403_E6_NESTED_WIDGET_TEST.md。

## E6 READ 实机结果（2026-12-27）

E6_PARSE_OK 148 bytes，PRECHECK_OK epoch=101 decoder=1；registry 0x00100dd8，layouter 0x28802230，ID 0xaadca2c7 均与 E5 一致，但其 16 个 group 桶全部为零。E6 停在 GROUP_ABSENT，尚未触及 master 查找，不是 master 或第七控件不匹配。对比 E5 在普通 MENU 模式存在 0xdfdc8ddd，支持菜单布局按页面生命周期生成/释放的解释；service mode 下直接采集不能替代普通 MENU 定时采集。下一轮复用原 E6 BATCH，保持菜单开启直至 90 秒，不新增脚本、补丁或测试状态；保留 READ 结果为 e6_service.log/raw。未获得新的可写候选。

## E6 BATCH 实机结果与 E7（2026-12-27）
E6_PARSE_OK 372 bytes，epoch=101，group 0xdfdc8ddd 命中，LayoutMaster ID 0xd10c3927、vptr 0x07820210=Obj+0x1248210 匹配；master +0x13c/+0x140 为 0x5c239777/0x7f3ae7ef；子注册表 bucket 7 实际命中 layouter node 0x270ad310，key 同 0x5c239777。脚本在捕获 nested_layouter 后、重新读取 key 时耗尽 55 秒预算，随后误导性 NESTED_LAYOUTER_ABSENT + LOOKUP_TIME_LIMIT；不能判定子布局不存在。用户前 15 秒误触 EVF，实际捕获已命中，不需为此重测。
离线核对：VU 0x347ba8 工厂检查 0x5c239777/0x7f3ae7ef，分支 0x347c90 → ctor 0x347a28；vptr 0x896260 对应 +8/+0xc getters 0x30a115/0x30a359，返回前述两 key。+0x8c=0x30a371，函数 0x30a370 无条件写返回值 0x984516c0（no-master），内层直接查 widget ID 合理，但仍需实际命中。E7 校验内层类型，合并节点读取并将正常菜单采样预算延长至 155 秒，保持既有映射、epoch 与签名防护，优先采集第七组实例。只读，无 RAM/Flash 写入。见 docs/A7M3_403_E7_NESTED_WIDGET_TEST.md。

## E7 实机结果：活跃菜单标签定位成功，采集部分完成（2026-12-27）

E7_PARSE_OK 684 bytes，epoch=101；完整 registry → Layout → LayoutMaster → nested layouter/group → Converter → widget 精确 ID 0xa056f604 全部命中。内层 Converter vptr 0x1594c260、getter 0x153c0371 均符合 E7 静态推导。PAS_MenuListTab 活跃地址 0x111f6008、vptr 0x1598b498 = VU+0x8d5498，+0x1c8=6，+0x181ac=0x15b1d3dc = E2 活跃根（同次启动）。+0x1cc=14，+0x1d0=6；其余字段语义待分析。实际前五对 icon/bar vptr 全为 0x077f67f0 (=Obj+0x121e7f0)。日志停止于 sh: 4294901760: out of range；未出现 WIDGET_MATCH_READONLY/E7_TARGET_FOUND 或 LOOKUP_TIME_LIMIT。4294901760=0xffff0000；符合 32-bit ash test 遍历到高端映射时的整数范围报错，不能确定是否由目标映射变化触发，不能判为第六/七组不存在。最终身份复核尚未完成，动态地址不得跨会话复用。未做任何目标写入。已足以定位活跃菜单数据结构，下一步先离线原型设计，不重复 E7。

原厂构造补充证据：PAS_MenuListTab ctor VA 0x5822ac 在 0x582310–0x582316 将 this+0x628 交给子构造 0x580cda。子构造 0x580cfe–0x580d14 从 +0x558 开始循环 GEN_Icon ctor 共七次（初值 6，先构造，再 subs/blo），0x580d16–0x580d2e 从 +0x1438 同样七次；转回主对象即 +0xb80、+0x1a60，stride 0x220，独立于当前分类数。0x581f68–0x581f90 明确为这两组全部七个调用 setParent。静态确认第七 slot 有原厂对象构造和注册逻辑；E7 本身没有采到第七槽实际 vptr，不夸大为实机第七标签功能完成。

本地证据 SHA256：e7.log (1695 bytes) 3baa44bff15a4d99a1cc0a25b6c71f83db33afdac9c45110acfc5e2cc6f177d0；e7.raw (684 bytes) 8106a7fe2d57846fd7aa2ef8c3b88cfcb41965c54be5b9961b6aacf1e4b1c90d。

## E8 合并采集与布局预设计（2026-12-27）
原厂 0x582660 通过 root vtable 读 count 并更新 widget 字段；0x58169c 读取 widget+0x1c8，0x581d40 循环以其为界。两组 rect 表 0x790db4/0x790e34，第七槽均为零；候选第七 rect 为 (533,0,91,66)，延续现有 86px 步长，右边 624，处于 640px 逻辑范围。0x581d8a 背景资源以分类数索引 0x790b28 的表，index6=0x020cc146，index7=0x0205cb44，其实际图像及适配尚不明；不能直接增 count。菜单根、资源、输入导航、新页面、挂钩生命周期需一并设计。测试版优先只读显示入口/静态信息，不接入拍摄参数。
E8 在 E7 动态识别后用一次连续 7076-byte 区域取得七组 vptr，保存 root/child array 双重核验及末次 count，跳过高端映射防止 ash 范围溢出。原厂签名检查、布局几何候选与合成解析器测试通过；未在相机上运行。见 docs/A7M3_403_E8_MENU_FINAL_READ.md。

## E8 完整实机 PASS；E9 离线原型（2026-12-27）

E8_PARSE_OK 7828，WIDGET_MATCH_READONLY、E8_TARGET_FOUND、E8_END 全部出现；七对 icon/bar 的实际 vptr 均为 0x077f67f0，root 与 E2 一致、始末 count=6。E7/E8 共同证明原厂七组控件实例存在，不代表第七标签已显示。E8 基础结构采集结束，不再重复。
原始证据本地保存：e8.log SHA256 9f01b6d779e47454cc1a89fca913516a01ed04a44bf8fc85b98f1bb0fce959b6；e8.raw SHA256 dfe87902cace8c9683386ed047ad1d80f9b0416bbee39545f29b0b563831f2d9。

### E9 原厂生命周期和 loader ABI
- CautionConfig.so 0x68338c constructor 初始化 vptr、children(+4)、count(+8)、property(+0xc)，并不保证其余字段完成初始化。0x68324e setSubNodes 更新子数组及 count 后走原厂 virtual +0xe0；0x6830aa init 会遍历并赋予 parent(+0x10)、depth(+0x14)、state(+0x24) 与选择字段，遇到已归属其他 parent 的节点时存在克隆路径。新分支必须具有独立对象/属性/子数组及完整生命周期；不把原厂已有 branch 挪到新类别。仍需识别 +0xe0 实现及析构/缓存失效行为。
- viewUnified2 manager 0x2f2764 拒绝 ID > 0x269；初版不能把原生 process ID 当扩展 ID。菜单本身的选择值只在自有状态模型使用。
- 从用户 4.03 nf7 只读提取 libdl/libc 等，M3 现场版本为 glibc 2.11.2。libc 的 ARM SVC offset 0x24f78 和上游相同；libdl 的 Thumb symbol values 为 dlopen=0xbb1、dlerror=0xded、dlclose=0xc09。上游 R3 deploy 中 dlopen=0xbc9、dlerror=0xe05，不能照搬。Thumb 位保留。尚未验证相机内动态加载器或线程上下文，禁止使用未经适配的 R3 注入器。
- 原厂第七槽坐标与资源索引仍需核对实际 renderer 路径；UI 异步刷新、对象重建时的所有权、退出回滚均未验证。E9 不发布 live 代码，不进行远程内存写入。

### 原创菜单状态核心
tools/e9_menu_core：纯状态模型，Night display（Off/Mode1/Mode2）、Red intensity（Medium/High；剔除 25%）、14-bit BULB（Off/On），未完成的测光/滤波拒绝选择。默认原厂显示、中档、BULB14 Off；模型中的枚举非原厂 ID，不执行实际功能。主机单元测试 PASS（合法选择、拒绝越界、未完成项、复位），另成功交叉编译独立 ELF32 ARM Thumb soft-float shared object；SysV hash、无 DT_NEEDED 和未解析外部符号、五个 R_ARM_RELATIVE relocation，无 constructor。仅离线 ABI 样品，未通过相机加载或功能验证，不能部署。

下一次实机操作合并为真正的菜单原型验收，先做到进入/退出/切换六个原厂标签不受影响，第七标签及新页面静态显示和恢复；之后再绑定已验证功能，避免一次写入多个未经实机联合验证的路径。当前不需要再取日志或执行 E9 样品。

E9 追加确认（ELF relocation + Thumb 反汇编）：native vtable +0xe0 的 0x918fa8 重定位到 `CmnViewSettingNode::updateSettingNode` 0x683037，调用 vtable+0xf8（0x918fc0 → init 0x6830ab），参数 0,0,1；不是单纯刷新界面，而是重新初始化树。D2 destructor 0x6832a8 循环所有 count 个子节点调用其 vtable+4（deleting destructor），随后逐个清空数组并调用 operator delete[]；D0 0x6832f4 再释放节点自身。因此不能让原厂析构持有借用原厂子节点的临时数组，更不能把静态数组交给该析构。新节点独立所有权、原 root 原数组恢复和 detached 子树释放顺序必须先解决，且不得在有活跃菜单引用时卸载。

## E10 — 原厂 manager ABI、独立动态加载与事务核心（2026-12-27）

从 4.03 E1 实机 vtable、原厂 wrapper Thumb 反汇编以及 CmnViewProcessDataElementNormal 导出符号/重定位三方对照，下列 manager 接口确认，不再仅靠上游同偏移猜测。数值是 ELF VA 或 vptr-relative offset，不是可直接写入的 runtime 地址。

| manager slot | Thumb VA | child slot | child function |
|---|---:|---:|---|
| +0x0c | 0x2f2a2b | +0x14 | getValue(int&) |
| +0x24 | 0x2f28e9 | +0x38 | isGrayedOut() |
| +0x2c | 0x2f28d1 | +0x40 | isValueGrayedOut(int) |
| +0x34 | 0x2f28a1 | +0x48 | isDisable() |
| +0x38 | 0x2f2889 | +0x4c | isValueDisable(int) |
| +0x44 | 0x2f2845 | +0x58 | setValue(int) |
| +0x54 | 0x2f27cd | +0x68 | execProc() |

Child class vptr VA 0x8a2e90; ELF vtable starts 0x8a2e88. Original dispatch preserves native ID limit <=0x269. Actual synthetic ID uniqueness, invocation path and threads still need verification. Do not publish a partial manager hook.

ViewSettingMenu native vptr+0xd8 resolves VA 0x21cfe5: it initializes internal members, calls setLayoutManagementInformation with layouter ID 0xaadca2c7, then acquires manager at 0x161950, stores at this+0x150. This is an initialization path, not proof of an every-open UI owner callback. Native PAS_MenuListTab 0x582660 calls root virtual slots +0x10 (getCountSelectable), +0x28 (getSelectedItem), +0x30 (getSRNumSelectedItem) and reads selected child; therefore incrementing root count alone cannot substitute for updating native per-node selection/initialization and layout. E10 does not patch these slots.

Independent tree_model uses a seven-entry private model array, checks uniqueness, preserves six original entries, refuses publish on mismatch and refuses rollback while selected extension index is live, and tests 100 cycles. It does not represent Sony C++ object ownership, does not publish to camera memory, and assumes exclusive UI-thread ownership. No device-bound function calls. Native publication/destruction still need verified owner-thread boundary and a safe binding lifetime; do not cast model structs to original C++ structs.

E10 isolated loader uses the original 4.03 rootfs link target /lib/ld-linux.so.3, only libdl.so.2/libc.so.6, GLIBC_2.4 versions, SysV symbol hash, ELF32 ARM soft-float with Thumb functions. Old loader compatibility of generated LLD ELF not yet confirmed on camera. On Mac, actual local dynamic loading, symbol resolution, 3 open/close cycles, and ASan/UBSan model test PASS. ARM build/ELF inspection PASS. No remote attach, no im.elf memory access, no hardware or Flash operations. Package tests/e10_menu_runtime, manual docs/A7M3_403_E10_LOADER_TEST.md. First camera test only validates this ABI and model; a visible seventh tab is not yet implemented. Keep previous mode/BULB tests separate; no camera captures are required for E10.

### E10 实机失败及定位（2026-12-27）
用户执行 E10_RUN 后 Sony exception monitor 输出 USR 模式 pc=0、lr=0x0425b7f4、ip=0x0425b7f8、stack return=0x0424b589，并断开服务会话；疑似监控触发重启，未获得 uptime / e10.log 复核。不要重复执行旧 E10。

本地 ELF 交叉定位唯一一致：load bias 0x04243000（r9=0x0424b559 对应 tree_selftest VA 0x8559，r10=0x0424b3e9 对应 astro_value 0x83e9，fp=0x0424b395 对应 astro_defaults 0x8395）。stack return 对应 0x8589，恰为 tree_selftest 首次 BLX tree_prepare@plt (0x8584 -> 0x8710) 之后；ip 对应首个 JUMP_SLOT 0x187f8，lr 对应 GOT resolver slot 0x187f4，pc=0。证据表明已进入自有 SO 函数，崩在内部 PLT 解析跳转，非 im.elf 菜单树、相机显示或 RAW 修改。具体为何旧 loader 在 RTLD_NOW 下进入 PLT0 且 resolver 为零仍需验证，不能宣称所有 glibc 动态调用有问题。

构建改为 -Bsymbolic-functions / -z now，直接 Thumb BL 到内部 tree_prepare/publish/rollback，重定位审核仅剩 5 个 R_ARM_RELATIVE，无 JUMP_SLOT、无 PLT/JMPREL。修订测试样品只存本地 work/a7m3-403/e10b；尚未实机验证，不建议在确认相机正常前再次执行。旧 E10 产物保留作故障分析，不覆盖。

E10B 已完成独立命名的测试包、分阶段输出、主机 sanitizer 回归（三轮全部 PASS）、ARM ELF 静态检查（只有 5 个 RELATIVE relocation）。tests/e10b_menu_runtime，手册 docs/A7M3_403_E10B_LOADER_TEST.md。尚未实机运行，旧 E10 保留为失败记录。

### E10B 实机通过 / E11 原厂节点隔离验证
E10B 实机完整日志：三轮 loader/model/close PASS，进程 exit=0，epoch 101→101，uptime 220.05→220.10。旧 E10 停用。
原厂 CmnViewSettingNode 为 40 字节，选择序号从 1 开始，根 +0x18 为选择序号，+0x20 为子节点序号，+0x1c 为可选序号，+0x24 为状态。构造仅赋值 vptr/子数组/数量/属性指针，随后由 initSettingNode 调整父指针与深度、选择状态。析构递归调用子节点 deleting destructor，随后释放子指针数组，必须采用匹配的 C++ new/new[]。属性记录步长 12，descriptor 8；属性查找上界含 count，因此为私有测试列表显式预留 sentinel。E11 使用原厂 CautionConfig.so 方法，仅在单独进程内构造全新私有七节点根及子页/叶，绝不把 E1/E2 中的原厂活跃节点拿去删除或修改。运行前校验固件文件长度与 FNV-1a32，并校验动态解析符号相对偏移。三个非标准导入由私有零 ID 及遇调用即退出的 stub 补齐。没有原厂 UI 绑定、真实菜单资源或功能回调；全局库构造/运行兼容性需要实机验证。E11 不调用 dlclose，明确销毁私有树后 _exit，避免处理原厂静态树的全局析构。产物 tests/e11_native_tree；手册 docs/A7M3_403_E11_NATIVE_TREE_TEST.md。Mac 交叉编译、ELF 审核通过，未在 ARM 实机上执行。

### E11 实机保护退出 / E11B 修订
E11 原厂文件身份检查通过；dlopen 尚未返回即触发预设 E11_STOP_UNEXPECTED_BACKUP，进程 exit=1，uptime 742.14→743.02，未执行任何私有节点测试。不是原厂节点构造失败的证据。旧 E11 不再执行。
完整 Thumb 反汇编自 0x67b680 到 0x7c0080，原厂 CautionConfig.so 共 913 处 Backup_Read@plt 调用。912 个 derived _getSubNode 调用后，762 个 CBNZ 和 150 个 CMP r0,0 / BNE 直接跳往函数栈恢复及 POP PC，原厂失败时不读出参；剩余 0x67b870 的 CautionConfig 构造不检查返回值，明确排除。libObj.so 的 Bkup_Read 0x15b2cc 调用 Backup_read 并通过 0x15ac48 映射负错误值表 (3,2,0,1)，故选用 1 作为独立测试的非零错误返回，不伪造设置内容、不写出参。E11B 仅在本进程 dlopen 期间允许经生成器核查的 912 个返回地址，校验 dladdr 文件路径/基址、调用上限，dlopen 返回即关闭许可；其他外部依赖仍 fail-closed。E11B 只测试私有基类节点，不能证明原厂真实菜单的 derived node 功能完整。静态审计、交叉编译与 shell 语法检查通过；ARM 实机待测试。包 tests/e11b_native_tree，手册 docs/A7M3_403_E11B_NATIVE_TREE_TEST.md。

### E11B 实机 PASS（2026-12-27）
E11B 原厂节点三轮全部通过：CTOR、TREE_7_NATIVE、PROPERTIES、SELECT_1_7_6_7、NATIVE_DESTROY。PROCESS_EXIT=0，epoch 101→101，uptime 1123.57→1136.64（13.07s）。私有初始化失败模拟计数 0x389=905，均经调用点保护，不是真实 Backup 访问。证据 tests/e11b_native_tree/e11b.log。不能把独立私有基类树的成功直接视作原厂活跃 derived 树的可替换证明。

### E12 受控子进程调用和上下文恢复
已生成单次测试包 tests/e12_child_loader 与操作手册 docs/A7M3_403_E12_CHILD_LOADER_TEST.md。独立进程 fork 自有子进程并 TRACEME/SIGSTOP，读取 GPR/VFP；使用专用栈及 ARM 返回门，将 Thumb 函数返回值保存到 r4 后正常 SIGSTOP；测试已通过 E10B 的 SO 三轮 dlopen/dlsym/tree_selftest/dlclose，恢复并比对 GPR/VFP，再 DETACH 并确认子进程正常退出。无 ATTACH，无外部 PID，无任意地址写入，无设备内存或持久化。ARM ELF 交叉编译与静态检查通过，待实机执行。真实 im.elf 多线程锁与安全调用边界仍是独立问题，不能以 E12 成功替代。下一阶段仅考虑 UI 原生回调上下文内的可逆绑定，不直接替换活跃根或调用未经验证的 derived 节点析构。

### E12 实机 PASS（2026-12-27）
E12_OWN_CHILD_STOPPED、GPR_VFP_SAVED、THUMB_ARM_RETURN_OK，三轮 CHILD_DLOPEN_MODEL_DLCLOSE_OK，CONTEXT_RESTORED、PASS_OWN_CHILD_ONLY、PROCESS_EXIT=0、RUN_END；uptime 1657.67→1657.74，epoch 101→101。证据 tests/e12_child_loader/e12.log。独立 ARM/Thumb 调用和恢复机制不再单独重复测试。

### E13 原生回调边界（首次真实菜单 RAM 挂钩）
选择不在任意暂停的主进程线程内执行 dlopen：只用三个有界 syscall (mmap2/cacheflush/mprotect) 分配和准备 8 KiB RAM，每次核对 SVC 入口/退出边界并恢复 GPR/VFP，代码 RX、数据 RW。仅发布一个经 E8 实机及固件签名核对的 PAS_MenuListTab vtable 槽，回调匹配 self/root/第七 icon/bar vptr/root count 后，采集实际 TID、原始参数和字段，使用有界 LDREX/STREX 恢复原槽，再无条件 tail-dispatch 原厂代码；不修改原厂菜单树，保留页至重启避免在途执行竞争。60 秒超时显式恢复，状态文件阻止同一启动周期重复测试。与 E12 不同，这一步确实会修改主进程 RAM 的一个槽；尚未实机验证，不能承诺零风险。原厂 slot 发布使用对齐 4 字节写入并复读，不主张全进程暂停。包 tests/e13_callback、手册 docs/A7M3_403_E13_CALLBACK_TEST.md。交叉编译、符号/地址及静态反汇编验证完成，无 ARM 模拟器。待用户一次菜单操作验证。

### E13 实机 PASS（2026-12-27）
E13_PASS_CALLBACK_STOCK_RESTORED、E13_STOCK_SLOT_VERIFIED、SELF_RESTORE_STATUS=1；epoch=101，self=0x1377c008，TID=0x18e，根 count=6，selected=1，第七 icon/bar vptr=0x077f67f0。证据 tests/e13_callback/e13.log（SHA256 10bb8aa4649967a1014f4829cc11429e427a156c6e91e16c3192c532b5345f01）。尚未增加标签。

### E14 第七图标视觉预览
在真实回调内复用已验证的独立原厂基类节点 count/index 方法，临时构造私有影子根与空第七节点（共享原厂只读属性，不调用析构或 init、不发布）。原厂根与 widget count 始终为六；通过实际 GEN_Icon vtable +0x104（已核对 libObj relocation → setImage 0x123861）及原厂 placement 0x58186b 显示第七 icon，候选 rect (533,0,91,66)。原生回调定时恢复原图标资源、隐藏第七槽，恢复 slot；外部超时只确认 slot，不能保证画面恢复。不同 widget 实例停止，不复用旧对象地址。独立 ARM blob 无文本 relocation，交叉编译通过。仍是视觉预览、不可导航，未实机测试。手册 docs/A7M3_403_E14_PREVIEW_TEST.md，包 tests/e14_preview。

### E14 实机 PASS（2026-12-27）
E14_PASS_SHADOW7_PREVIEW_RESTORED；hits=55，error=0，shadow count=7，root_before=root_after=0x15b1d3dc，widget_count=6，icon ID=0x020cc117，bar ID=0xffffffff，restored=1，icon_restore_verified=1。用户确认左右移动及非全屏子菜单一直可见，进入全屏子菜单（如显示屏亮度）时消失。符合原生菜单分类栏生命周期；不代表第七节点可选，也不证明所有全屏退出恢复路径。证据 tests/e14_preview/e14.log，本轮不再重复。

### E15 导航入口离线核对
0x582660 原厂更新例程不是仅取顶层计数：从 widget+0x181ac 读 root，连续三层调用 vtable +0x10 / +0x28 / +0x30 读取 count、选中节点及序号，遇任一失败/空节点直接返回 0x58279a，随后才写入 widget count/选择缓存（0x582746–0x582794）。0x582a20 也对当前分类和页调用 vtable+0x24 读取节点，再迭代当前页下的行。0x58290a updateHighlightedIndex(int) 只写 self+0x1e0 = index-1，不能充当顶层导航入口。因此 E14 的空第七节点不能直接接入活跃 root。E15 需独立构造 category→page→row 的完整可选层级、有效资源与独立属性，并审计输入处理、缓存刷新及退出所有权。不得只增加 count 或复用原厂子树作为最终扩展节点。下一实机测试目标为完整进入/返回第七分类的静态页面；暂未产出可执行 E15 包。

### E15 合并验证包（2026-12-27）
E2 复核第六分类 0x1d/0x1e/0x1f 资源 0x020cc117/0x020cc12f/0x020cc100；E14 用户目视确认第一项是星形，因此适合作临时天文标记，但最终需与原厂 My Menu 区分。VA 0x8f3134 紧邻六元素 root child array，属于其他符号 relocation (cmnViewSettingNodeRootPhaseDetectionAFArea)，不能原地追加指针。0x5827ea 是四方向输入位置计算候选，原厂调用 0x582660 刷新后组装分类/页/行状态，并通过 0x58244e 等处理位置；不可仅写高亮缓存。0x39a672 通过属性 0x0e 取原厂 process ID，0x39a696 将 ID 转发给 manager getValue。因此扩展行不得复用真实原厂设置 ID。
E15 在原厂回调中以栈上完全独立 7 分类、1 页、5 行原生节点演练 8 轮 native selectByIndex/count/getSelectedItem/getSubItemByIndex，验证星形资源属性；无真实 root 或 widget 数据写入。同步记录最多 32 次真实缓存变化，最多各分类一次只读选中页与最多六行属性，外部读取限制到已验证 VU/CC data/ro 区域，不沿 heap/MMIO 映射。临时回调 slot 自动恢复；无法命中恢复回调才外部恢复 slot，不改变其他内存。E15 不是第七入口实际发布；本轮目标同时解除三层选择 ABI 与真实属性布局两类不确定性，避免再单独采集。ARM 编译与独立 blob 重定位审核通过，尚未运行相机。手册 docs/A7M3_403_E15_NAVIGATION_TEST.md；包 tests/e15_navigation。

### E15 实机 PASS / E16 离线设计（2026-12-27）
E15 实际日志 SHA256 e547fe6103edaaa351907fff15e10aeb7a8745c9f8fcb7dc46c203b8dce5087b（tests/e15_navigation/e15.log）。epoch=101, hits=188, error=0, stage=5, cycles=8, samples=32, tab_mask=0x3f, restored=1。E15_PASS_PRIVATE_NAV_STOCK_RESTORED。五个原厂类别取得当前页（count=6, selected=1），页属性 key 0/6 为资源类型、0xb=1 为整数、1d/1e/1f=0。五次 ROW_SAMPLE_SKIPPED，第六分类 PAGE_SAMPLE_SKIPPED，具体失败条件未在日志分离，不能推断真实行的地址或父子关系已得到验证。原厂回调 slot 已恢复。无须重复此轮。

离线补充（4.03，ELF VA）：
- 0x5824b4 / 0x582508 的分类递减/递增路径通过 0x58169c 查询 widget 当前数量并动态回绕；0x582528 的翻页路径可在末尾跨分类。从这三处看，不存在直接把六作为循环上界的硬编码；整个菜单仍须审计。
- 0x58308c 依次调用缓存刷新 0x582660、0x5818ec、0x581c48、0x581afc、0x5820bc、图标渲染 0x582c90、行渲染 0x582a20、0x582f30，不能用写入高亮缓存替代完整更新。
- 行渲染 0x582a20 根据属性 0（标题）及 0xb（整数显示类型）处理；类型 2 读取选中子项标题，类型 4 调用 widget+0x181b0 的回调，类型 0 均不经过上述两个路径；仍需核查其余路径以及标签显示。最多六个可见行槽由 0x582918 处理。
- manager 0x2f2764 对 process ID 作 unsigned <=0x269 检查，0xffffffff 返回空，不会映射为真实拍摄设置；这不是对所有 UI 回调的安全证明。0x682c74 可选状态以非零为真；0x682d0a 对 3..6 为灰色状态，其中 5/6 对应更强的禁用状态。实际输入可选择行为仍需独立验证。
- 上游 R3 参考使用独立七指针数组与生命周期恢复；M3 原厂六指针数组紧随其他重定位项，不能原地追加。M3 原厂根为静态 C++ 对象且注册了全局析构，原厂 deleting destructor 会递归销毁子节点并 delete[] 数组。禁止将借用原厂子树的匿名页或临时指针数组交给它。

E16 的下一个验收应将静态七分类、进入独立页面、五行渲染、左右回绕、全屏子菜单往返、退出恢复合并为一次；该轮不绑定真实拍摄设置。当前尚无经所有权审计的实机 E16 包。优先完成原厂 root 与活动 widget 的绑定/解绑及关机路径审计，不把角色不同的原厂对象强制转为 E15 栈上私有节点，不用 E15 的通过推断真实发布已安全。

### E16 所有权审计与单次只读预检（2026-12-27）

- PAS_MenuListTab 0x5813e8 析构清空 widget+0x181ac 根引用及缓存，不释放根对象；0x5828c8 绑定借用的根并调用 0x582660 刷新。
- 实际 ViewSettingMenu 在 0x21d082 取得根，0x21d088 保存至 view+0x184；0x216fda、0x21707a、0x21fbf2 使用这一根调用控件 binder。
- 0x5827ea 只计算位置；0x21dc1c 调用它，0x21db40 经 view+0x184 提交分类选择，随后选择页和行。仅替换 widget root 不足以实现真实导航。
- 0x216ea8 同样读取 view root 及三层选中节点；0x216f88 / 0x217034 涉及独立 My Menu 视图分支，不能直接假定第七分类自动等同正常分类。
- E16 passive probe 只读核查 4.03 文件指纹、进程身份、原厂六分类根、唯一 ViewSettingMenu 候选、实际页与最多六个行节点；分别报告 row 缺失原因，不调用目标进程内部函数，不写进程或 Flash，不读取设备映射。仅记录结构标量，不保存原始页。最多读取 384 MiB 驻留普通匿名页，若不支持 pagemap 或身份不符立即停止。

本地编译通过，实机未验证。操作手册 docs/A7M3_403_E16_OWNER_PROBE.md，测试包 tests/e16_owner_probe。此轮是实际七分类发布之前的必要只读预检，不重复 E15 私有导航实验。

### E16 实机通过 / E17 生命周期预检（2026-12-27）

E16_RC=0，OWNER_COUNT=1，PAGES_SCANNED=0x22a5，ViewSettingMenu mode=1, category=1,page=1,root=0x15b1d3dc,current_node=0。真实第一页六行全部命中（ROW_MATCH_COUNT=6）；vptr 出现三种，含 CC 基类同址和两种派生类。原厂行实际 key 0/2/6 为资源，0xb=2 为显示类型，0xc 为行为类型（0 或 3），0xe 为真实原厂设置 ID，0x20 为整数。无需重复 E16。日志位于 tests/e16_owner_probe/e16.log，SHA256 248a25c02031fb8acf04d979c1fcb3678f28cc27a7ce4edb13b38f216507abb4。

关键新增证据：0x21e374 菜单清理例程在 0x21e3a6 加载 view+0x134，若大于零则 0x21e3b4 写入一字节参数、0x21e3b8 调用 BackupManager::Bkup_Write；此处无 <=6 上界。仅恢复 widget/root 指针不能避免把编号 7 持久化。0x2182ca 和 0x2183ac 根据分类属性 0x13 分别判断 1 和 2，0x215f04 根据同一属性分类（不是纯粹依据索引）。21db40 提交后会执行 21d4f0 的行状态更新、21b064 分类相关逻辑；后者也存在条件性 Bkup_Write，不能把未知扩展设置 ID 直接转发给原厂 manager。

下一版设计优先隔离 Astro 菜单的虚拟导航/设置状态：普通六分类的 root、选择和备份值维持原厂；扩展页面使用自己的五行状态，不将 7 作为持久分类编号。不在真实七分类发布前猜测原厂析构、备份和输入路由。E17 合并查验全部类别属性及四种生命周期转换（全屏子菜单、返回、退出、重开）。不写入目标进程、不执行原厂内部函数，仅记录验证过的对象标量；初次与重开各定位一次，中间重新校验同一候选。测试包 tests/e17_lifecycle，手册 docs/A7M3_403_E17_LIFECYCLE.md；本地交叉编译通过，实机待验证。

### E17 实机与 E18 决策（2026-12-27）

E17_END_READ_ONLY / E17_RC=0；旧 owner 0x26ed1cd0 在 stage3 消失，stage4 唯一新 owner 0x28802130，ROOT_SELECTED 保持 5。六类 key 0x13 为 0,0,3,1,2,4；不是简单连续类别编号。stage1、2 cache 相同，不能用它们证明全屏子菜单状态。禁止跨退出保存对象指针，不写入原厂第七分类编号。
E18 静态定位 popup 六行 +0x9298、步长 0x10a8，标题 +0x7a8、值 +0xb18；GEN_Label::setTextDirect 与 setText 已定位。真实上层方向事件 2/3/4/5 分别映射下/上/右/左，再由原厂提交；确认/取消仍未绑定。E18 只测试真实文本控件及资源恢复，原厂行功能不变、禁止 OK，独立导航模型离线验证。下一阶段需要在独立天文状态下消费输入并恢复 stock 视图，不发布裸七节点根。

### E18 实机与 E19 决策
E18 17 次命中；六标题 mask=63；视觉短暂出现自定义文字后原厂文字恢复。旧保护 phase4 未识别具体守卫，恢复 slot 核实、逐项恢复未核实，根未写。E19 单个新槽全事件透传记录：上层 vptr+0xf8 指向 0x21fd8f，2/3/4/5 已静态解析方向，确认/退出仍须实机事件关联。避免盲目消费 OK；一次采齐菜单重开和亮度子页返回。

### E19 实机与 E20
96 事件、54 去重记录、零溢出，原厂槽恢复。事件序列 68/69/70/71：5→6→1，随后左回6，证实原厂六分类回绕。事件2/3方向行导航已见，10 为设置路径，1 为弹层、104 为提案（后两者本轮未出现）；事件15后出现新owner的事件0。E20 仅对第六分类第一页、分类栏右键触发独立5行模型，原厂右键回绕用第一页控件作为画布；2/3移动私有选中标记、1/10/104仅改私有值，左恢复并返回原厂类别。未知事件先退出预览。两槽分别在 E18/E19 实机证明，组合与 getWidget 新调用尚待测试。

### E20 实机与 E21
E20_PASS_PRIVATE_MENU_RESTORED：进入/退出各3次，11次渲染，方向键上1/下7，访问前三行，六标题资源与两原厂槽恢复，错误0。确认候选全0，测试值未改，不能断言中央键事件。E21 直接复用已通过右键事件4修改本地值，5退出，采集所有 active 事件；额外把预留第七星标按 0x020cc12f 显示，恢复 ID 与零坐标；实际 native root/选择条保持6类。下一阶段先将菜单提交请求和实机功能 worker 隔离，并复核 Mode2 本次启动动态对象身份。
