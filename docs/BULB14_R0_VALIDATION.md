# Sony A7M3 4.04：14-bit B 门研究与实测手册（R0）

> 后续实机 4.03 Dump 已确认 av-cam.bin 与 4.04 逐字节相同，静态候选在 4.03 上复验通过；本 R0 文档保留历史状态，运行时两者仍未通过验证。4.03 下一步见 [R1 只读预检](A7M3_403_R1_PREFLIGHT.md)。

日期：2026-12-25。支持目标仅为 ILCE-7M3 4.04（已分析的固件构建；不可套用至 A7R III、A7R II、A7M3 其他版本）。

**发布级别：静态候选，尚未获准加载至相机。** 本包提供可校验、可逆的六半字候选修改清单及 RAW 实测工具，不提供可安装的 KO、固件 DAT 或 SD 卡启动包。没有实机、没有实测 ARW，所以不能宣称 14-bit 已解锁。

## 1. 已完成的技术证据

- 本机官方 Mac 更新包内部 DAT、FDAT、分区 CRC32 均已验证；对应型号 ILCE-7M3 4.04。
- RTOS av-cam.bin 18,449,784 bytes，SHA256：
  `e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7`
- 参考项目 Kevin2651486613/a7r3-ram-extension-menu，提交 `1709ae76035cebea768e862f8745dee37fcf5da5`，文件 `src/kmod/a7r3_bulb14_data.h`。参考源码 GPL，未复制或分发相机固件。
- R3 3.10 地址 0x6390bafe；M3 4.04 对应地址 0x6391c292，文件偏移 0x356292。96 字节 94 字节完全一致，唯二差异属于原有 BL 调用的位移。
- 模式映射：0x0b→0x37、0x35→0x38、0x4e→0x50、0x4f→0x51。M3 的调用目标 0x638e38d4 保持不变；其对应 8 个枚举均存在，返回相同枚举值（TBH 跳表），未证明实际 ADC 位深。
- 候选为六个 Thumb 半字、9 个改变的字节。已用 LLVM ARM 反汇编核对分支目标及保留调用；离线全镜像内存往返 SHA256 一致。篡改镜像、截短镜像、篡改参考数据均被拒绝。没有生成刷写镜像。
- M3 原厂 vmlinux 和 upm.ko 显示与 R3 相同 vermagic `3.0.27_nl-rt106+ SMP preempt mod_unload ARMv7 `；upm.ko 的 .gnu.linkonce.this_module 大小 0x13c。此为 ABI 相似证据，不代表兼容：模块符号、CRC、加载策略、MMU 与 RTOS 的指令缓存仍须实机检查。

## 2. 关键未解风险：长曝光降噪回退

M3 目标函数入口 0x6391c12c。当前块中：
- 0x6391c292: 原版把匹配条件跳至 +0x7f6 字节门控；候选改跳至 0x6391c2a0。
- 0x6391c29e: 原版跳转改为 NOP。
- 0x6391c2a8: 原版 +0x6390 非零即退出；候选跳至新的 +0x1b8 字门控。
- 0x6391c2ea: 原版读取 [r4+0x7f6]；候选读取 [r4+0x1b8]。
- 0x6391c2f0: 候选门控为零时直接进入模式映射，不再检查 +0x6390。

抽象条件（仅在前置条件满足且输入模式是四个指定值时成立）：

| +0x6390 | +0x7f6 | +0x1b8 | 原版映射 | 候选映射 |
|---|---|---|---|---|
| 0 | 0 | 任意 | 是 | 是 |
| 0 | 非零 | 任意 | 否 | 是 |
| 非零 | 任意 | 0 | 否 | 是 |
| 非零 | 任意 | 非零 | 否 | 否 |

0x6391ceec 确认为 +0x7f6 的字节写入点：调用 0x63dc3966 后将返回值标准化为 0/1 并写入。+0x1b8 也在其他 M3 函数内有读写（如 0x638e6f44、0x6393dbfc），但这些函数可能是不同对象，不能仅凭偏移相同确定是同一结构/语义。

R3 项目报告 LENR 开启恢复 12-bit。M3 尚不能保证该行为。因此未发布一键内核加载器。特意保留这道闸门，不把单纯 94/96 字节匹配当作硬件安全证明。

## 3. Mac / Windows：直接完成离线核对（不用连接相机）

需 Python 3.9+。项目根目录执行：

```sh
python3 tools/verify_candidate.py local/firmware/a7m3-404/av-cam.bin local/a7r3-ram-extension-menu/src/kmod/a7r3_bulb14_data.h
```

Windows PowerShell 使用 `py -3` 替代 `python3`，确保同样的相对文件结构或填写两份文件实际的绝对路径。

检查结果应包括：
- static_round_trip: PASS
- modified_byte_count: 9
- negative_tests: PASS
- runtime_preflight: NOT_RUN
- adc_raw_validation: NOT_RUN

任何 SHA/签名不一致均停止，不存在 --force。patches/bulb14/candidate_manifest.json 是实验修改清单，不是相机可刷写文件。不要将文件偏移当作物理地址，也不要用十六进制编辑器修改官方升级包。

## 4. 实机加载发布前的硬闸门（当前未通过）

R0 不要求连接相机。未来制作 R1 时须全部验证：
1. 相机 ProductInfo 与系统版本双重核验：ILCE-7M3、4.04、对应构建；不能误用 R3 安装器或 --force。
2. 通过已针对 M3 验证的只读服务终端取得 uname、版本、内存映射、导出符号与必要模块 ABI。不得绕过模块加载校验。
3. 对 M3 实机 RTOS 运行时映射及目标区域做安全只读验证，实际 96 字节与本构建的离线原始块一致，并确认区域生命周期。若不能安全读，停止。
4. 继续追踪 +0x1b8 与 +0x6390 对象和参数来源，确认 LENR ON/OFF、普通单张/连拍/静音的原生行为与回退逻辑。不能把 R3 的结论直接移植。
5. 明确 Linux 与 RTOS 核心的并发和内存一致性；仅 Linux stop_machine 不足以证明 RTOS 不在执行目标代码。必须具备正确的目标执行停顿/同步、指令缓存刷新机制与异常回滚；相机处于 M 档、空闲、无写卡、非曝光状态。
6. 仅临时 RAM，可恢复原始字节，禁止 Flash/NAND、固件更新、持久化启动入口；默认关闭，异常状态禁止继续；确认完整关机并重新启动后恢复。
7. 只允许单独 14-bit B 门候选启用，不同时修改空间滤波、曝光上限、菜单、测光或电子快门。

由于缺少目标实机，上述条件目前未完成。R0 的候选修改涉及运行时指令（不是零 .text 修改），即使不写 Flash，也仍可能导致相机挂起或拍摄故障；不能保证重启可恢复所有异常。

## 5. 先拍原厂基线 RAW（完全不需要补丁）

建议正常原厂机身操作。相机设置：
- M 档，机械快门，单张，未压缩 RAW，LENR（长曝光降噪）关闭，关闭静音拍摄。
- ISO 100；另做 ISO 800 组，分组独立分析。镜头盖/机身盖遮光，稳定温度。关闭自动曝光、禁止自动 ISO。
- 同一组比较 30 秒普通曝光与实际计时 30 秒 B 门。外置快门线间隔器可用于精准计时。不用原厂间隔模式或连拍。
- 暗场：每组至少 8 张，建议 16 张，温度相近；平场使用稳定连续光源和均匀渐变，设置不过曝，避免饱和/黑电平裁切和 PWM 波动。
- 文件放入 `captures/A01`、`captures/A02` 等相应文件夹。具体矩阵见 tests/test_matrix.csv。记录实际 ISO、快门、相机温度（如可得）、LENR、RAW 类型、快门方式和固件构建。按采集次序为文件编号。
- 不要先导入 PixInsight 做拉伸、黑电平扣除、去马赛克或转 FITS；直接保留 ARW。

## 6. 分析 ARW：避免把“14-bit 容器”当作“14-bit ADC”

在电脑（非相机）创建虚拟环境并安装依赖：

Mac:
```sh
python3 -m venv .rawvenv
source .rawvenv/bin/activate
python -m pip install numpy rawpy
python tools/analyze_arw.py captures --out raw_stats.csv
```

Windows PowerShell（在项目根目录）：
```powershell
py -3 -m venv .rawvenv
.\.rawvenv\Scripts\python.exe -m pip install numpy rawpy
.\.rawvenv\Scripts\python.exe tools\analyze_arw.py captures --out raw_stats.csv
```

脚本只读取 Bayer mosaic 原始整数，不做后处理，按 CFA 四个相位独立统计原值的 mod 2/4/8/16、占用码数、码间隔 GCD，并对同组相邻两帧计算差分统计。每组使用中央 1024×1024 区域；用不同 ROI 重复，避免遗漏局部差异。输出 CSV 可用 Excel 查看。
本机缺少 rawpy/numpy 且无 ARW，脚本只通过语法与参数检查，完整运行和解码结果未验证。

判定流程：
- 原厂普通 30s 与原厂 B 门先确认是否形成稳定可区分的码值格点/差分分布。12-bit 可能在 14-bit 域中表现为每四码一个格点，但具体编码、黑电平与通道缩放可能改变格点，不假定必然如此。
- 未来启用候选后，B 门与普通 30s 的有效码占用、差分残余、低位分布应在多张暗场和平场中趋近；同时检查读噪（配对差分标准差再除 sqrt(2)）、有效动态范围、饱和与线性。必要时做双解码器交叉验证并查传感器读出配置。不能以 EXIF 或文件大小作为有效 ADC 位深证明。
- 恢复原厂后必须再现原厂 B 门的分布，排除温度/曝光/ISO 漂移。
- LENR ON 回退需独立验收，暗曝光时间及文件写入行为正常。
- 只在 30s 全部通过后扩展到 120s/300s，以及星场实拍。出现黑帧、彩条、尺寸异常、无法写卡、无法结束曝光、死机或温度异常，立即停止使用候选；不要重复尝试。

## 7. A7R2 与空间滤波

A7R2 4.01 的同源模式映射位于 0x4388c68e，但上下游守卫、字段结构不同。R0 不适用 A7R2；待独立移植证据。Issue 21 的空间滤波原型是另外一个功能，不应混入本轮位深测试。保留未修改原厂基线用于以后 Star Eater 的 3.2/4 秒阈值及星场比较。

## 文件说明

- verify_candidate.py：离线候选核验、回滚模拟与负面测试。
- patches/bulb14/candidate_manifest.json：本次真实生成的地址、半字、签名和测试记录。
- analyze_arw.py：ARW 统计脚本（需实测）。
- tests/test_matrix.csv：分组拍摄清单；候选组必须等 R1 安全闸门通过后再拍。
- patches/bulb14/static_disassembly.txt：运行 LLVM 对候选代码反汇编的实际输出。
