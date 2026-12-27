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
