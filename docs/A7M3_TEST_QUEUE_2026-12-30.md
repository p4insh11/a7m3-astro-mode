# 机主实机测试队列 · 2026-12-30 晚

本日晚间待测项（均 RAM-only、可逆、不写 Flash、不持久化；设备端 ELF 不随仓库分发，见本机 `tests/`）。

> **顺序与隔离**：E25 原生菜单原型与 M3 只读诊断探针分属不同实验，**每次开机只做一项**；先正常关机再开机清除上次 RAM 状态。不要在同一次开机里叠加运行。E25 会向 `im.elf` 注入原型（含图标/菜单），只读探针只做 `O_RDONLY` 采样；两者不要同时运行。

## 待测 1 · E25 原生第七分类两项菜单 + 原创望远镜图标（优先）

- 产物：本机 `tests/e25_menu/e25_preview.elf`（137,124 B）
- SHA256：`4eebab10fcd5daad57bf33a5525da4a516cd971041aa48b1e3bf57fb00f2d742`
- 详细验收规格（必读）：[A7M3_403_E25_DEVICE_TEST.md](A7M3_403_E25_DEVICE_TEST.md)
- 要点：正常关机重启 → 确认 `/tmp_network` 为 tmpfs 且 `/tmp_network/e25.state` 不存在 → 核对哈希 → `push` 到 `/tmp_network` → `shell` 后台运行（150 秒窗口；约 220–250 秒后 `pull /tmp_network/e25.log e25.log`）。
- 观察：第 6 类右（或第 1 类左回绕）进入最右 **ASTRO** 第七分类；第七槽原创灰色望远镜/四角星、选中变白（失败回退原厂星标并标 `E25_PARTIAL_CUSTOM_ICON`）；单页两行 `Astro Mode` / `14-bit Bulb`；`Astro Mode` ON 退出 MENU 等 8–10 秒看 LCD UI 暖红、取景与 EVF 保持原色；重入切 OFF 等恢复；`14-bit Bulb` 只做 TEST 切换（不应真实曝光/写卡）。
- 停止规则：出现 `E25_STOP_*`、`E25_RESTORE_UNCONFIRMED*`、`E25_NATIVE_CACHE_UNCONFIRMED`、`E25_NATIVE_VERIFY_FAIL`、`E25_MENU_ERROR`、`E25_MENU_ICON_ERROR`、`E25_HOOK_CHANGED`、菜单/取景异常或意外重启 → 立即停止交互、保留日志、正常关机重开确认原色；同一开机不重跑。
- 取回的日志先交 Codex 解析（原生格式，旧 `tools/e25_log_check/check.py` 不适用），再更新验收矩阵/文档。
- 关键通过标记：`E25_PASS_NATIVE_MENU_STOCK_RESTORED`（两态自定义图标创建并释放成功、`E25_NATIVE_ROOT_STOCK=E25_NATIVE_MANAGER_STOCK=E25_NATIVE_SLOTS_STOCK=1`、`E25_NATIVE_LABEL_MASK=0`、`E25_RESTORE_MASK=0000002f`、`E25_NATIVE_ICON_CUSTOM_SEEN=3`、`E25_NATIVE_ICON_CUSTOM_FAIL=0`、`CREATE/RELEASE>=2`）。

## 待测 2 · M3 只读诊断探针 · 第一轮全程空闲能力诊断（Item 58）

- 产物：本机 `tests/m3_ro_probe/m3_ro_probe.elf`（15,312 B）
- SHA256：`8d5253c952324795901a20f454bb809cd12029288e49bc43181c772f1a91c9ce`
- 详细步骤与判定（必读）：[M3_RO_PROBE_BUILD.md](../research/a7m3-403/M3_RO_PROBE_BUILD.md) 「后续实机取证」节
- 本轮只做**全程空闲的能力诊断**：不碰菜单、不按快门、不改任何设置；缺字段即安全退出。
- 主机侧生成 staging 输入：
  ```sh
  cd /Users/penn/Documents/Codex/2026-12-25/new-chat/a7m3-astro-mode
  (cd tests/m3_ro_probe && shasum -a 256 -c SHA256.txt)
  python3 tools/m3_ro_probe/stage.py tests/m3_ro_probe/m3_ro_probe.elf tests/m3_ro_probe/SHA256.txt > /tmp/m3-stage-input.sh
  ```
- 把 `/tmp/m3-stage-input.sh` 经**已获准且能把 shell 标准输入传进去**的通道送入（脚本会把 Base64 载荷流式写入已验证的 `/tmp_network` tmpfs 私有目录并核对哈希，再以 158 秒外部看门狗运行探针）。若现有工具只能按绝对路径推送、传不了 stdin，停在这一步并告知 Deep。
- 预期结果：相机 3.0.27 内核很可能缺 `/proc/*/smaps` 的 `VmFlags`，探针会记录 `M3_UNCONFIRMED smaps_unavailable`/`vmflags_unavailable` 并退出——**这是预期能力诊断结果**，记录 `M3_STAGE_PATH`、`M3_STAGE_EXIT` 与退出状态即可结束该轮。
- 若正常出现 `M3_BEGIN` → `M3_STOCK_PRE` → 心跳 → `M3_STOCK_POST` → `M3_END_READ_ONLY`：记录主机单调时间与探针 tick 对应关系后回报，第二轮（空闲采样负载确认 + 原厂动作窗口采样）另行授权。
- 取回：原 tmpfs 仍可见时 `pull <M3_STAGE_PATH>/m3ro.log m3ro.log`，主机运行 `python3 tools/m3_ro_probe/check.py m3ro.log`；连同退出码/控制通道输出发回。
- 任何失配、卡顿、停止标记或时限到达：结束动作、保存退出状态与日志。

## 本晚不开放的项（避免误操作）

- **E26/E27 真 14-bit B 门 RAW**：E27 闸门关闭（RTOS 同步/捕获状态证据未确认）；需 E25 原生版整体通过 + E26 双项评审 + 机主授权后再做。
- **吃星 Lim28 单字节 A/B/A**：静态排除尚不足（写回风险需只读探针先证无读副作用）；离线指标工具与记录包已就绪（`tools/lim28_ab_analysis/`，[S4_LIM28_AB_PACKAGE.md](../research/a7m3-403/star_eater/S4_LIM28_AB_PACKAGE.md)）；待探针证据与单独授权。
- **原厂基线采集**（若尚未做）：可按 [A7M3_403_STOCK_BASELINE_CAPTURE.md](A7M3_403_STOCK_BASELINE_CAPTURE.md) 在空闲时补采，与上述实验分开开机。

## 记录模板

| 项 | ELF SHA256 | 结果（PASS/PARTIAL/UNCONFIRMED/FAIL） | 日志/证据文件 | 备注（观察、按键映射、异常） |
| --- | --- | --- | --- | --- |
| E25 原生菜单+图标 | `4eebab10…` | | | |
| 只读探针能力诊断 | `8d5253c9…` | | | |
