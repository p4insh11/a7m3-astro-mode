# M3 4.03 原生 ASTRO 第七分类 · 可行性与原生原型实现记录

## 单槽试验退役与标签替代评估

5700 B 短测日志确认 CLOSE_STAGE/PREP=3、正常结束、核心三项恢复且旧控件未确认。单槽试验失败，未收到 e25text.log，不能确认冻结原因或标题是否曾绘制。多槽及单槽试验均缺成功实机证据，回调/渲染链写标签当前不作为可交付路径。已移除入口、合成 ID 注入与 GOT 写入逻辑，旧参数在预检前退出。

按优先级：一，沿用原厂占位标题，按行位置做以后功能验收，风险最低。二，复用固定原厂字符串资源 ID，只在安装前改复制节点；4.03 的 string_english.uxc 可见 Off/On 字面，精确标题 Astro Mode/14-bit Bulb 在 ASCII 和两种 UTF-16 扫描均未找到。该扫描不足以建立资源 ID 或排除其他编码/容器；先需解出有效 ID 和语言对应关系。三，动态资源只有在原厂创建和销毁线程/安全边界获证后考虑，当前无已验证的一次性字符串注册路径。四，不采用宿主远程调用标签 setter；菜单前没有经校验的控件寿命，关闭后控件可能已销毁，而且 R3 上游有跨线程访问原厂 UI 状态导致冻结的记录。

B/C 当前不能照预案执行。关闭 stage 3 且 DEFER_WIDGET 时，循环在 m.seq 提交判据前退出，因而 manager 内值暂存不等于后端提交。当前同一开机也有状态文件阻止重新安装。后续应先设计原厂关闭后的有界提交/回执、OFF 恢复与重入证据，再测试第一行 Mode 2 MED 以及第二行 B 门干跑。

新版 SHA256 `511e9e7a4a1c0ee350823c562a343c70dff6c832e817fe39144b6cb5bade1aa8`，115548 B，blob 3484 B，辅助代码 872 B，无 TEXTREL 或 RELCOUNT，两复制段无动态重定位。两次构建一致，C 13 组、Python 68 项通过。旧版备份 `tests/e25_menu/e25_preview_retired_text_trial_6ee10676.elf`。未连接相机。


## 文字关闭门控复审

busy/closed 合并为原子状态。关闭在修改根与 manager 前置 closed 并检查 busy；晚到合成 ID 使用原厂模板，已有试验调用若尚未完成则取消关闭。调用返回只清 busy，保留 closed。宿主在拆除前复核 closed、已交还及当前槽。原先合法 lazy 可保持原样或解析到 10dcc5 同一真身，原先已解析则只接受真身，任何未知值拒绝。安装回滚也核对该集合。

新版 SHA256 `6ee106762b8cfac9f87a4e3120bc79c19c02b528ea5de456d27e6582dc4cd490`，117384 B，blob 3856 B，辅助代码 884 B，无 TEXTREL 或 RELCOUNT，两段无动态重定位。两次构建一致，C 14 组、Python 67 项通过。旧版备份 `tests/e25_menu/e25_preview_pre_textgate_7853a7da.elf`。未连接相机。


## 关闭基线通过与单槽标题试验

6142 B 的 f6cb2d50 实机日志确认 ASTRO 进入/离开各 1、渲染 4、选中星标读回 020cc12f 共 4 次、CLOSE_STAGE/PREP=3、核心三项恢复且无错误。旧控件恢复未确认属实。短测另一场仍冻结且无日志，无法确认是否为同步星标恢复；新版短测统一先归还根/manager、推迟旧控件恢复，核心完成单独记账。

三槽方案的直接调用关系为 4.03 Label::setText 在 10dd02 经 PLT 进入整数 TextSprite，而 setTextDirect 在 10d27a 经 PLT 进入字符串 TextSprite。无法证明现场形成递归闭环；本轮只在显式 --text-trial 接 VU 8e5ae8，两个 libObj GOT 均原样。仅两个复制行的标题属性换为试验 ID，保留 OFF/ON 的原厂选项资源，因此完整值显示仍待确认。普通 ID 直达原厂真身，试验 ID 采用不自旋的原子尝试锁，重入/并发时走原厂模板 ID。验证私有可写映射与原指针，安装门控内写入并读回。关闭时先归还根/manager，随后归还文字 GOT 并读回，再调用原厂关闭。无法验证交接时不报告成功。该机制没有实机安全保证，默认模式不启用。

新版 SHA256 `7853a7dad6debc0132fb7a996bf6d47bf1ad000b440087a1e15f63913a771400`，117060 B，blob 3740 B，辅助代码 884 B，无 TEXTREL 或 RELCOUNT，两段无动态重定位。两次构建一致，C 13 组、Python 67 项通过。备份 `tests/e25_menu/e25_preview_stageA_placeholder_f6cb2d50.elf`。未连接相机。


## a65087a0 回归隔离

对照 /tmp/a7m3-gh-sync 的 e9b2ca0（通过短测）、1bbb6b2（关闭阶段与推迟控件）、566bb11（关闭诊断与 manager 归还）、1b529e4（选中星标）和 1ac3594（默认交接/GOT/取消与等待）。文字钩只在默认启用，不能解释短测冻结。4.03 Label::setText 真身从 10dd02 经 PLT 调用 TextSprite::setString(uint)，因此普通 ID 的 Label 转发仍会进入已钩的 Sprite 入口。可证实交叉进入，但 Sprite 真身本身调用资源查询和内部 setter，未证实闭环递归。合成 ID 又走 direct setter；缺失实机栈，先整体移除三个入口写入与合成属性，使用原厂占位文字。

首次第七槽可见前后，实际改动还包括安装门控和星标 helper 读 1d4 选资源。初始/越界缓存原本也返回常态资源；只有游标 7 选择另一 ID。短测现固定使用与通过件相同的常态资源且完全不读该游标用于图标选择。默认模式保留选中态。manager 提前交还限于诊断/默认，标准短测 flags=0；DEFER 也限于诊断/默认。event15/关闭阶段等待只可能在关闭相关时影响路径，不能据此解释未按键的首次显示冻结。保留此前通过复审的拆除门控。无冻结日志，根因仍未锁定，也不能用主机结果保证实机不卡。

新版 SHA256 `f6cb2d500dd678d4877356925b7e64cd9c8279370020729b09f4c8c221c23837`，115340 B，blob 3468 B，辅助代码 872 B，无 TEXTREL 或 RELCOUNT，两段无动态重定位。两次构建一致，C 13 组与 Python 66 项通过。旧版备份 `tests/e25_menu/e25_preview_smoke_freeze_a65087a0.elf`。先做新版普通短测，仍冻结则保留已通过的 8b25b8e9 为对照；短测通过后另一次冷启动仅测默认查看与直退，不改值。未连接相机。


## MENU 事件与关闭回调的交接门控

根已发布时，事件 15 保留 MENU_OPEN 并把空闲或上次返回阶段标为 5。重新发布时关闭阶段归零，避免复用上一轮的阶段 3。宿主等待及拆除前都检查同一边界：阶段 1/2/4/5 拒绝，根仍发布时只接受已返回阶段；默认文本模式还要求根与 manager 的所有权标记均清除。阶段 0 的受控清理仍须根已归还，默认模式也须 manager 已归还。新增 C 回归覆盖 event 15 后 stage 0 的误判、pending、原厂调用中、返回后仍持有资源和正常清理。

新版 SHA256 `a65087a05ce8ba44b9c2072585f3f3d866945f00ad83ad05c4e20bbfaea42af8`，117420 B，blob 3620 B，辅助代码 904 B，无 TEXTREL 或 RELCOUNT，两处复制代码无动态重定位。两次构建一致，C 13 组和 Python 66 项通过。旧版备份 `tests/e25_menu/e25_preview_pre_close_boundary_a58ef410.elf`。未连接相机。


## 关闭取消复审

失败交接优先保留 MENU_OPEN 与控件身份再取消原厂关闭；宿主在轮询、等待和最终写回前检查 stage 4，任何一个边界检测到取消均停止，保留可能被活动控件引用的根、manager、GOT 和槽。输出 E25_STOP_CLOSE_CANCELLED_POWER_CYCLE。此为失败隔离，不证明恢复。文本 GOT 原厂调用链仍可能在渲染期调用 setter；普通短测不装文本 GOT，默认模式待复审再实机。

新版 SHA256 `a58ef410f6f1a684e8fe84ddccba4d7c61e02e9fc21f5506e444c5c0d3012040`，117400 B，blob 3564 B，辅助代码 904 B，无 TEXTREL 或 RELCOUNT，两段复制代码无动态重定位。两次构建一致，C 12 组及 Python 66 项通过。旧版备份 `tests/e25_menu/e25_preview_pre_cancel_guard_83a19de9.elf`。未连接相机。


## 默认关闭交接与 4.03 文本入口

归档 4933 B 实测日志显示，原厂关闭前归还根与 manager 后，CLOSE_PREP=3、CLOSE_STAGE=3，三项核心恢复均为 1。仅移除标签写入的场次仍冻结。证据支持组合交接，不能区分两个对象哪一个单独致因。默认模式在关闭前交还并读回，失去所有权时取消交接中的原厂关闭。返回后恢复槽。旧控件仍明确未确认，本轮结束后不保证重新入菜单继续设置。

4.03 运行时重定位：VU 8e5ae8 → GEN_Label::setText，libObj 126d1fc → 同一函数，126b4ec → TextSprite::setString(uint)。原入口 10dcc5/5f5311，直接字符串入口 10d26b/5f54a9。使用 PT_LOAD 虚址；提取件数据段文件位置比运行偏移低 8000。安装前对照真身与各槽初始 PLT 值，原样保存，写入后及回滚/退出读回。全部槽安装完毕才释放回调门控。仅默认模式改写本轮复制节点的标题与选项属性，精确映射四个合成 ID；其他 ID 走原厂真身。短测和诊断模式不装文本钩。原厂引擎是否在所有标题、值和弹窗路径上命中这三个入口需实机验证。

新版 SHA256 `83a19de97dd031462b22ff8cdb7d8e009a9d21bd06e804ce6678ee342f1e4520`，117272 B，blob 3544 B，辅助代码 904 B，无 TEXTREL 或 RELCOUNT，两段无动态重定位。两次构建一致，C 12 组与 Python 65 项通过。保留 68bd9114… 备份。未连接相机。


## 第七槽选中星标

4.03 VU 静态记录（例如 0x6431b8 起）相邻属性 0x1d/0x1e 对应 020cc117/020cc12f，与 E2 原厂第六类复核相符。历史 E21 用过 020cc12f 做第七槽预览。现有证据支持在这两个原厂资源间切换；白色/高亮观感仍需实机确认，4.04 参考的单独前景并不证明 4.03 第七槽必须采用同样资源。setImage 的布尔标志同为 1，前景及底框不写。

沿用发布后根游标与控件分类缓存相等检查。控件缓存 +1d4 为 7 时使用选中资源，其余分类使用常态资源；只在读回成功后记录 E25_ICON_SELECTED 及 E25_ICON_LAST_RENDERED_ID。退出仍使用写前捕获的单份原厂快照，恢复并核对资源、标志、几何和模式。

星标构建 SHA256 `68bd911412f2a20f062efbe8c1dbf95d30f0c0592b4b6bfd5864c376abf597ce`，115160 B，blob 3336 B，辅助代码 892 B，无 TEXTREL 及 RELCOUNT，复制段无动态重定位。两次构建一致，C 12 组、Python 64 项通过。先用已复审的备份 `tests/e25_menu/e25_preview_close_diag_4c8b2eff.elf` 完成关闭诊断，避免改变试验变量。未连接相机。


## manager 归还状态交接复审

--close-stock 在原厂 vptr 读回后清除 MGR_PATCHED，再发布 CLOSE_PREP=3。宿主若在两次读取之间遇到切换，仅在实际为 4.03 原厂 vptr、且新鲜状态同时证明为本轮该诊断、控件延后、根已归还时接受交接。最终诊断仍要求原厂关闭返回、root/manager/槽实际复核、两个拥有标志都清除，以及无运行错误。控件保持未确认。

对照 R3/M3 上游踩坑：宿主仅做目标读写和低层安装调用，不从后台工作线程直接调用 UI 方法。星标的 setImage/place 仍在 PAS +1ac 原厂更新后的回调，普通关闭的星标恢复也在关闭回调内；尚无线程身份观测，不能推断它们线程安全。manager 原厂转发在调用者当前线程执行，普通 proc 不取 phase，但不能由此认定所有保存路径都进替身或不存在间接重入。节点由安装器构造，复用原厂属性记录并改动扩展 ID；与全部原厂属性/遍历语义尚无等价证明。回调仍会在受限边界交换根指针及计数，恢复前验证拥有权。保持前景及底框由原厂管理，不凭 R3 或 4.04 资源号覆盖；未加析构、合成键、活实例扫描、周期重挂或动态卸载。运行偏移依据 4.03 虚址和重定位核验。

新版 SHA256 `4c8b2eff9d76af70e519a5310adf4a788b6f9a800534c35c2f799f7fc40ffced`，114920 B，blob 3336 B，辅助代码 856 B，无 TEXTREL 或 RELCOUNT，复制段无动态重定位。两次构建一致，C 12 组、Python 64 项通过。旧版备份 `tests/e25_menu/e25_preview_pre_manager_handoff_6b28690e.elf`。未连接相机。


## ASTRO 关闭二分与标签回调停用

26ff8c2e… 实机在进入第七页之前可正常退出，进入后直退冻结。未收到该轮关闭日志，故阶段 1、2、3 均不能从现场确认。4.03 反汇编确认 21e374 调 217ffc；后者依次调用 217dfa、217e22、217e5a，从 view+184 取根，经虚槽 +2c 取选择并经 +28 下探子节点。随后 217ef0 调 view vtable+160 写字段，关闭函数另调用 21cb50 和 Bkup_Write。这给出了原厂关闭可能遍历自建 ASTRO 节点的直接证据，但没有直接证实 manager 的替身槽或某处循环卡住。

forchen86/A7M3-Extension-Menu（GPLv3，基于 Kevin2651486613/a7r3-ram-extension-menu）的 m3_menu.c:396 明确记录回调内改标签存在重入卡死。E25 旧版 render 直接执行 setTextDirect/setText，属于应排除的路径。它也是关闭前置已跳过恢复后仍可能留下的风险，因 render/缓存回调可以在用户关闭链之前发生。此版移除全部这类 setter 调用，保留原厂占位文字与标签未验收状态。4.03 VU 8e5ae8 的确是 GEN_Label::setText 的 JUMP_SLOT；本轮不增加 GOT 钩子，以免在定位期间引入新变量。现有根/子项发现是有界检查，无活实例全段扫描。星标仍在与参考同一个 PAS update 槽的原函数之后调用 place/setImage，单次 phase 仍在，原厂调用内阻塞无法抢占。

--close-no-labels 仅移除直接标签 setter，且直退时保留既有原厂关闭视图；--close-stock 在此基础上，于原厂调用前先按本轮所有权恢复根与 manager。两模式均阻断扩展 set 和后端，约 35 秒到期，旧控件未确认。关闭窗口观测替身 manager 原厂与扩展分支计数，计数不证明原厂调用返回；defer 只跳过自定义 render 逻辑，外层仍调用原厂 render。常态五秒心跳只在 phase 空闲时写；看门狗介入后每约五秒记关闭等待阶段，最终有界退出。若症状仍在，阶段与 PREP 值用于区分前置交接、原厂调用及 return。

新版 SHA256 `6b28690e9a1ad642608ad2d3f699efc8d788af07f0fdc6b132541ac8cf76df7a`，114840 B，blob 3324 B，辅助代码 856 B，无 TEXTREL，两复制段无动态重定位；两次构建一致，C 12 组及 Python 63 项通过。旧版备份 `tests/e25_menu/e25_preview_close_return_freeze_26ff8c2e.elf`。未连接相机。


## ASTRO 直退冻结隔离

旧 8b25b8e9 的短测没有进入 ASTRO，没有标签恢复负担。阶段 A 已能进 ASTRO 并上下导航，但从 ASTRO 直接按 MENU 冻结，无当次日志。区别是是否渲染过 ASTRO，与模式参数本身不能画等号。事件 15 先护栏，关闭前另执行护栏。4.03 原厂 21e374 先调用 217ffc/217ef0/21cb50，然后在 21e3b8 调 Bkup_Write；既有 hook 原在此流程之前持 phase 调原厂 Label::setText 和图标 setter。该同步 UI 恢复是最可疑差异，但原厂保存和回调间接重入仍可能阻塞。manager 的 stock 转发取固定原厂表，扩展项只有 set 使用一次非阻塞 phase 获取，未见直接递归。参考项目的周期重挂也没有提供这条 4.03 关闭路径的恢复证明。

新诊断版在标签快照未清时，关闭前仅执行保存护栏和状态交接，不执行标签、星标或根恢复。原厂关闭返回后，宿主才按原所有权门控恢复根、manager 和回调槽。旧控件不再解引用，快照保留为未确认，退出码 2。阶段值 1/2/3 区分前置、原厂关闭和已返回，宿主看门狗识别停在关闭前置或原厂调用的情况；冻结中的原厂调用不可抢占。星标短测路径保持原有清理。此构建优先验证直退能否返回，阶段 B/C 暂停。

新版 SHA256 `26ff8c2ed15e98dcba078b5056da907c34f5b9c37ecb725d9e036dbc715c1c3d`，114872 B，blob 3680 B，辅助页代码 856 B，无 TEXTREL，两段无动态重定位。两次构建一致，C 12 组、Python 62 项通过。旧版备份 `tests/e25_menu/e25_preview_astro_close_freeze_8b25b8e9.elf`。未连接相机。


## 短测前景回读失败与星标隔离

a1e40f07 短测未冻结。日志 stage 0x31 指向第七前景控件 w+2720，预期 0205c6bd，实际 ffffffff，标志 1。签名和 vptr 检查已通过，前一个星标控件的设置与读回也已通过，但旧计数要求整组成功，故肉眼见星标而 ICON_RENDER 为零。ASTRO 专用 ENTER/RENDER 为零符合此场未进入 ASTRO。该次没有 E25_DEADLINE，ICON_ERROR 紧接 CLOSE_REQUESTED，可确定是错误触发清理，星标随回滚消失。

4.03 的 123861 是 GEN_Icon::setImage(unsigned,bool)，第三参数直接写 +0x207。函数会写 +0x210 后调用原厂路径，条件成立还调用虚槽 +0x154。0205c6bd 的小端字在 4.03 VU 提取件中可见，因此不能断言该 ID 在版本中不存在；这也不足以确认该 ID 在此控件和时序下有效。旧日志无法分辨是该原厂调用链还是运行时状态覆盖了 ID。4.04 参考没有此处的逐字段回读证据。

新版只定位和设置 w+1840 原厂星标，前景和底框完全交回原厂。ICON_RENDER 只计星标的成功核对；仍按原所有权和完整快照核验星标恢复。新增 CLOSE_RUN_ERROR 帮助区分错误清理和正常结束。先重跑短测，确认星标持续可见直到退出或到点清理，并核对 SMOKE_STOCK_RESTORED。再考虑进入 ASTRO 页查看两行。

新版 SHA256 `8b25b8e9809ce9ce3076aab9fb8b574afb7f78fff008e40f5964abbafe0bf382`，114456 B，blob 3620 B，辅助代码 856 B，无 TEXTREL，两段复制代码无动态重定位。两次构建一致，C 12 组和 Python 61 项通过。旧版备份 `tests/e25_menu/e25_preview_foreground_fail_a1e40f07.elf`。未连接相机。


## 顶栏短测回归隔离

机主报告 ddca1492… 一进 MENU 冻结。留存的 2048 B 日志在进 MENU 前取回，因此无法判断现场是否已发现根、安装或进入首个回调。与可正常退出的 0cfc6148… 比较，实际控件行为差异有两处：普通页新增顶栏门控，且 placement 从原本两次先执行移到各自 SetImage 后。SetImage 会调用控件虚函数，顺序变化可能让回调遇到不同的控件几何/模式状态。顶栏门控本身是读取和短路，没有新增等待；诊断只记录失败字段，宿主才输出。此版同时回退两处控件行为差异，保留分阶段诊断、RUN_ERROR 分离及严格短测判据。

根就绪可能与原厂菜单首次打开同一窗口，且原厂 UI 时序不受 host ptrace 安装同步保护。双读根快照只证明字段短时一致，无法证明 UI 空闲。尚无可信的跨线程空闲信号，随意延时也不能建立同步保证。本次保持原时序，增加写槽前 `E25_INSTALL_HOOKS_BEGIN`，可结合 mmap 和已安装日志区分阶段。需要保留故障发生后的实际日志才能进一步定位。下一轮先做短测，不进入 ASTRO 或改值。

新版 SHA256 `a1e40f0775ce0a6d9f084d0d8ebe4d26cc98545c47ae53df68a3a69794652067`，114632 B，blob 3620 B，辅助代码 976 B，无 TEXTREL，两复制段无动态重定位。两次构建一致，C 12 组、Python 61 项通过。旧版备份 `tests/e25_menu/e25_preview_topbar_freeze_ddca1492.elf`。本次未连接相机。


## 原厂星标首次短测与顶栏时序

只读发现已通过。原厂星标短测确认顶栏可见，约十秒未冻结，根、manager、槽均恢复。单次通过是正面信号，无法区分撤除动态图片、回调单次锁与其他因素，也不能排除周期冻结。旧日志的两个 phase 进入/退出是累计计数，无法辨别具体是哪类回调。ASTRO 专用 RENDER 为零，因为未进入 ASTRO 页。发布证实前后渲染至少发生一次。

旧版第一次在原厂选项行也执行三控件图标处理。整个处理返回失败，才有 ICON_ERROR=1 和 ICON_RENDER=0；先前已执行的控件可能已有可见变化。原厂渲染本身也可能在切换顶栏显示星标。快照与退出恢复均通过，旧日志无具体失败控件，不足以判定是 vptr 或资源/标志回读，几何读回只在恢复阶段。本版在原厂分类等待已有顶栏判定成立才做定位；ASTRO 页仍更新。应用资源后再定位并核对。新增失败码：0x10+模式为入口签名，0x20+4×模式+控件索引为控件签名，0x30/0x40+索引为显示/恢复资源回读，0x50/0x54+索引为恢复几何/模式，控件索引 0/1/2 对应星标/前景/底框。短测保留严格恢复条件。

RESTORE_MASK=0x20 是仅恢复图标组，符合未进入 ASTRO 且未改标签的短测。RESTORED=0 是显示后端恢复次数，符合未执行后端。旧 BACKEND_ERROR=1 实际复用了宿主错误；新版短测分别记录 RUN_ERROR 与为零的 BACKEND_ERROR。先重跑短测，在普通页按上查看顶栏并退出；拿到 SMOKE_STOCK_RESTORED 后再考虑进入 ASTRO 页观察两行。

新版 SHA256 `ddca149266047525f52a74db09941c49a9d097c0505e7b4f1bc50b61ce8db969`，114648 B，blob 3636 B，辅助代码 1004 B，无 TEXTREL，两段无动态重定位。两次构建一致，C 12 组、Python 61 项通过。旧版备份 `tests/e25_menu/e25_preview_pre_topbar_0cfc6148.elf`。本次未连接相机。


## 原厂控件几何恢复复审

4.03 VU+58186a 的布局 helper 调 Icon vtable +20/+2c 设置位置与尺寸，并调用 Widget::setMode。已核对 libObj getter：Widget::getLocalPos 经内嵌 Element+0x30 的 getLocalPos 返回 Element+0x1c，坐标在 Widget+0x4c/0x50；getWidth/getHeight 读取 Widget+0x88/0x8c；getMode 读取 Widget+0x21。分别核对设置入口 +20→5e24ed、+2c→123ae3、+18→5e255d。现对星标、前景和底框捕获资源、标志、原始浮点几何字和 WidgetMode，按身份门控经原厂 setter 恢复并逐项读回。无需假定原厂几何为零；若任一已识别字段不符，保留未确认快照且不置完整恢复位。实机合成结果仍待验证。

新版 SHA256 `0cfc614829c1961773598f7779328d5636c9b75e7202c627c0866260b3a11d4a`，114184 B，blob 3624/4096 B，辅助代码 920 B，无 TEXTREL，两处复制段无动态重定位。两次构建一致，C 12 组和 Python 60 项通过。旧版备份 `tests/e25_menu/e25_preview_pre_geometry_f446a95e.elf`。未连接相机。


## 原厂星标与缩减载荷

机主的 --discover 已核验通过。借鉴 forchen86/A7M3-Extension-Menu（GPLv3，基于 Kevin2651486613/a7r3-ram-extension-menu）的真机方案。4.03 确认 PAS render 槽 8d5644 → 58308d，libObj 的 SetImage GOT 为 126c454，符号真身 123861；126c4ac 在 4.03 是 MprIf 的不同函数。使用控件 vptr 和槽签名核验直接调用 123861。星标 self+1840 → 020cc117，前景 self+2720 → 0205c6bd，底框 self+960 → 020cc146。三个控件的资源、标志在原厂渲染前捕获，退出时按既有所有权门控恢复并读回。

0x790db4 与 0x790e34 的前六项与两表第七项全零已核验。为避免全局 COW 页清理依赖宿主存活，取两表算出 533,0,91,66，经原厂 render 后对两个实例控件执行 place，退出时恢复零矩形。维持真实 count=7 核对，避免强写缓存掩盖原厂重建；未照搬 COW 或 osal 周期重挂。首帧仍须实机验证。三个 setImage 仅在资源或标志不符时调用，place 和原厂文字调用仍在回调内，静态审查无法排除周期重绘或原厂调用阻塞。保留单次 phase、三秒看门狗、重建检测及安全退出。宿主每五秒记录完成回调计数。

设备 ELF 移除动态 ImageData、位图锁和纹理载荷，四页共 16384 B。原始美术资产作为历史材料保留。新 ELF SHA256 `f446a95e71717093689bf2fdb3e1c89ecd4aceb71b846e359ab2cd7ca66468d3`，113832 B，blob 3620/4096 B，辅助代码 632 B，无 TEXTREL，两处复制段无动态重定位。两次构建一致，C 12 组、Python 59 项通过。旧版备份 `tests/e25_menu/e25_preview_pre_stock_6f68d6ef.elf`。未连接相机。


## 短测判据与空闲约十秒冻结

机主补充，完成发布后停在菜单不操作，约十秒仍会冻结。因此用户按键、设置提交和暖色后端不是冻结的必要条件。优先比对原厂周期重绘、根重建和控件更新。E25 的十秒 heartbeat 仅在宿主读取并记录状态，不执行回调或修改目标，时间相近不足以认定因果。旧版渲染持锁跨度包含原厂更新及动态资源调用。降载版移除了动态资源和锁自旋，但原厂 render、布局和文本调用仍在回调路径，若阻塞，宿主只能请求清理。现有根检查在渲染返回后识别重建并转入退出。4.04 的 128 次消息检查无法换算成 4.03 的固定十秒，也无法在目标线程已阻塞时可靠重挂。本轮保留检测和按所有权退出，避免自动接管原厂新树。

短测成功必须有无错误的宿主与回调、已发布、图标渲染与恢复计数、清空的旧图标快照和实际恢复位。宿主超时即使最终清理成功，也只报告资源已恢复而短测未通过。初始 attach 等待失败现在显式检查 detach 返回值并记录未确认。改过寄存器后的 readback 仍不可省略；极端 hold 可能令目标停在 tracer 控制下，仍有需重启的风险。

本版 SHA256 `6f68d6eff59b4eecabdd7fce52747accf25971da3e57a11b7d695af094701365`，140564 B，blob 3984 B，辅助代码 760 B，无 TEXTREL，复制段无动态重定位，两次构建一致。C 13 组、Python 63 项通过。备份 `tests/e25_menu/e25_preview_watchdog_497d04f2.elf`。未连接相机。


## 发布后冻结审查与降载

机主确认真正冻结的场次已显示第七类，有时可先改 Astro Mode ON。2048 B 的日志属于另一场未冻结且未显示图标的运行，停在首次未初始化根的输出末尾，不能用于定位冻结指令，也没有冻结场次的日志。

1. 优先排查发布后的回调。旧 phase 锁争用时循环最多 200000 次，而且从 render_pre 持有到原厂 render 与 render_post 完成。若原厂过程间接触发 hook，旧版会长时间自旋。动态 ImageData 只在每态首次使用时创建，但 createImage、位图锁定与像素复制都在持锁回调内，原厂锁行为未经实机确认。新版 phase 获取只尝试一次，忙时走原厂分支，暂停回调内动态资源工作，保留原厂星标。原厂 render/布局/文字调用仍可能阻塞，未发现已证实的递归调用链。
2. manager 的自定义 proc 路径处理 RAM 值，转发取原厂表槽而非当前替身槽，未见直接自调用。并发或间接重入仍无法用静态材料排除。原厂渲染返回后检查根与缓存，每帧验证不等于每帧发布，清理的主机等待不在回调内。快速 ON 还可能进入独立的显示后端路径，故短测跳过后端。
3. ptrace 在真实冻结场次已完成初始安装，优先级低于发布后的回调。未改寄存器的 attach 等待失败尝试 detach 并退出当前安装。修改后等待失败进入有限恢复重试，只有读回寄存器和 VFP 一致才正常 detach。极端失败仍保留 hold，此路径 SIGSTOP 的是安装器自身，但 tracer 仍存活可能使目标继续停住。强行 detach 未验证寄存器同样可能破坏目标，现有手段无法保证极端故障自动恢复。
4. wait_root 每约 250 ms 做有界只读快照，不会安装钩子。根首次 r[5..9] 为零可表示尚未就绪。根发现与安装在真实冻结场次已通过。

宿主对同一 phase 持续约三秒发出 `E25_WD_PHASE_TIMEOUT` 和计数，进入受控清理。回调进入/退出计数与首个采样日志可辅助定位；不能抢占卡在原厂函数里的线程，也不会强制解锁或删除正在使用的槽。先 `--discover`，复审后才用约 20 秒且无显示后端提交的 `--menu-smoke`。

SHA256 `497d04f2fb56d4122b86e1bd8ccd491b235c832e3fab43869138b4daf8f44bb6`，140452 B，blob 3984/4096 B，辅助代码 760 B，无 TEXTREL、复制段无动态重定位。两次构建一致，C 13 组、Python 61 项通过。旧版备份为 `tests/e25_menu/e25_preview_pre_watchdog_d9979eb0.elf`。本次未连接相机。


## 两帧纹理载荷实测修订

旧 `e729d79a…` 实测通过原厂槽和 manager 核对、根发现、坐标表检查及 mmap。停在 `E25_STOP_ICON_PAYLOAD`，尚未挂菜单。ELF 纹理范围是两帧共 25344 B，旧安装器误按单帧 12672 B 比较。

新版使用总纹理字节数。页 4–10 共 28672 B，copy_verify 完整写入和读回 25344 B，map_ready 核对整个纹理映射，运行时按每帧 12672 B 偏移。blob 与辅助代码的边界、参数对齐和精确 56 B 预留、Thumb 辅助入口偏移均在远程 mmap 前校验。新增测试直接检查链接产物符号。

新版 SHA256 `d9979eb03ad9d0bdb9d3b201597a65487e35ef83e5ca261c90c1c1bbd8f4da4b`，139964 B，blob 4044 B，辅助代码 760 B，无 TEXTREL，两段无动态重定位。两次构建完全一致，C 13 组、Python 59 项通过。旧版备份为 `tests/e25_menu/e25_preview_icon_payload_fail_e729d79a.elf`。本次修订未连接相机。


## 换代关闭清理复审修订

进入换代状态后，已验证的 view 事件仍执行保存护栏，跳过基于旧 widget 的顶栏读取。仅通过身份校验的关闭回调可作为换代清理边界，新 view 可触发本轮根恢复与宿主 manager/槽回收。宿主等待关闭确认，即使事件已清除 MENU_OPEN 也不会提前把换代收尾视为完成。旧 widget 的未确认状态保留，关闭路径不访问该控件。没有可信关闭回调时仍按超时未确认处理。根恢复函数移到现有独立 RX 辅助页以留出 blob 预算，所有权校验和读回保持一致。

新版 SHA256 `e729d79a5baf7214ba9383c5689d9e8cd53e5685630451f8bcb20ac6834f9a92`，139816 B，blob 4044/4096 B，余 52 B，辅助代码 760 B。两次构建逐字节一致，无 TEXTREL，两段代码范围内无动态重定位。C 13 组、Python 58 项通过。旧构建备份至 `tests/e25_menu/e25_preview_owner_gate_01380c00.elf`。未连接相机。


## 子表与控件所有权复审修订

发布回调在 manager 和根写入前核对现行六个子指针是否与快照逐项相同，再检查每个节点的原厂 vptr 和 backlink。指针不同时不解引用未知节点。失败记 `E25_DISC_CHILD_CHANGED` 并拒绝发布。此回调检查和之前的进程映射复核分别覆盖安装后的表变化和安装前的读写边界。

控件或视图换代时保留原 widget、label mask 和图标快照，设粘滞错误并停止更新。关闭路径不解引用已经失去所有权的 widget。根和槽仍按本轮所有权门控清理，旧控件恢复明确标记 `E25_WIDGET_RESTORE_UNCONFIRMED`，未获得清理回调时保留原超时退出。未验证旧对象生命周期。

本版 SHA256 `01380c00fe14e7489e05b661b6d989557d8a4f4afebe2d3bec89362c6ce361c8`，139620 B，blob 4084/4096 B，辅助代码 600 B，无 TEXTREL，两段均无动态重定位。两次构建逐字节一致，C 13 组与 Python 56 项通过。旧版备份为 `tests/e25_menu/e25_preview_reference_db3238b2.elf`。未连接相机。


## 4.04 参考与 4.03 适配

参考 [forchen86/A7M3-Extension-Menu](https://github.com/forchen86/A7M3-Extension-Menu)（GPLv3，基于 Kevin2651486613/a7r3-ram-extension-menu），感谢其公开真机验证和逆向记录。本版独立实现，未复制参考源码。

| 4.04 参考项 | 4.03 提取件核验 |
| --- | --- |
| VU ROOT / PAS | ROOT `a673dc` 在 .bss。PAS vtable `8d5498`，槽 `8d5644` 的 R_ARM_RELATIVE addend 为 `58308d`。事件及关闭对应 `87b6f8→21fd8f`、`87b6e4→21e375`。 |
| VU 文本与 popup GOT | `8e5ae8` 为 GEN_Label::setText，`8e4d88` 为 PAS_MenuListPopup::openMenuPopup，addend `54fefd`。两项菜单沿用原厂 OFF/ON 资源与当前两行 setTextDirect，避免引入合成 ID 或 popup hook。 |
| libObj 4.04 GOT | `126d3e4/126d254/126b544/126c4ac` 在 4.03 分别是 Get4KStillHdmiWaitTime、sinf、ResourceUpdater 构造、SetStillRemainCalculateMode。正确 4.03 GOT 分别为 `126d38c`（osal）、`126d1fc`（Label）、`126b4ec`（Sprite）、`126c454`（Icon）。 |
| libObj 直接入口 | `10dcc5/10d26b/5f5311/5f54a9` 对应 Label setText/setTextDirect 和 Sprite 两个 setString 重载。Icon setImage 为 `123861`，仍核验现有控件虚表和入口。 |
| manager | 对象 `a61c18`、vptr `87f720`、七槽的 4.03 addend 见本报告预检段。参考同时托管 +24/+2c 灰显槽，本版替换 +c/+34/+38/+44/+54，保留灰显原厂方法。两扩展项的灰显与确认仍需实机验收。 |
| 图标坐标 | `790db4/790e34` 的前六项一致，每项 8 B；横坐标 17、103、189、275、361、447，尺寸 91×66。第七项均全零。 |

根发现沿用读取实际 children、count 和六指针的做法，要求根所在私有可写映射及完整可读子表。接受任意捕获 depth，验证六个子节点地址互异、可读且 vptr 与 parent 符合原厂根。首次接管仅接受 count=6，count=7 可能是已有扩展，因此拒绝接管。保持上一轮的写前复核和按本轮所有权恢复。此前 ROOT_LAYOUT 的确切失败字段仍未知。4.04 参考使子表指针或 depth 假设更值得怀疑，但不能替代 4.03 当次字段证据。

从两张经校验的 4.03 表推导第七矩形 533,0,91,66，并在原厂渲染后定位第七 Icon 控件，再绑定原创纹理或原厂回退资源。退出执行现有零矩形、图像与根恢复。两张共享表无 COW 修改；未移植前景 0x2720 或全局底框资源覆盖，首帧合成、前景及底框观感待实机验收。每次渲染都核对根、count 与缓存；如果引擎重建或失去所有权，当前试验停止并按门控清理，不通过 osal GOT 自动重挂未知树。可区分初始 `E25_DISC_TAB_LAYOUT`、`E25_PUBLISH_VERIFIED` 和后续 `E25_NATIVE_VERIFY_FAIL`。

此版 SHA256 `db3238b27f87af79e59a0595da0c84167e69fd5c2b6b115e908314e9b9593050`，139316 B，blob 4056/4096 B，无 TEXTREL，blob 和辅助代码均无动态重定位。两次构建逐字节一致，C 13 组、Python 54 项通过。上轮备份 `tests/e25_menu/e25_preview_adaptive_gate_d9ebea46.elf`。未连接相机。


## 复审修订

新版 SHA256 `d9ebea46a7102f9a43e1a3ce3f7fd87983d3b6529c1c1990d56caed3d3f1fe8e`，ELF 138772 B，blob 4048/4096 B，余 48 B，无 TEXTREL，两个复制代码范围无动态重定位。两次构建逐字节一致，C 13 个通过标记与 Python 52 项通过。上轮构建备份为 `tests/e25_menu/e25_preview_adaptive_review_2684790c.elf`。

根和六项子表的双读复核移至资产和目标映射创建之前。发现阶段分别记录 ROOT_READ、ROOT_VPTR、TABLE_MAP、TABLE_READ、ROOT_HEADER、TABLE_CONTENT、RECHECK_READ 和 UNSTABLE，末次复核还可返回 SNAPSHOT_CHANGED。仅成功读取的数组打印原值。宿主和 blob 使用同一恢复门控，要求本轮发布标记、原厂 vptr、捕获深度、本轮替代表指针和可识别的计数均匹配。计数 6 可表示已替换表指针但尚未写入计数的中间状态。若门控失败，保留失败证据并跳过根字段写入。

原厂根游标 1–6 的假设与根深度 0 时扩展节点维持 2–5 的兼容性仍需实机确认。本轮未连接相机。


## 自适应根发现构建

新构建 SHA256 `2684790cfe73f681eb7ad86c9e40e891248dc36eef7f6adf020f464e7e9a55d1`，139124 B；blob 4024/4096 B，余 72 B，图标辅助代码 512 B，无 TEXTREL，两处代码载荷范围内零动态重定位。两次构建完全一致。旧 `60d25aa0…` 保存在 `tests/e25_menu/e25_preview_root_layout_2026-12-30.elf`。原有 C 回归和新增根头用例通过，Python 52 项通过。以下旧构建记录保留其当时的值。

4.03 VU 的 `ROOT=0xa673dc` 落在 .bss，静态子表 `0x8f311c` 在 .data，六项均有重定位。CC 的 Thumb `CmnViewSettingNodeC2EPPS_iPK24CmnViewSettingProperties`（0x68338c）在 0x68339a、0x68339e、0x6833a0、0x6833a2 分别写入传入的子表、计数、vptr 和 properties。这证明前三个关键角色的 ABI，也证明指针由调用方提供。它未写 +0x10 起的 parent/depth/selected/srnum/index/state，后者仍沿用 E25/E29 的字段模型和实机证据。具体根实例构造调用方与时点尚未独立定位，也未证实运行时曾复制子表或启动时一定懒初始化。

`ROOT_LAYOUT` 已通过 vptr 检查。优先排查传入不同子表或深度取值变化，其次排查计数未就绪或所处菜单状态使用不同计数。E29 的游标变化在 +0x18，与失败的三项不同。没有失败现场字段，无法在三项之间确定根因。槽和 manager 方法仍由签名、文件身份和重定位证明，因此保持严格验证，并在预检输出实际和期望。manager vptr 为零时等待后续渲染。

安装前最多等 45 秒，在 150 秒总窗口内用双快照读根与子表。表指针由运行时读取并验证映射范围，再要求六个已知节点按原厂顺序排列。深度接受 0 或 1 并绑定到观察值。安装前重新发现并比较。根子表恢复采用捕获的指针，计数恢复为已核验的六类；如果退出时仍处于扩展分类，恢复发布前捕获的选择，已合法回到原厂分类则保留用户当前选择。原厂槽与 manager 写入仍依赖唯一已核验原值并读回。这个边界拒绝陌生根 ABI、不同分类集合和不同虚表。完整字段角色不靠数值猜测。

保留现有渲染接入点发布，是因为现有原生遍历与渲染核对都依赖根计数，目前没有证据表明某个单独回调能让原厂导航与渲染共同访问第七类。根发现失败返回 `E25_STOP_DISC_ROOT`，此时尚未写入安装资产或挂钩。若发现成功但发布失败，需对照 `E25_DISC_ROOT_READY`、`E25_ARMED_NATIVE_MENU`、错误码和恢复标记。尚未连接相机。



首次原生版实测在 `E25_STOP_PREFLIGHT` 停止。4.03 提取件中事件、渲染、关闭和七个 manager 槽均为 `R_ARM_RELATIVE`，文件内的值是加载时加上 VU 基址的 addend。旧 E24B 预检已对渲染槽使用 `vu+0x58308d`。原生版用裸偏移比较，原厂根检查通过后必在渲染槽拒绝。原日志无法确认当时是否先被其他检查拒绝。本次预检、安装、回滚和最终恢复统一使用已重定位的指针，保留首次失败原因。

离线核对四个文件的长度和 FNV-1a、libc SVC 字、事件及渲染各 24 字节签名、三个槽与七个 manager 函数 addend、六个子项地址，均与源码匹配。4.03 ELF LOAD 段与 maps 权限及偏移条件相容。epoch、实际 maps、进程内存访问、原厂根选择和 manager vptr 依赖当次运行，无法从提取文件证实。预检失败仅输出日志，未到达安装路径。旧失败构建保留为 `tests/e25_menu/e25_preview_preflight_fail_2026-12-30.elf`。

## 结论与交付

按机主明确决定（方案 1：现有静态结论直接实现原生两项菜单原型，接受一次 RAM-only 实机风险，不写 Flash、不持久化），本轮在 `tools/e25_menu/` 交付了可构建的**原生第七分类设备原型**，并把原创望远镜/四角星图标经原厂动态 ImageData 接口接入第七槽；已更新 `tests/e25_menu/e25_preview.elf`、`SHA256.txt`。它不是已获实机验证的发布版：未连接相机、未执行设备操作，以下未证实假设仍需实机按[设备验收文档](../../docs/A7M3_403_E25_DEVICE_TEST.md)核对；图标接口、纹理和回退细节另见[图标接入记录](E25_TELESCOPE_ICON.md)。

- 新 ELF：`tests/e25_menu/e25_preview.elf`，SHA256 `60d25aa02bac3bf921f2afb95cac40a59f1333c71683de05746ddfe44a4f7771`，ELF 大小 138100 B。
- blob：**4072 B**（上限 4096 B，余 24 B），无 `DT_TEXTREL`，blob 范围内 0 个重定位；图标辅助代码 512 B 位于同 ELF 的 `.text.e25icon`（页 3 RX，0 重定位），RGBA4444 两帧纹理 25344 B 位于 `.rodata.e25icon`（页 4–10 RW）。mmap 扩为 11 页 = 45056 B，`struct e25_native` 1272 B。
- 上一版原生星标 ELF 备份：`tests/e25_menu/e25_preview_native_star.elf`，SHA256 `a72f49de267c8b10f8ff341a70694739a3b892329cad4502f44e0cb8c161ecd0`（已核对）；更早私有页版备份：`tests/e25_menu/e25_preview_r10.elf`，SHA256 `a6df7d58d7c1b9f41c28311b7cb33460276a363dcfd12ebc5d5dc96e786d9150`。
- 主机回归：C 12 组通过（原有 9 组 + `E25_NATIVE_TWO_ITEMS_PASS`、`E25_NATIVE_SAVE_GUARD_PASS`、`E25_ICON_4444_PASS`）；Python 50 项通过（`tools/e25_lifecycle_model` 25 项、`tools/e25_log_check` 14 项、`tools/e25_menu/test_native_publish_contract.py` 11 项）。
- 本轮只修改 `tools/e25_menu/`、`tests/e25_menu/`、相关 `docs/` 与 `research/a7m3-403/` 文档/报告及 `/tmp`；未连接相机、未执行设备操作、未写 Flash、未发布推送。当前目录不是 Git 仓库，无法用 Git 核对工作树。

## 原设计审查中的阻塞与本次取舍

此前两轮主机侧审查指出：M3 原生行/选项 ABI 完整提交与取消路径、原厂全屏返回重绑、`Bkup_Write` 三个键的全部旁路、线程/回调排空不能由静态材料完全证明，因此原结论为“不足以交付原生发布 ELF”。机主已明确要求不再仅以未证实点拒绝交付可测试设备原型，并接受一次 RAM-only 实机风险；因此本轮按最小可行原生原型实现，保留所有可静态确定的 M3 4.03 地址/结构，采用保守失败保护，并把无法静态证明的部分逐条列为未证实假设（见下），不宣称已完成安全证明。

复用上游 `a7r3-ram-extension-menu/src/modules/a7r3_native_tab7.c` 与 `demo_native_tab7.c` 的**职责划分**（RAM 构造选中树节点、发布 count=N 子表、manager 扩展 get/set/disable/exec、渲染后放置预留第七控件、逆序撤销恢复），未复制其 R3 地址、代码或图标资源，也未复制其 GPLv3 源码/资源；所有 M3 偏移、节点结构、属性模板和回调槽均来自本仓库已有 M3 4.03 静态证据和本地验证固件提取。

## 实现摘要

### 1. 安装前检查与内存布局

`installer.c` 延续原有 preflight：核对 `viewUnified2.so`、`libc-2.11.2.so`、`libObj.so`、`CautionConfig.so` 的大小与 FNV、`im.elf` epoch、libc SVC 签名、原厂根（`VU+0xa673dc`）vptr `CC+0x918ec8`、六类子表地址 `VU+0x8f311c` 与六个已知分类节点指针（`VU+0xa69c88/.../a6c400`，顺序不变）、原厂事件槽 `VU+0x87b6f8`（stock `VU+0x21fd8f`）、渲染槽 `VU+0x8d5644`（stock `VU+0x58308d`）、关闭虚拟槽 `VU+0x87b6e4`（stock `VU+0x21e375`，E16/E17 已定位的退出保存例程）、manager 单例对象 `VU+0xa61c18` 及其原厂 vtable `VU+0x87f720` 的七个槽位值。manager vptr 允许 0（懒构造尚未发生）或原厂值，其他值拒绝启动。

mmap 请求 11 个匿名页：页 0 为 blob 代码（RX，4072 B），页 1 为既有 `struct e25_marker`（3880 B，未扩大，沿用 E25 生命周期字段），页 2 为 `struct e25_native`（1272 B，RW，含图标动态句柄/计数），页 3 为原创图标辅助代码（RX，512 B），页 4–10 为两帧 96×66 RGBA4444 纹理（RW）。installer 在页 2 构造：

- 8 个 40 字节 `CmnViewSettingNode` 形态节点：第七分类（depth2, srnum/index=7）、单页、两行、每行两个 OFF/ON 选项；全部使用 M3 4.03 已验证的基类 vptr `CC+0x918ec8`，父指针、depth、selected、srnum、index、state 显式填写。
- 7 项顶层子表：原六类指针原样保留 + 新分类节点；子数组、父节点和属性描述符均在数据页内自有，不把原厂六节点交给新数组析构，也不原地改写原厂六元素静态数组。
- 属性表从当前 4.03 内存中的既有模板复制后修补：分类属性取自 `VU+0x64f51c`（6 条，仅把分类属性 `0x13` 从原厂 4 改为 0）；页属性取自 `VU+0x64302c`（6 条）；两行属性取自 `CC+0x8aa284` / `CC+0x855790`（5 条，保留 display type `0x0b=2`、behavior `0x0c=0`，把 proc ID `0x0e` 改为扩展 ID `0x7f01`/`0x7f02`）；OFF/ON 选项属性取自 `CC+0x869594` / `CC+0x7e852c`（6 条，标题资源即原厂 OFF/ON 占位，修正 `0x0f`/`0x10` 值为 0/1）。所有模板键值都在 installer 内逐项核对，缺失或格式不符则不安装。
- manager 替身 vtable：复制原厂 `VU+0x87f720` 前 24 个指针（0x60 B），仅改写 5 槽：get `+0x0c`、disable `+0x34`、value-disable `+0x38`、set `+0x44`、exec `+0x54`，指向 blob 内对应 ARM trampoline/C 函数。grays 槽保留原厂（对大于 0x269 的 ID 原厂查找返回空，得 false）。
- 初始 lifecycle 写入 marker（`e25_init`，`draft_field=E25_NFIELDS`）。

### 2. Blob 钩子职责（`entry.S` + `preview.c`）

- **事件槽**（`VU+0x87b6f8` ARM 入口）：记录当前 `ViewSettingMenu` 指针与菜单打开状态，统计进入/离开 ASTRO 分类，执行保存字段护栏，始终返回 0 交回原厂事件分发（不拦截原厂左右/上下/确认/退出路由，不实现私有 Apply 页）。
- **关闭槽**（`VU+0x87b6e4` ARM 入口）：在原厂退出保存例程前，若 ASTRO（分类 7）或上一分类为 7，则把 `view+0x134`、`view+0x14c` 夹回最近合法原厂分类（默认 6）、清 `view+0x155` 条件保存字节，再恢复当前控件上的自定义文本/星标并清除活动/菜单标志；若处于限时清理请求，同时恢复原厂六类根并置 `CLEANED`。最后尾调原厂关闭例程 stock `VU+0x21e375`。
- **渲染槽**（`VU+0x8d5644`，改成 pre → 原厂刷新 → post 三段）：
  - `e25_render_pre` 获取 phase 锁并一直保持到 post 返回：首次发布时核对 manager 原厂 vptr 并替换为页 2 的替身 vtable（原厂对象懒构造为 0 时，首次渲染再核对；失败置错误不发布）、在 count 改变前保存第七槽原厂图标 ID/标志、把原厂根 `children` 换成 7 项数组且 `count=7`；随后调用原厂渲染/刷新（`VU+0x58308d`），在同一更新边界刷新控件缓存/布局/行。若是限时清理请求：先恢复四个文本标签与第七槽图标，夹紧 `view+0x134/+0x14c/+0x155`，恢复原厂六类根并夹紧根选中分类，再让原厂渲染按六类刷新。
  - `e25_render` 在 post 核对根、控件借用根与三层缓存：首次发布要求根子表=7 项、count=7、控件 count=7、控件选中分类编号等于根选中编号；失败立即回滚原六类并置 `verify_fail/err`。选中 ASTRO（控件分类缓存为 7）时核对页数=1、行数=2，然后用 `GEN_Label::setTextDirect` 覆盖前两行标题/值文本（`Astro Mode`、`14-bit Bulb`、`OFF`/`ON`），并在 `(533,0,91,66)` 显示第七槽图标：调用页 3 辅助函数按 normal/selected 创建/缓存动态 RGBA4444 ImageData 并取得动态 res_id，经原厂 `GEN_Icon::setImage` 显示；任何创建/校验/填充失败立即回退原厂星标（未选中 `0x020cc117`、选中 `0x020cc12f`）并记专用计数。离开 ASTRO 页时按原厂渲染结果恢复/确认文本（不覆盖原厂新页面文本）并切换图标常态。清理请求完成后核对六类缓存与根，置 `CLEANED`。
- **Manager 替换函数**：只命中 `0x7f01`/`0x7f02`；get 返回 RAM 确认值；set 校验 0/1、检查 `request/backend_busy/failure`、在 phase 锁内调用共享的 `e25_native_set` 更新 confirmed 与 revision（Astro ON 固定 `mode=2,brightness=0,evf=0`；OFF `mode=0`；B 门仅 TEST 字段）并在真正变化时递增 `seq`；disable/value-disable 返回 0；exec 返回 1（避免进入原厂 `+0x58` 回退）；其他 ID 全部调用原厂 vtable 包装函数透传。
- **文本/图标恢复**：保存四个标签的原厂资源 ID（`GEN_Label+0x2dc`），恢复时用 `GEN_Label::setText(unsigned)` 写回并核对；若原厂新页面已替换为其它资源则不覆盖。第七槽图标恢复原保存 ID/标志、零矩形并读回核对；读回成功后再释放两帧动态 ImageData 并清零句柄/ready 位，失败则不销毁。所有清理路径在 `m->restore_mask` 记 bit0-3（四标签）与 bit5（图标恢复确认），完整为 `0x2f`。
- **显示/B 门后端**：沿用第十轮已实机验证的 `ui_backend.inc` Mode 2 MED 校准（LCD→EVF→LCD、ui_dirty 守卫、stock pair 双白核对）和 `e25_lifecycle` revision/单在途派发模型；Astro ON 映射 Mode 2 MED，OFF 映射 OFF，B 门映射原 TEST 字段。后端仅在原厂菜单关闭、无活动 ASTRO、phase 空闲且 `backend_busy` 门控下派发；菜单打开期间不会应用，避免与 UI 线程竞争。150 秒截止/错误后冻结回调（`request=1` 清理、`request=2` 停止改动），等待清理/菜单关闭后由 installer 核对或补齐原厂根恢复，再恢复 manager vptr 与三个回调槽并逐项读回。若重启/身份或槽/根/manager/缓存/标签/图标任一核对失败，记录未确认并停止。
- **保存隔离实现**：`e25_native_guard` 只在 ASTRO 相关（当前/上一分类>6，或即将从分类 6 右/分类 1 左进入 7）时清 `view+0x155`、夹紧 `view+0x14c`；关闭/清理时夹紧 `view+0x134` 到最近合法原厂分类；普通原厂分类下三个字段保持原值，保留原厂保存语义。不挂钩 `Bkup_Write` 本身，也未改动原厂 Flash/Backup 写入代码；扩展 ID 不会进入原厂 manager 的设置持久化模型。

### 3. 与原 E25 私有页的差异

旧版四字段私有画布（Display OFF/Mode1/Mode2、Bright、EVF、BULB、Apply 行、右键编辑、左键退出、六行文本覆盖）已从设备 blob 删除；新 blob 仅保留两项原生行、分类发布/恢复、manager 分流、标签/图标覆盖与保存护栏。模式 1、Bright HIGH、EVF 暖色物理后端不再提供（机主已放弃 EVF 暖色；本版 Astro ON 固定 Mode 2 MED）。宿主 C 模型保留既有四字段生命周期测试用于复用后端/回执验证，并新增原生两项映射与保存护栏断言。

## 未证实假设清单（交付原型接受，实机必须核对/报告）

1. **行与选项原生 ABI**：假设复制原厂两值行（display type 2、behavior 0、proc ID `0x0e`）与 OFF/ON 选项属性模板后，原厂渲染、焦点投影、提交/取消路径会按原厂行工作，并最终调用 manager 的 get/set；未在原生行上实机验证右键/中央键/波轮的具体事件链，也未证明二级弹窗选项标题/选中态完全正常（选项标题使用原厂 OFF/ON 资源，行标题仅覆盖列表两行标签，说明/guide 文本仍是原厂占位资源）。
2. **选中选项同步**：未调用节点 `setItemSelected*` 主动同步选项选中态；期望原厂投影函数在行渲染/进入或弹窗确认时按 manager get 返回的 0/1 同步。若原厂只在内部私有路径同步而不触发，列表值仍由本版标签覆盖正确显示，但弹窗初始高亮或下一轮重入的选项选中态可能滞后，需实机核对。
3. **分类栏布局与图标**：根 count=7 后原厂布局表第七项为零，本版在原厂渲染后手动放置第七槽图标；优先显示原创 RGBA4444 动态图像，失败回退原厂星标。格式 7/stride、动态 res_id 在 `GEN_Icon` 路径的接受度、96×66 到 91×66 布局的缩放/裁切、直通 alpha、动态资源释放时序及首帧可见性均未实机证明；顶栏高亮条/背景/第七槽命中矩形、全屏子页隐藏与返回重绑未证明。E14 只证明过预留星标在回调中显示与恢复、全屏进入时消失。
4. **原厂控件缓存/刷新边界**：首次发布在 `VU+0x58308d` 渲染槽内 pre 换根、原厂刷新、post 核对缓存；“根、借用根、三层缓存同一更新边界”是依据本轮钩子调用顺序的设计落实，未实机证明无其他线程/消费者此时读取中间态（例如事件槽与管理器线程）。E30 已指出 M3 未提供全线程静默/排空的实机证明。
5. **节点所有权/析构**：分类、页、行、选项使用基类 vptr `CC+0x918ec8`，借用原厂属性记录模板复制到自有数据页，父/子指针自洽；未调用 `initSettingNode/init`、也未调用原厂析构。若原厂在全屏/复制/取消路径对扩展节点调用基类 `clone()` 或 deleting destructor，可能复制数组或递归 delete 我们自有页中的节点/子表导致异常；本版假设常规两项行交互与关闭路径不触发该操作，恢复原厂六类根后不主动释放页 2。该风险需实机（尤其全屏、确认/取消、重复进出）验证；首轮建议不要从 ASTRO 进入全屏子页。
6. **退出事件与关闭槽映射**：按 E19/E25 观察假设事件 15 及 `VU+0x87b6e4` 虚拟关闭槽覆盖 MENU/半按/owner 替换的退出保存路径；若某些退出方式绕过这两个入口，分类 7 进入退出保存键的风险未被排除。
7. **保存路径完整性**：已用真实 M3 偏移核对 `view+0x134`（关闭保存键 `0x01070af9`）、`view+0x155` 与 `view+0x14c`（条件保存键 `0x010708b9`），并在事件/关闭槽/清理路径夹紧/清标志；但未挂钩 `Bkup_Write` 或截获调用参数，不能静态证明半按快门、换 owner、全屏返回或其它 stock 事件旁路不绕过事件槽/关闭槽，也不能证明 `0x215ed4` 分支（键 `0x01071baf`，由特定原厂事件/设置 0xb1 触发）在任意物理操作下都不可达（两个扩展 ID 不调用 0xb1，正常路径预期不影响原厂语义）。建议实机期间不做与 ASTRO 无关的特殊保存/删除操作。
8. **manager 懒构造**：假设菜单打开时 `VU+0xa61c18` 已由原厂访问器构造为 `VU+0x87f720`，且第一次 ASTRO 参与前渲染 pre 能核对并替换；若构造值/时机不同，pre 会置错并停止而不是发布。
9. **文本/控件布局与线程**：`w+0x9298` 行步长 `0x10a8`、标题 `+0x7a8`、值 `+0xb18` 来自 E21/E25 已实机验证的第一页布局，本版假设 2 行页同样使用前两个槽位；若不符 post 置 `err` 并停止。phase 锁为有界自旋（200000 次）；假设 UI 事件/渲染/manager 回调主要在同线程或短临界区，若其他线程长时间持锁超过自旋，事件仍透传但 manager set 可能返回失败或关闭护栏被跳过（需实机日志确认无错误）。
10. **后端时序**：沿用 E25 Mode 2 MED 的 LCD→EVF→LCD 校准与 dirty 守卫，但原生版仅在菜单关闭后派发；假设用户在退出 MENU 后等待足够时间且不在此期间重开菜单。若重开菜单恰好落在 installer 2 秒 `backend_busy` 门内，manager set 被拒绝且 installer 记录 `E25_COMMIT_REFUSED_CONTEXT` 停止（保守失败而非继续）。
11. **构建与主机证据边界**：C/Python 主机回归只证明状态机/契约、纹理生成/量化和发布模型、保存夹紧逻辑与映射，不证明真实 M3 节点布局、原生控件渲染、物理输入、线程时序、原厂保存旁路或析构行为；实机验收必须按设备文档逐项记录首个失败。旧 `tools/e25_log_check` 针对历史私有页日志，本版新增/复用标记见设备文档。
12. **原创图标接口**：`createImage`/format 7/GraphicsImage 锁填充/动态 ImageData 析构均按 4.03 `libObj.so` 的 `GEN_QRCode`、`GEN_CacheInsImg` 调用点实现，并加失败回退与计数；具体证据、像素差异和完整未证实项见[图标接入记录](E25_TELESCOPE_ICON.md)。

## C 正确性修复

- ARM 关闭回调通过 r1 传第二个参数。渲染入口用当前调用的 pre 返回值决定是否执行 post，避免同一控件的重入回调提前释放外层锁。
- 发布先接上七项子表再增 count。回滚先修复选中分类、缩减 count，再切回六项子表。收尾在冻结并确认锁空闲后执行主机回写。渲染期间收到的清理请求由下一次 pre 处理。
- manager 写操作在锁内核对冻结和后端门。保存护栏用夹紧前的分类判断是否清条件保存标志。标签和图标无法核验时保留失败信号，图标恢复同时核验资源 ID 和标志。
- 主机 C 回归增加无 ASTRO 提示时的异常分类保存断言及 INT_MIN / INT_MAX 旋钮步进断言。

## 风险与失败保护

- **RAM-only 边界**：不写 Flash、不写原厂持久化设置（不主动调用 `Bkup_Write`）、不自动启用、不建立持久入口、不网络发布；异常重启即回原厂运行状态（机主已接受一次风险）。
- **发布失败回滚**：首次渲染 pre 检查根/manager/图标布局，post 核对根、控件借用根、count=7 与选中分类编号；任何不符立即恢复原六类子表/count/选中分类并置 `err/verify_fail`，installer 停止并尝试恢复显示/树/钩子。
- **冻结与恢复顺序**：截止/错误先置 `request=1` 冻结状态写入并请求清理；等待 phase 空闲与菜单关闭（或 blob 清理渲染/关闭回调完成）；随后置 `request=2` 冻结，依次核对/恢复原厂六类根与选中分类、核对活动控件六类缓存、恢复 manager 原厂 vptr、恢复关闭/渲染/事件三个回调槽；每步均写后读回核对，最后检查根/manager/槽/文本/图标恢复标记，缺失或未确认时输出 `E25_RESTORE_UNCONFIRMED*`/`E25_STOP_*` 并返回失败。
- **保存隔离保护**：进入/离开 ASTRO 的事件护栏、关闭槽与清理路径夹紧 `view+0x134/+0x14c` 并清 `view+0x155`；普通原厂分类路径不修改这三个字段（除非法值），避免破坏原厂保存语义。关闭 ASTRO 时原厂保存只写入最近合法原厂分类（通常 6），不写 7。
- **渲染/文本/图标保护**：改动前校验控件、行、`GEN_Label` 与 `GEN_Icon` vptr/属性槽；不匹配置 `err/icon_error` 并停止；标签恢复按原厂资源 ID 写回核对，若原厂已重绘为其它资源则不覆盖；图标恢复先置零矩形并恢复原 ID/标志，再读回核对。
- **资源/超时**：保留约 150 秒 uptime 截止；blob 4072/4096 B、无 TEXTREL；匿名映射固定 11 页，另在渲染回调中按需通过原厂 `createImage` 动态分配两帧图标（失败回退原厂星标，清理时释放）；菜单关闭/回调结束时恢复原厂双槽/三槽与根；若到点仍停留在活动菜单且无后续回调，installer 等待超时后报 `E25_STOP_ACTIVE_POWER_CYCLE`，按未确认处理，不继续盲目写回。

## 主机回归与验证命令

```sh
cc -O2 -Wall -Wextra -Itools/e25_menu tools/e25_menu/test_lifecycle.c -o /tmp/test_lifecycle_r12
/tmp/test_lifecycle_r12
python3 -B -m unittest discover -s tools/e25_lifecycle_model
python3 -B -m unittest discover -s tools/e25_log_check
python3 -B -m unittest discover -s tools/e25_menu -p "test_native_publish_contract.py"
sh tools/e25_menu/build.sh /tmp/e25new <rootfs_lib_dir>
```

结果：C 12 组通过（新增 `E25_ICON_4444_PASS` 覆盖 4-bit 量化/边界/摘要；`E25_NATIVE_TWO_ITEMS_PASS` 覆盖两扩展 ID、ON 固定 Mode2 MED/OFF 恢复、非法值/失败拒绝、重入保留；`E25_NATIVE_SAVE_GUARD_PASS` 覆盖 ASTRO 夹紧/清条件字节与普通原厂字段保持）；Python 25+14+11=50 项通过（新增纹理源一致性/padding/量化/摘要与图标回退/释放/重试契约）；新 ELF blob 4072 B、无 TEXTREL、blob 0 重定位；图标代码 512 B、纹理 25344 B 均在 ELF 内；原生星标旧版与 r10 备份哈希核对通过。未生成实机日志、未连接相机。

## 设备验收

实机前预检、150 秒操作步骤、两条项目切换与 OFF 恢复观察点、原生标记清单和失败停止规则见 [E25 设备验收文档](../../docs/A7M3_403_E25_DEVICE_TEST.md)。


## 多周期提交与重新发布

默认模式在原厂 close 前归还根与 manager。宿主仅在 close stage 和 prep 均为 3、扩展页面与 phase 空闲、读取原厂根及 manager 正常、回调槽仍等于本轮所有值时派发。最终收尾才恢复原厂回调槽并读回。提交前设单在途门控，静置 2 秒后重新核对同一关闭周期、时间和原厂状态。仅默认模式接受扩展设置，Astro 使用既有 MED 校准，Bulb TEST 不接曝光。

校准及 revision 提交就绪后，宿主写入本次关闭序号作为重入许可。下一次通过身份检查的 view 事件和控件渲染才重新验证原厂根、子表和 manager，替换本轮快照并发布。已关闭控件不回写，未确认数跨周期累计。到期、失败或关闭取消遵守原有收尾门控。过早进入菜单时保持原厂页；若派发前二次核对失效，拒绝提交。

单槽文字试验的补充实机观察是普通菜单首屏及星标出现后冻结，尚未进入 ASTRO。0529e3f 历史源中，普通 ID 直接进入 libObj 真身（Thumb 指针 0x10dcc5），不进合成标题 guard，也不调用捕获的 lazy PLT 地址；槽目标是注入区域的 ARM 入口，由已链接 veneer 转入 Thumb C 函数。可缩小到普通文本透传或其邻近调用上下文，现有现场不足以定根因。文字入口仍退役，沿用占位标题。

- 交付 `tests/e25_menu/e25_preview.elf`，SHA256 `d7418f1b98886f9deded2b0b754647d0dfc4d9047547d4d29fe605665bbb6432`，116572 B，主 blob 3700 B，图标辅助代码 872 B。
- 两个独立输出目录逐字节一致。动态段无 TEXTREL 或 RELCOUNT，重定位均在宿主 GOT，未落入复制区。
- C 回归新增多周期 ON/OFF、关闭门控与重复派发用例，14 个通过标记。Python 69 项通过。设备验证待审。


## 显示写入与重入令牌互斥

宿主对主动显示 tick 和提交使用同一 `backend_busy` 门控。持门控后重读关闭周期、菜单及 phase，并核验根、manager 和回调槽。只有本周期尚无重入令牌时才允许写显示。释放后再次核验并签发令牌，已签发的周期不得再运行主动显示 tick。控件的原厂渲染仍可透传，扩展重发布须有当前令牌且门控空闲。

`b12bdab6de92928d487350d6b3bac7adcfb9e0089d250a0831f8dbf46cdac84e`，116896 B，主 blob 3700 B，图标辅助 872 B。两次构建逐字节一致，无 TEXTREL、RELCOUNT 或复制区重定位。C 14 个通过标记，Python 70 项通过。历史构建归档为 `tests/e25_menu/e25_preview_pre_display_gate_d7418f1b.elf`。阶段 A/B/C 步骤保留，重开以当前周期令牌为准。实机待验。


## 隐藏节点等待和第二周期复核

b12bdab6 实机日志仅有第一周期的提交及 DESIRED=3，最终 revision 和 applied revision 都为 1。第二周期已重发布并交还，但没有记录 OFF 请求。观测到 EVF 后的失败来自仍为 ON 的面板跟随处理，错误收尾恢复核心槽，所以第七类消失。日志中 REARM=2 先于 panel 落点，无法仅凭日志确定采样间隔内的调用顺序。

UI_DIRTY=1 表示隐藏且待更新。应用分支推迟，OFF 可把本地颜色还白并在最多 40 次采样内等原厂重显。不强改可见位；仅双白核验后确认 OFF。超时、陌生状态或身份变化仍按未确认处理并停止发布。暖红重入签发还要求当前面板为 LCD。

ELF `63a127d3ade1db30e1bb0284cdc6ead3bd560cbd1b4e044c20c80167def06ddc`，117168 B，主 blob 3700 B。两次构建一致，动态段无 TEXTREL 或 RELCOUNT，复制区无重定位。C 回归与 Python 71 项通过。阶段 B 的等待与自然重显仍待实机验证。


## 标题试验重开

6ee10676 的 ARM 入口 0x2c9fc 实际跳到 0x32c7c 的绝对 thunk。该 thunk 在旧 blob 外，且内装链接期 Thumb 地址 0x2ca2d。状态转换存在，但复制后分支目标不随复制区域一起部署。新入口以保存 LR 的调用序列链接成 blob 内相对 BLX；Thumb 调用 ARM 标题函数和其余管理包装同样反汇编为 blob 内 BLX。仅显式试验安装文字槽，英语标题先验证界面稳定性。

重开日志证明发布和 manager 安装，LIVE_ENTER 为 1 不能判断焦点或按键，所以保留导航条件并补充顶栏按键顺序。暖红暂停，默认仅确认软件状态，R4 文件存在但未接入，Lim28 等待独立签名、回读及跨核验证。

ELF `17fe2518a33a68122233b2ddf9311114e5e38554737a988f2d0464aaa4fba762`，119236 B，blob 4092 B，两次一致，无 TEXTREL/RELCOUNT，C 回归及 Python 71 项通过。待实机标题试验。
