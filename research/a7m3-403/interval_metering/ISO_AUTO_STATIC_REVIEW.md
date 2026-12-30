# 4.03 A 档日转夜 · 自动 ISO 静态复核

复核本地 4.03 `libObj.so`（SHA-256 前缀 `14280d24`）、`av-cam.bin`（`e1b0f84e`）及同批 `viewUnified` 文件。以下字符串位置为**文件偏移**，数字命令见 [M0/M1](README.md)。

| 环节 | 本地观察与限制 |
| --- | --- |
| ISO 范围 | `viewUnified4.so` 从 `0x24dbd1` 有 `ISO_AUTO`、`ISO_AUTO_MIN`；`viewUnified2.so+0x72394b` 有 `MDT_0014_07_ISO_AUTO_MINMAX_EV_STEP`。`libObj+0xe37d28` 起分别引用 `PARAMID_ISO_SPEED_RATE_MAX_SET`、`PARAMID_ISO_SPEED_RATE_MENU_STD_RANGE_MIN_SET/MAX_SET` 及对应 ACT；`av-cam+0x9c89ba` 校验日志标出 `IsoSpeedRateMax`。这些是命名键/候选，尚未证实数字键或菜单上下限各自如何抵达逐帧限幅。 |
| ISO AUTO 最小快门 | `libObj+0xe625ad` 起有 MODE、NUMER、DENOM 的 DATA 键；`+0xe5604b` 引用 `MSGID_SET_ISO_AUTO_MIN_SHUT_SPEED_CMD`，RTOS `+0x9c5f8f` 有对应诊断。这个独立设置影响快门/ISO 交接的测试条件，不能拿它当 30 s 最长曝光的证据。 |
| A 档、Tv 与 ISO 输出 | `libObj+0xf6c87a` 有曝光程序有效位及值，`av-cam+0x9c73c3` 有 `SET_ISO_SPEED_RATE`，`+0x9cf192` 有 `ISOAuto TH`。这些锚点尚未串成 A 档程序线、有效 Tv 硬限或最终逐帧 Sv。原厂 4.03 已有 30 s [实拍记录](../r4_raw/README.md)，未验证 A + AUTO ISO 下 30 s 必然是上限，或达到后才接管。1/3 EV 是待比对的 EXIF 网格（考虑标称 ISO 取整及跨档），不能从菜单 EV_STEP 名称推导实际自动曝光精度。 |
| 间隔与锁 | 已知 `0x030a` → `0x410f` 平滑设置，另有 `0x4133` 间隔执行、`0x40a8` AE 锁、`0x40d5` S1 AE 锁。命令块 `0x645ff774` 与候选逐帧消费者块 `0x6433dc40` 独立，SET 与 ACT 不等于消费者已更新。M1 只有空闲/事后快照。[静态分析](../INTERVAL_METERING_STATIC_ANALYSIS.md)和 [E26](../E26_EXECUTION_CHAIN_CLOSURE.md)列出缺失的锁释放、定时和逐帧关联。 |

优先区分正常 ISO 上限、Tv 仍可调、达到实际 Tv 边界且 ISO 仍有余量这三种情况。第三种若在持续变暗后保持曝光 EV，且普通单张在相同照度开始增加 ISO，最值得追查内置间隔的 AE 样本时效、锁/平滑状态或交接限制。HIGH/LOW 若只改变响应时间，优先考虑正常平滑；固定曝光补偿并复核是否已触顶可避免把编程目标偏移读成锁。若后续需要内部证据，要求分别对齐有效范围、实际提交 Tv/Av/Sv、锁与样本代际和帧时序，并独立审查授权。
