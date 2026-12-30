# E25 原生第七分类 · 原创望远镜图标接入记录

日期：2026-12-30。范围：ILCE-7M3 4.03，RAM-only 离线实现与构建，未连接相机、未执行设备操作、未写 Flash、未持久化、未推送。工作目录不是 Git 仓库，无法用 Git 核对工作树。

## 结论与交付

本轮把仓库已有的原创望远镜/四角星图标通过原厂 `ResourceManager::createImage` 动态图像接口接入原生第七分类槽，继续与菜单打包在**同一个 ELF** 中。自定义图像正常、选中两态以格式 7 的 16-bit RGBA4444 纹理在目标进程内动态创建并填充；任一创建/校验/填充步骤失败时，blob 自动保留原厂星标回退，并记录失败计数，不中断菜单/恢复路径。以上接口与像素格式来自 4.03 `libObj.so` 的调用点反汇编，**尚未实机验证**；实机需按[设备验收文档](../../docs/A7M3_403_E25_DEVICE_TEST.md)逐项核对。

- 新 ELF：`tests/e25_menu/e25_preview.elf`
- SHA256：`4eebab10fcd5daad57bf33a5525da4a516cd971041aa48b1e3bf57fb00f2d742`
- ELF 大小：137124 B（此前 109432 B）
- blob：**4072/4096 B，余 24 B**；无 `DT_TEXTREL`；blob 范围内 0 个重定位
- 图标辅助代码：`.text.e25icon` **512 B**（独立目标 RX 页，范围内 0 个重定位）
- 图标纹理：`e25_astro_icon_4444.bin` **25344 B**（两帧 96×66 RGBA4444），随 ELF `.rodata` 打包
- 目标映射：**11 页匿名内存 = 45056 B**（页 0 blob RX；页 1 marker RW；页 2 原厂树/属性/manager 替身数据 RW；页 3 图标辅助代码 RX；页 4–10 纹理 RW）
- `struct e25_native`：1272 B（原 1220 B；新增动态图像句柄与计数，仍在页 2 内）
- 上一版原生星标 ELF 备份：`tests/e25_menu/e25_preview_native_star.elf`，SHA256 `a72f49de267c8b10f8ff341a70694739a3b892329cad4502f44e0cb8c161ecd0`（已核对）
- 更早 r10 私有页备份：`tests/e25_menu/e25_preview_r10.elf`（保留）
- 主机回归：C 12 组通过（新增 `E25_ICON_4444_PASS`）；Python 50 项通过（生命周期模型 25、旧日志检查 14、原生发布/守卫/图标契约 11）。本轮未生成实机日志。

## 原厂动态图像接口证据（libObj.so 4.03）

本地提取库 `work/a7m3-403/extracted/usr_verified/lib/libObj.so`（文件内偏移/虚拟地址按 ELF 段换算）：

| 接口/位置 | 4.03 地址（偶数符号；Thumb 调用指针为 +1） | 证据与约定 |
|---|---:|---|
| `libra::CreateImageParam::CreateImageParam(unsigned short, unsigned short, int)` | `0x82071a` | 构造 0x1c 字节参数；写入 width@0、height@2、format@4、width/height 副本@8/0xa、arena 字节@0x14（默认 0x80）、其余 0。 |
| `ux::resmgr::ResourceManager::createImage(const CreateImageParam&, libra::ImageData*)` | `0x5df608` | 静态包装取 ResourceManager 单例后进入 `0x81915c`。**返回非 0 为成功，0 为失败**（`GEN_CacheInsImg::initializeImageData` `0x145a6e` 用 `cbz` 跳错误分支；`0x81915c` 成功时跳过清理并返回非 0）。失败路径会回收已创建记录。 |
| `libra::ImageData::ImageData()` / `~ImageData()` | `0x81cef6` / `0x81d036` | 对象大小 8 B（`GEN_QRCode` 内嵌两个 ImageData：`+0x1f8`/`+0x200`）。析构调用 `detach` 后释放内部引用。 |
| `ImageData::sys_getImageData()` / `getResID()` / `getWidth()` / `getHeight()` | `0x81cf64` / `0x81d13a` / `0x81d1e6` / `0x81d1ca` | `getResID()` 空对象返回 `0xffffffff`；宽高查询内部 GraphicsImage。 |
| `ux::core::GraphicsImage::sys_getInternalObject(void*)` | `0x611c40` | 返回 `GraphicsImage+0x18` 的内部位图对象。 |
| 内部位图锁/解锁包装 | `0x669c0c` / `0x669c3c` | 断言 `r0!=0` 后调用内部 vtable `+0x4c` / `+0x50`；`0x669c0c(obj,-1,&out)` 返回 0 成功并写像素基址到 `out`，`0x669c3c(obj)` 解锁并固定返回 0。ImageData 析构也不提供释放状态。 |
| `GEN_Icon::setImage(unsigned, bool)` | `0x123860` | 当前 E25 已用 vtable `obj+0x121e7f0 +0x104`；写 `+0x210` 资源 ID、`+0x207` 标志、比较变化置脏位。自定义动态 res_id 仍走该原厂入口。 |
| `GEN_QRCode::GEN_QRCode()` / `setQRCodeImage` | `0x121574`/`0x121660`/`0x121718` | 原厂动态图像模板：`CreateImageParam(w,h,7)` → `createImage` → `ImageData::sys_getImageData` → 清屏/锁定内部位图 → 逐行像素写入 → 解锁 → `getResID` → Sprite 绑定。`setQRCodeImage` 将宽度向上对齐到 16 的倍数，按对齐宽度 ×2 作为行 stride，写入原始宽度后保留右侧填充。 |
| `GEN_CacheInsImg::initializeImageData` | `0x1459ee` | 另一原厂动态图像模板：`CreateImageParam(w,h,0x300)`、`createImage` 返回非 0 才继续、`GraphicsImage` 清屏后绑定 Sprite。 |

**格式 7 推断**：`GEN_QRCode` 用 format 7 创建 16-bit 图像，黑色模块写 `0x000f`，浅灰背景写 `0xdddf`；结合 U3 捕获 OSD RGBA4444 解码（`((n>>12)&15)*17` 等）与 QR 不透明像素低 4 位为 `0xf`，判断格式 7 为每像素 16-bit、alpha 在低 4 位、RGB 在高 12 位（`(R4<<12)|(G4<<8)|(B4<<4)|A4`）。本图标为灰度图（R=G=B），RGB 三通道内部顺序不影响结果；alpha 低位与 16-bit 宽度有原厂调用行为支持，但未实机对照。

## 纹理转换与布局

源资源为 `assets/astro_icon/astro-icon-{normal,selected}.png`：91×66 RGBA，共享 alpha，normal RGB=160，selected RGB=255。生成器 `tools/e25_menu/make_icon_texture.py` 读取两张 PNG 并输出 `tools/e25_menu/e25_astro_icon_4444.bin`：

- 每帧 **96×66**、16-bit 小端，行 stride = 96×2 = 192 B，帧大小 12672 B，两帧共 **25344 B**；列 0–90 为原图，列 91–95 为 `0x0000` 全透明填充。
- 8-bit 通道按 `q=(c+8)//17` 量化到 4-bit，按 `q*17` 还原（与 U3 解码一致）。normal 灰色 160→`9`（还原 153/255，−7），selected 255→`15`（还原 255）；alpha 每态 6006 像素中 298 个改变（4.96%），19 个非零 alpha 量化为 0，最大绝对误差 8/255，平均绝对误差 0.231/255。
- 可见区 FNV-1a 32（每态 91×66 个 16-bit 小端字）：normal `0x34ecfe96`，selected `0xc9c44ce6`；C 主机回归和 Python 契约测试同时断言这两个值。
- 纹理文件 SHA256：`3c9963025592df07f394cdfb4de6193ca6cee5b5fd8a3bc5526e9602a027e041`。
- 布局矩形仍为 `(533,0,91,66)`；96 宽纹理如何被原厂控件缩放/裁切到 91 宽布局尚未实机确认（多出的 5 列为透明）。

## 实现摘要

### 1. 目标页与加载

`build.sh` 新增 `icon_code.c`、`icon_start.S`、`icon_end.S`、`icon_texture.S`。辅助代码放入 `.text.e25icon`，纹理放入 `.rodata.e25icon`；两者都链接进同一 ELF，不增加 `/tmp_network` 侧的外部图标文件。`installer.c`：

- mmap 由 3 页扩为 **11 页**（`E25_ICON_TOTAL_PAGES`）；页 0 blob、页 3 图标代码通过现有 `remote_sys(125)` 设为 RX，其余数据页 RW。
- 用分块 `copy_verify`（经现有 `buf[8192]` 和 `/proc/163/mem` 读写读回）复制图标代码与纹理；检查代码 ≤4096 B、纹理恰为 25344 B、辅助入口落在页 3 内。
- 对页 0 与页 3 分别做远程 cacheflush；`map_ready()` 增核图标代码 RX 页和纹理 RW 区间；`build_native()` 在页 2 写入 `nv->icon_ops = mem + 3*PAGE + (e25_icon_helper - e25_icon_code_start)`；`hook_ok()` 每次轮询核对 `nv->icon_ops` 未变化。
- 新增失败标记：`E25_STOP_ICON_PAYLOAD`、`E25_STOP_ICON_CODE`、`E25_STOP_ICON_TEXTURE`、`E25_STOP_ICON_CACHEFLUSH`、`E25_STOP_ICON_MPROTECT`。安装失败仍发生在三个回调槽写入之前或按既有顺序回滚，不写 Flash/持久化。

### 2. 图标辅助页（`icon_code.c`）

辅助函数 `e25_icon_helper(p, nv, mode)` 只通过 `p->obj` 的运行时基址调用原厂函数，无静态数据、无 libc 调用、无重定位；代码页 512 B。`mode 0/1` 表示 normal/selected 两态：

1. 若该态已就绪，直接返回动态 res_id；若本轮已失败，返回 0 让 blob 保留星标。
2. 在 `nv->icon_img[state*2]` 原位构造 8 B `ImageData`，初始化 0x20 B 清零参数块；调用 `CreateImageParam(96,66,7)` 与 `createImage`；要求返回非 0、`sys_getImageData` 非空、宽高恰为 96/66、动态 res_id 非 0/`0xffffffff`。
3. 取内部位图并锁定位图。锁定成功时始终解锁。像素指针为空时在解锁后回退；指针有效时，从页 4 起按状态偏移逐字节复制 12672 B，避免假定目标地址满足 32 位对齐。
4. 保持 `ImageData` 处于原构造地址，记录 res_id，置 ready/seen 位并递增创建计数。任一步失败先析构已构造的 `ImageData`，清零对象槽位，置 failed 位并递增 `icon_custom_fail`，不写 ready/id。
5. `mode 2`（blob 恢复路径）对已就绪两态调用 `ImageData::~ImageData` 并清零句柄，清除 ready 位、递增 `icon_custom_release`，同时清除 failed 位以便下次进入重试；`seen`、累计 create/fail/release 与最后 ID 保留用于日志。

`preview.c` 仅做最小接线：`paint_icon()` 在原有 `GEN_Icon` vtable/`place` 校验和放置后，若 `nv->icon_ops` 非 0 则调用 helper 取得当前态动态 ID，有效时替换为 `want`，否则保持原厂星标 `0x020cc117`/`0x020cc12f`。绑定时同时检查资源 ID 与缩放标志 0；`restore_icon()` 在置零矩形、恢复原厂 ID/标志并读回核对成功后调用 helper `mode 2` 释放动态 ImageData，再清除 `icon_saved`。因此：

- 正常失败回退：helper 失败/返回 0 时仍调用原厂 `GEN_Icon::setImage(star_id)`，菜单发布、文本、manager、保存守卫、槽恢复逻辑与旧版一致。
- 恢复/清理：退出、150 秒请求、错误清理和 owner 切换后的最终清理继续走原 `restore_icon()`；只有原厂 ID/标志读回成功后才释放动态图像，失败时保留图像不销毁。恢复掩码仍为 `0x2f`，动态 ID 恢复为原厂 ID。
- 图标失败不置 `m->icon_error`，避免把自定义图标失败误判成菜单/恢复失败；单独计数并由最终判定处理。

owner 更换若先于关闭回调，旧 widget 指针与图标快照可能被清掉。若新 owner 未绘制 ASTRO 图标即触发最终清理，旧动态图像可能无从经现有恢复路径释放。当前缺少旧 widget 生命周期证据，需在实机上核对这一事件顺序。

### 3. 日志与最终判定

`log_native()` 新增（八位十六进制）：

- `E25_NATIVE_ICON_OPS`：页 3 辅助入口地址
- `E25_NATIVE_ICON_CUSTOM_CREATE` / `E25_NATIVE_ICON_CUSTOM_FAIL` / `E25_NATIVE_ICON_CUSTOM_RELEASE`
- `E25_NATIVE_ICON_CUSTOM_SEEN` / `_READY` / `_FAILED`（bit0=normal，bit1=selected）
- `E25_NATIVE_ICON_CUSTOM_ID_NORMAL` / `_SELECTED`（最后创建的动态 res_id）

完整通过 `E25_PASS_NATIVE_MENU_STOCK_RESTORED` 除原有条件外，新增要求：`ICON_OPS != 0`、`CUSTOM_SEEN=3`、`CUSTOM_FAIL=0`、`CUSTOM_CREATE>=2`、`CUSTOM_RELEASE>=2`、`CUSTOM_READY=0`、`CUSTOM_FAILED=0`。若原厂菜单与槽恢复均成功但自定义图标未创建、失败或未释放两态，则输出 `E25_PARTIAL_CUSTOM_ICON` 并返回 2，仍不宣称本轮完整通过。

## 尺寸与预算审计

- blob：4004 → **4072 B**（+68 B），上限 4096 B，余 24 B；`e25_blob_start..e25_blob_end` 内 0 个重定位；动态段无 `TEXTREL`。
- 图标代码：`.text.e25icon` = **512 B**（`e25_icon_helper` 位于偏移 0，`icon_state` 紧随），远小于 4096 B 页。
- 图标纹理：**25344 B** 位于 ELF `.rodata.e25icon`；目标拷贝占 7 个 RW 页（28672 B 容量）。
- ELF：109432 → **137124 B**（+27692 B：纹理 25344 + 图标代码对象/节对齐/符号与构建产物变化）。
- 目标匿名映射：12288 → **45056 B**（+32768 B：1 代码页 + 7 纹理页；现有注入外壳未改变 unmap 行为，恢复后映射仍保留到目标进程结束/重启）。动态图像运行期另由原厂 ResourceManager 分配两帧像素缓冲（每帧约 12672 B 加内部对象）；菜单清理成功后释放。
- 未改变：`struct e25_marker` 3880 B、`struct e25_params` 56 B 及汇编参数偏移、原厂根/属性/manager 替身构造、回调槽恢复顺序与读回核对。

## 未证实假设与实机观察点

1. **格式 7 / RGBA4444 与 stride**：依据 `GEN_QRCode` 填色、`CreateImageParam` format 7 与 U3 OSD 解码推断；未实机确认 16-bit 线性缓冲、alpha 低 4 位、96 宽行 stride=192 及宽度按 16 对齐是否为硬性要求。若实际 stride/格式不同，像素可能错位/颜色异常，需依赖回退或实机日志判断。
2. **动态 res_id 在 GEN_Icon 路径的接受度**：`GEN_QRCode` 直接调用 Sprite 绑定；本实现使用既有 `GEN_Icon::setImage`，由原厂控件更新调用 `Sprite::setImage` / `ResourceManager::request`。未证实 `GEN_Icon` 更新路径的 `ResourceManager` 元数据查询对动态资源 ID 的返回值与静态资源完全一致。
3. **调用时序/线程/栈**：在渲染回调持 phase 锁时调用 `createImage`、`ImageData` 方法、内部位图锁/解锁与释放；假设这些原厂接口可在该回调上下文同步调用、堆内存与栈足够，且不会重入菜单回调或持锁阻塞。未验证失败/异常路径之外的堆耗尽行为。
4. **纹理 alpha 语义与颜色量化**：假设纹理为直通 alpha、非预乘；源图灰 160 量化到 9（还原 153）和 alpha 4-bit 量化（298/6006 改变、最大误差 8/255）在目标渲染中可接受。未验证原厂合成器是否预乘或对透明像素 RGB 有要求（填充列全 0）。
5. **布局缩放**：布局矩形仍为 91×66；96×66 纹理在控件内是缩放、裁切还是按图像尺寸居中未验证，多出的 5 个透明列可能带来轻微缩放/偏移。
6. **动态资源生命周期**：释放假设 `restore_icon()` 已把 `GEN_Icon` 资源 ID 恢复为原厂星标且读回成功；此时原 Sprite 可能仍持有旧动态图像的内部引用，按引用计数应保持存活，但 ResourceManager 动态项移除与在途请求的交互未实机证明。若释放导致异常，需停止并回退版本；失败时不会销毁图像。
7. **首帧可见性**：旧版星标首入不可见问题尚未实机解释；本版沿用同一 `GEN_Icon::setImage` 时序，自定义图标可能同样受首帧/刷新时序影响。实机需分别记录首次进入与重入画面。
8. **灰白分色与选中状态**：假设选中分类时控件分类缓存为 7 使 blob 选择 selected 纹理；未选/其它分类显示 normal 纹理。实机需确认两态切换、恢复原厂星标与全屏子页隐藏行为。
9. **最终判定严格性**：`E25_PARTIAL_CUSTOM_ICON` 表示菜单恢复但自定义图标未完成；若实测只有单态可用或某态 `CUSTOM_FAIL>0`，需按未完成记录并保留日志，不判完整通过。

## 主机验证命令与结果

```sh
python3 -B tools/e25_menu/make_icon_texture.py --check
cc -O2 -Wall -Wextra -Itools/e25_menu tools/e25_menu/test_lifecycle.c -o /tmp/test_lifecycle_r12
/tmp/test_lifecycle_r12
python3 -B -m unittest discover -s tools/e25_lifecycle_model
python3 -B -m unittest discover -s tools/e25_log_check
python3 -B -m unittest discover -s tools/e25_menu -p "test_native_publish_contract.py"
sh tools/e25_menu/build.sh /tmp/e25new /Users/penn/Documents/Codex/2026-12-25/new-chat/work/a7m3-403/extracted/rootfs_lib
```

结果：纹理检查 OK（25344 B）；C 12 组通过（新增 `E25_ICON_4444_PASS` 覆盖 4-bit 量化、边界保护、两态摘要）；Python 25+14+11=50 项通过（新增纹理源一致性、padding/量化/摘要、helper 星标回退/释放/重试与 seen 契约）；两次独立重建 SHA256 一致；`tests/e25_menu/e25_preview.elf` 与 `SHA256.txt` 已更新；旧原生星标 ELF 备份哈希核对通过。未连接相机、未生成实机日志。
