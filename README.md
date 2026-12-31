# A7M3 Astro Mode

Sony α7 III (ILCE-7M3) astrophotography research.

面向索尼 A7M3 天文摄影的功能研究：14-bit B 门 RAW、天文暖色显示、机内 ASTRO 菜单，以及后续 RAW 空间滤波和延时测光改进。

**唯一目标机型及固件：A7M3（ILCE-7M3）4.03。** 后续开发、验证与发布均以该版本为基准。

## 项目进度 · 2026-12-30

| 功能 | 状态 |
| --- | --- |
| 14-bit B 门 RAW | R4 实拍 9/9 张 ARW 达到有效 14-bit 存储精度（真实低位、ROI GCD=1）；上游 R3 v3.6.0 Scheme A 对照与 M3 4.03 静态补证完成（存在同构前置点，尚未移植）；ADC/动态范围、长期稳定性、LENR 回落、OFF 后 RAW 与 RTOS 同步仍待验证 |
| 暖色显示 Mode 1 / Mode 2 / 亮度 | 独立实机验证通过；Mode 1 全屏红、Mode 2 仅 UI 红（取景/回放/放大原色）、MED/HIGH 实机通过；两种模式直接切换受既有限制，需经 OFF 再切换 |
| 暖色显示 EVF | EVF 保持原色；EVF 暖色物理后端已放弃（2026-12-29 机主决定），不再列为验收项 |
| ASTRO 机内菜单 | 多轮实机整机交互调试通过（右键/Apply 确认、Mode 1/2 MED/HIGH、校准着色、OFF 恢复、约 150 秒限时恢复、波轮/半按/MENU/双向入口、重入配置保留、双槽/文本/图标恢复）；当前构建为**原生第七分类两项菜单原型**（`Astro Mode` OFF/ON 固定 Mode 2 MED + `14-bit Bulb` OFF/ON TEST），待实机验证；中央键映射与星标首入仍待 |
| ASTRO 原创图标 | 望远镜/四角星两态已按动态纹理接口接入原生第七分类槽（96×66 RGBA4444，失败回退原厂星标），随当前 ELF 一起打包，待实机验证 |
| RAW 空间滤波（吃星） | 上游 PR #37（Open）与 `star-divine` PoC 已对照；M3 4.03 完成 S4 离线定位与可行性（首选 Lim28：源 `0x64689e01` → 副本 `0x64689db8`，中等可行），尚未实机；下一步只读探针 + 单字节 A/B/A |
| 只读诊断探针 | P1 只读探针已构建并获独立 Codex 复审放行（条件：先做全程空闲能力诊断）：`tests/m3_ro_probe/m3_ro_probe.elf` 15,312 B，SHA256 `8d5253c9…`；P2（RTOS/内核/记录/冷启）缺合格只读来源，如实未确认 |
| 间隔拍摄测光 Bug | 静态深度分析完成（RTOS 计时递增/重装分支与区间计数通知已定位；定时→每帧 AE 取值链未闭合）；待实拍复现及逐帧数据 |
| 静态补证收口 | Stage3（backup/电源/MENU/CamShadow）、E26 执行链、14-bit B 门（g/LENR/Q 表）、吃星 CamShadow（168 项 + 73 项 subsystem-0xd 全枚举）静态补证 3 轮已完成；E27 闸门保持关闭 |

E25 原生第七分类（原厂星标方案，参考 forchen86/A7M3-Extension-Menu）最新进展：`--discover` 只读发现通过；`8b25b8e9…` 的 `--menu-smoke` 通过（`E25_SMOKE_STOCK_RESTORED`，星标持续可见、不卡死）；全模式进入第七类 ASTRO、两行 `Astro Mode` / `14-bit Bulb` 显示与导航正常，但**从 ASTRO 页按 MENU 退出仍冻结**（第七页出现前退出正常），正在用 `4c8b2eff…` 的 `--close-no-labels` / `--close-stock` 二分诊断；选中态星标（`0x020cc12f`）在 `68bd9114…` 待实机验证。操作步骤与判读见 [E25 操作手册](docs/A7M3_403_E25_OPERATION_MANUAL.md)，验收标准与历史记录见 [E25 设备验收文档](docs/A7M3_403_E25_DEVICE_TEST.md) 与 `research/a7m3-403/E25_*`。设备端 ELF 不随仓库分发。

## 三阶段路线图

| 阶段 | 目标 | 状态 |
| --- | --- | --- |
| 1 · V0.1 运行时原型 | ASTRO 菜单、14-bit B 门、暖色显示与设置联动 | 核心功能已有实机证据（E25 交互与显示后端验证、14-bit B 门 R4）；原生第七分类 + 原创图标原型待实机，E26/E27 未验收 |
| 2 · V0.5 SD 卡辅助运行 | 手动启用、SD 卡功能与配置、原生第七分类菜单、长时间摄影 | 主机侧设计与模型完成（配置/故障注入/长会话状态机/尺寸预算/实机验收计划，见 [阶段二主机索引](research/a7m3-403/STAGE2_HOST_OFFLINE_INDEX.md)）；实机未开始 |
| 3 · V1.0 完整机内持久化 | 不依赖 SD 卡的功能可用性、配置保存、冷启动一致性及故障恢复 | 配置研究、备份复核与主机模型已有初步证据；完整机内方案尚未验证 |

第一阶段仍优先完成 E25 菜单整体验收与 E26/E27 拍摄功能验收。第二阶段恢复为独立的 V0.5 里程碑：面向长时间天文拍摄，接受冷启动后手动启用，无需将自动启用作为发布条件。第三阶段可独立研究，不阻塞 V0.5。

### 上游对照与固化研究

- [A7R3 RAM Extension Menu](https://github.com/Kevin2651486613/a7r3-ram-extension-menu)：公开项目已有 SD 卡辅助运行、原生第七分类菜单与 RAW 校正旁路；v3.6.0 含 14-bit B 门 Scheme A 修复，PR #37（RAW correction bypass）为 Open。
- [star-divine](https://github.com/jimtjames/star-divine)：A7R3 3.10 RAW 校正旁路 PoC（5 个 DFE 校正参数单字节 RAM 覆写）。
- [A7R3 Custom Menu](https://github.com/CamCorePilot/a7r3-custom-menu)：部分自定义选项使用机内独立配置数据；菜单功能验收与安装、故障恢复验收须分别判断。
- A7M3 4.03：本地用户态主要组件为 ARM32、小端、EABI 5，与 R3 公开平台信息相近；原厂测光设置退出菜单及正常休眠后保留。
- 阶段二主机侧：SD 配置格式/写入协议、卡场景与故障注入测试、长会话状态机（L01–L09）、挂载环境静态查证、ELF 兼容矩阵、第七分类差距与最小设计、尺寸预算（blob 4024/4096 B 起，现原生原型 4072 B）等；未验证真实 SD 卡存储或机内加载，写卡排空/可协调窗口证据不足，配置保存维持只读或 RAM 暂缓。
- 下一步：机主实机测试（见 [A7M3 实机测试队列](docs/A7M3_TEST_QUEUE_2026-12-30.md)：E25 原生菜单+图标、M3 只读探针全程空闲能力诊断）；E25 整体验收后复核 E26/E27 闸门（当前关闭）；Lim28 单字节 A/B/A 离线分析包已就绪（`tools/lim28_ab_analysis/`），待只读探针与单独授权；阶段三静态补证 3 轮已收口。
- 新项目 [a7r3-astro-mode](https://github.com/p4insh11/a7r3-astro-mode)：A7R3 3.10 天文摄影研究，初始规划（能力矩阵、v0.1 范围、里程碑）已发布，待 M3 收口后启动。

空间滤波、延时测光与定时 B 门作为后续功能研究，不阻塞当前核心路线。

### 各阶段验证概览

| 阶段 | 已有证据 | 主要缺口 |
| --- | --- | --- |
| V0.1 | 14-bit B 门首批 9/9、两种暖色模式、MED/HIGH、LCD/EVF 分离；E25 交互/显示后端与恢复实机证据、E25 C/Python 主机回归；原生第七分类 + 原创图标主机原型 | E25 原生原型实机验收、E26/E27 整体验收、中央键映射、星标首入 |
| V0.5 | R3 上游对照、SD 配置/长会话/卡故障主机模型与回归、ELF 兼容矩阵、挂载环境与尺寸预算、V0.5 实机验收计划 | 实际 SD 卡兼容性、冷启动后手动启用、写卡排空与协调、长驻 |
| V1.0 | 19/19 逻辑备份校验、原厂配置分析、普通休眠保留设置、主机配置/恢复/稳定性模型 | 精确保存时机、正常冷启动对照、机内功能及故障恢复 |

以上仅按证据类别报告，不设缺乏统一权重的工程百分比。逐项验收状态见[详细进度](docs/A7M3_403_V1_ROADMAP.md#细分验收进度)。

## ASTRO 菜单设计

当前原生第七分类两项菜单原型（`Astro Mode` OFF/ON 固定 Mode 2 MED；`14-bit Bulb` OFF/ON TEST），交互沿用原厂分类/页/行模型：

- 天文模式 OFF / ON：ON = LCD UI 暖红、取景画面原色、EVF 保持原色；OFF = 原厂恢复。
- 14-bit B 门：OFF / ON（当前菜单端仅模拟提交验证）。
- 亮度固定 MED（不设单独选项）；EVF 保持原色（不设暖色选项）；旧版四字段页面与 Apply 行在原生原型中已移除。
- 暖色显示关闭时从属项置灰等联动为历史设计目标；原生两项原型仅保留天文模式与 B 门 TEST。

## 研究资料

[开发路线](docs/A7M3_403_V1_ROADMAP.md) · [E25 操作手册](docs/A7M3_403_E25_OPERATION_MANUAL.md) · [E25 实机验收规格](docs/A7M3_403_E25_DEVICE_TEST.md) · [M3 只读探针说明](research/a7m3-403/M3_RO_PROBE_BUILD.md) · [实机测试队列](docs/A7M3_TEST_QUEUE_2026-12-30.md) · [间隔测光家庭复现协议](docs/A7M3_403_INTERVAL_METERING_REPRO.md) · [阶段二主机索引](research/a7m3-403/STAGE2_HOST_OFFLINE_INDEX.md) · [图标预览](assets/astro_icon/astro-icon-preview.png)

- [全部实验与验收文档](docs/)
- [研究记录与数据分析](research/)
- [测试记录](tests/)

历史实验文件保留原有结论；项目当前状态以本页为准。

## 注意事项与致谢

目前属于实验性研究，**不是可直接安装或刷写的固件，也没有发布持久化版本**。不分发原厂固件、完整设备存储镜像、序列号、校准数据或原始照片。

感谢 Kevin2651486613 的 A7R3 RAM Extension Menu、CamCorePilot 的 A7R3 Custom Menu、jimtjames 的 star-divine PoC、ma1co 的 Sony-PMCA-RE 及相关社区贡献者提供的研究基础与讨论。各上游项目保留其原有许可证。
