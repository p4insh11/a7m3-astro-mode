# a7m3-astro-mode

Sony ILCE-7M3 4.03 / 4.04 astrophotography firmware research, with ILCE-7RM2 4.01 as a comparative target.

索尼 A7M3 天文摄影固件研究。目标是尽可能保留 RAW 信号，通过可逆 RAM 实验研究 14-bit B 门、空间滤波和其他可选 RAW 后处理。

## 当前状态 — 2026-12-27

已完成 [A7M3 4.03 原厂暗场基线](research/a7m3-403/baseline/README.md)：普通曝光为 14-bit 存储精度，B 门为 12-bit（4 DN 步长）；3.2→4 秒的同位置像素抑制具有强实测证据。4.03 实机完整逻辑 Flash 已备份并完成传输校验；其 av-cam.bin 与 4.04 原厂更新包逐字节一致，静态候选已在 4.03 镜像上复验通过，R2 实机只读探针已返回 STOCK_MATCH（96/96 字节），模块主动退出；USB 会话交接时 uptime 连续且 tmpfs 文件保留；R4 后用户提供的 9 张 B 门 ARW 均为 14-bit 标签且原始码值 GCD=1，首批实拍有效存储精度验证通过；同一内核会话 PATCH_OK / RESTORE_OK 均通过 96 字节 readback，实际 RTOS 并发、恢复后的 ARW、ADC/动态范围及稳定性仍待验证。

| 方向 | 状态 |
| --- | --- |
| A7M3 4.03 / 4.04 14-bit BULB | 4.03 R4 首批实拍有效 14-bit 存储精度 PASS（9/9）；4.04 仅静态相同，未实机验证 |
| A7M3 RAW 空间滤波 | S3：DFENR RAM 覆盖/恢复通过，24 张实拍仍有空间截断特征；暂停等待上游 Issue 21 |
| A7R2 4.01 14-bit BULB | 同源枚举映射已定位，控制分支不同，独立移植待研究 |
| Minimal RAW / true RAW | 未实现 |
| 延时测光 | M1：命令映射及原厂空闲状态探针 PASS，待实拍曝光序列 |
| 天文红屏 | Mode 1（LCD 全屏红、EVF 原色）D17/D18 实机验证；Mode 2（LCD UI 红、取景及照片原色、EVF 原色）U15/U16/U17/U20 功能验收 PASS，U20 原色恢复 STOCK_PAIR_OK；25% 低档淘汰。长期驻留、唤醒、菜单集成仍待验收。详见 [显示研究](research/a7m3-403/astro_display/README.md) 和 [U20 验收](docs/A7M3_403_MODE2_ACCEPTANCE.md) |
| 机内扩展菜单 | E2 四状态只读 PASS，已验证六分类根节点及属性描述符；下一步原创 Astro Mode 菜单原型，未修改菜单 |
| 定时长曝光 | 待研究，独立任务 |

**不是可安装的补丁或可刷写固件。** 不要向相机写入 R0 清单中的数据。实机映射、长曝降噪回退与 RTOS 同步均未验证。原厂基线采集可以先进行。

## 使用入口

- [Mode 2 功能验收结论（U20）](docs/A7M3_403_MODE2_ACCEPTANCE.md)
- [E2 + U20 实机验证手册](docs/A7M3_403_E2_U20_COMBINED_TEST.md)

- [U12 LCD / EVF 分离冷启动只读测试](docs/A7M3_403_U12_PANEL_STATE_TEST.md)

- [4.03 R4 14bit B 门实拍数据报告](research/a7m3-403/r4_raw/README.md)
- [4.03 R4 实验手册](docs/A7M3_403_R4_EXPERIMENT.md)
- [4.03 实机备份及 4.04 差异报告](research/a7m3-403/DUMP_COMPARISON.md)
- [4.03 R1/R2 实机运行时报告](research/a7m3-403/R1_RUNTIME_PREFLIGHT.md)
- [4.03 R1 Windows 只读预检](docs/A7M3_403_R1_PREFLIGHT.md)
- [4.03 静态候选](patches/bulb14/candidate_manifest_403.json)
- [R0 中文验证手册](docs/BULB14_R0_VALIDATION.md)
- [候选修改及签名](patches/bulb14/candidate_manifest.json)
- [A7M3 研究日志](research/a7m3-404/notes/RESEARCH.md)
- [A7R2 研究日志](research/a7r2-401/notes/RESEARCH.md)
- [A7R2 1.00 Windows 备份手册](docs/A7R2_1.00_DUMP_WINDOWS.md)
- [A7R2 固件历史](research/a7r2-401/notes/RAW_FIRMWARE_HISTORY.md)
- [跨机型 BULB14 分析](research/cross-model/BULB14_RESEARCH.md)
- [4.03 S2 吃星只读测试手册](docs/A7M3_403_S2_STAR_EATER_TEST.md)
- [4.03 独立空间滤波研究](research/a7m3-403/star_eater/README.md)
- [D13 实拍数据分析结果](research/a7m3-403/d13_raw/README.md)
- [D17 LCD 全红／EVF 原色测试（Windows）](docs/A7M3_403_D17_LCD_RED_TEST.md)
- [D16 LCD 独立色彩标记测试（Windows）](docs/A7M3_403_D16_LCD_MARKER_TEST.md)
- [D15 原厂校准表来源测试（Windows）](docs/A7M3_403_D15_PROFILE_TEST.md)
- [D14 休眠及显示设备状态验证](docs/A7M3_403_D14_DISPLAY_SPLIT_TEST.md)
- [D13 红屏实拍数据隔离验证](docs/A7M3_403_D13_CAPTURE_ISOLATION_TEST.md)
- [D12 完整原厂红屏验证](docs/A7M3_403_D12_NATIVE_RED_TEST.md)
- [D11 原厂显示加载标记](docs/A7M3_403_D11_NATIVE_MARKER_TEST.md)
- [D10 原厂矩阵源加载实验](docs/A7M3_403_D10_NATIVE_RED_TEST.md)
- [D9 显示状态只读验证](docs/A7M3_403_D9_DISPLAY_STATE_TEST.md)
- [D8 正常拍摄状态一次性红屏验证](docs/A7M3_403_D8_NORMAL_RED_TEST.md)
- [D7 转置矩阵红屏验证](docs/A7M3_403_D7_TRANSPOSE_TEST.md)
- [D5 红色通道及正常模式交接验证](docs/A7M3_403_D5_CHANNEL_TEST.md)
- [D4 VPH 硬件红屏实验手册](docs/A7M3_403_D4_VPH_RED_TEST.md)
- [D3 VPH 寄存器只读测试手册](docs/A7M3_403_D3_VPH_READ_TEST.md)
- [D2 低亮度红屏实验手册](docs/A7M3_403_D2_RED_TEST.md)
- [D1/M1 双方向 Windows 验证手册](docs/A7M3_403_D1_M1_TEST.md)
- [天文红屏 D1](research/a7m3-403/astro_display/README.md)
- [延时测光 M1](research/a7m3-403/interval_metering/README.md)
- [Issue 21 空间滤波研究摘要](research/STAR_EATER.md)
- [RAW 实测矩阵](tests/test_matrix.csv)

## 后续研究顺序（2026-12-27）

1. [U16 快速组合验收](docs/A7M3_403_U16_FAST_UI_TEST.md)：Mode 2 功能验证通过，真实已有照片的回放由 U20 补齐；检测至写入后采样约 1.3–1.6s。
2. [U17 亮度调节](docs/A7M3_403_U17_UI_BRIGHTNESS_TEST.md)：Mode 2 三档生效，25% 因字体过暗剔除；[D18 全屏红高档验证](docs/A7M3_403_D18_LCD_BRIGHTNESS_TEST.md) LCD 寄存器验证通过，EVF 工作矩阵原厂，硬件读取因配置 idx6 守卫跳过；用户确认恢复。必要时另研究 LCD 背光，EVF 保持原色。
3. [机内扩展菜单 E1](research/a7m3-403/extension_menu/README.md)：E1 四状态数据已定位活跃六分类根候选；[E2+U20 合并测试](docs/A7M3_403_E2_U20_COMBINED_TEST.md) 实机 PASS；U20 原色恢复通过，E2 完整采集。整合天文显示和 14bit B 门。
4. 延时测光 BUG：复现、定位、修复。
5. RAW 空间滤波：暂缓，等待上游 Issue #21 新证据。

## 本地资料布局

将自行合法取得的固件组件放在未受 Git 跟踪的 `local/firmware/a7m3-404/av-cam.bin` 和 `local/firmware/a7r2-401/av-cam.bin`。将参考项目的固定提交克隆至 `local/a7r3-ram-extension-menu`。不随仓库分发固件或第三方二进制。

```sh
python3 tools/verify_candidate.py local/firmware/a7m3-404/av-cam.bin local/a7r3-ram-extension-menu/src/kmod/a7r3_bulb14_data.h
```

原始单张、B 门 ARW 分组放入 `captures/`；电脑安装 NumPy、rawpy 后运行 `python3 tools/analyze_arw.py captures --out raw_stats.csv`。实际 RAW 数据不提交。

## 上游参考

- [A7R3 RAM Extension Menu](https://github.com/Kevin2651486613/a7r3-ram-extension-menu)，参考提交 `1709ae76035cebea768e862f8745dee37fcf5da5`。
- [Issue #21 — RAW spatial filtering](https://github.com/Kevin2651486613/a7r3-ram-extension-menu/issues/21)。

第三方项目保持其原有许可证；本仓库没有复制其源码树或二进制。原厂固件、完整 Flash/Dump、序列号、校准数据以及拍摄原始文件保持在本地。历史日志保留当时的结论，后续进展以当前状态及 R0 手册为准。
