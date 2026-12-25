# a7m3-astro-mode

Sony ILCE-7M3 4.04 astrophotography firmware research, with ILCE-7RM2 4.01 as a comparative target.

索尼 A7M3 天文摄影固件研究。目标是尽可能保留 RAW 信号，通过可逆 RAM 实验研究 14-bit B 门、空间滤波和其他可选 RAW 后处理。

## 当前状态 — 2026-12-25

已完成 [A7M3 4.03 原厂暗场基线](research/a7m3-403/baseline/README.md)：普通曝光为 14-bit 存储精度，B 门为 12-bit（4 DN 步长）；3.2→4 秒的同位置像素抑制具有强实测证据。4.03 固件尚未 Dump，4.04 候选不可直接使用。

| 方向 | 状态 |
| --- | --- |
| A7M3 4.04 14-bit BULB | R0 静态候选：96 字节匹配 94 字节，六个半字、九字节改变；离线回滚通过，实机未验证 |
| A7M3 RAW 空间滤波 | 与 A7R2 同源长曝坏点校正等候选路径已定位，尚未证实为 Star Eater |
| A7R2 4.01 14-bit BULB | 同源枚举映射已定位，控制分支不同，独立移植待研究 |
| Minimal RAW / true RAW | 未实现 |
| 定时长曝光、延时测光 | 待研究，互为独立任务 |

**不是可安装的补丁或可刷写固件。** 不要向相机写入 R0 清单中的数据。实机映射、长曝降噪回退与 RTOS 同步均未验证。原厂基线采集可以先进行。

## 使用入口

- [R0 中文验证手册](docs/BULB14_R0_VALIDATION.md)
- [候选修改及签名](patches/bulb14/candidate_manifest.json)
- [A7M3 研究日志](research/a7m3-404/notes/RESEARCH.md)
- [A7R2 研究日志](research/a7r2-401/notes/RESEARCH.md)
- [A7R2 1.00 Windows 备份手册](docs/A7R2_1.00_DUMP_WINDOWS.md)
- [A7R2 固件历史](research/a7r2-401/notes/RAW_FIRMWARE_HISTORY.md)
- [跨机型 BULB14 分析](research/cross-model/BULB14_RESEARCH.md)
- [Issue 21 空间滤波研究摘要](research/STAR_EATER.md)
- [RAW 实测矩阵](tests/test_matrix.csv)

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
