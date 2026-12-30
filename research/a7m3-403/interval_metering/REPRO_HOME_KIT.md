# A7M3 4.03 · 间隔测光家庭工具包

[家庭复现协议](../../../docs/A7M3_403_INTERVAL_METERING_REPRO.md) 放在 `docs/`，便于与其他机主操作文档一起查找。今晚先拍 B0 恒定光、B1 内置间隔灯光阶跃、B2 同节奏外部单张。每条件两轮、每轮 12–20 张。优先留下每轮完整照片文件名与原始 EXIF、首帧、异常及相邻正常 ARW、阶跃两侧 ARW、设置截图和可对齐的光源事件时间线。若固定光下画面亮度变化而曝光设置稳定，追加 B6 固定曝光对照。

## 主机运行

从仓库根目录执行，路径按各轮实际目录替换。每轮复制 [模板](../../../tools/interval_metering_repro/templates/)，以同名 ARW/JPEG 表示同一张，分析优先取 ARW 的 EXIF 和配对 JPEG 的预览。拍摄目录保持原文件名、单轮无编号回卷。工具按自然文件名顺序统计，时钟倒退单独标记。

```sh
python3 tools/interval_metering_repro/analyze.py capture/B1-r1/frames \
  capture/B1-r1/events.csv capture/B1-r1/settings.json \
  --output capture/B1-r1/analysis

python3 tools/interval_metering_repro/analyze.py capture/B2-r1/frames \
  capture/B2-r1/events.csv capture/B2-r1/settings.json \
  --compare-summary capture/B1-r1/analysis/summary.json \
  --output capture/B2-r1/analysis
```

用 `--no-preview` 快速跑 EXIF。可加 `--light-csv path/to/light.csv`，表头为 `monotonic_s,light_ev`。光度填同量程的相对 EV（如固定光度计读数的 `log2(lux)`），阶跃前后分别取数；工具用时间窗中位数之差替代标称幅度。手机秒表只提供时间读数。把内置和外部的两组对照分别运行，`--compare-summary` 比较自动标记，曝光模式、光变幅度、采集完整度与真实节奏由人核对。

`events.csv` 每个实测点一行。例如：

```csv
monotonic_s,event,amplitude_ev,filename,uncertainty_s,notes
1000.250,start,,,,秒表 00:00.25
1010.000,step,+3.2,,0.18,第二灯打开，秒表 00:10.00
1012.127,frame,,DSC01235.ARW,0.15,画面秒表 00:12.127
1035.100,end,,,,秒表 00:35.10
```

- `lighting` 取 `constant` 或 `step`，后者须有至少一条带非零幅度的 `step`。不确定度留空时取设置中的 `clock_uncertainty_s`。将实际请求节奏（秒）填进 `requested_interval_s`，拍摄方式填 `internal` 或 `external`。
- `clock_anchor` 可用 `{"camera_clock":"2026:12:30 20:00:00.250","monotonic_s":1000.250}`。以同一帧的 EXIF 与画面时钟读数换算成锚点。逐帧 `frame` 事件优先；若锚点和逐帧事件都缺，工具仍能分析 EXIF 帧间隔和恒定光 EV。阶跃计算按时间戳近似曝光起点，用曝光时长排除可能跨越阶跃的前一帧。手工事件误差、锚点误差和秒级 EXIF 量化都可使边界不确定。出现编号断点、不可信时间或节奏异常时，精确滞后帧数可为空。
- `frames.csv` 含相机时间、对齐来源、不确定度、EXIF、帧间隔、EV 和 ROI。 `tv_s` 为秒、`av_f` 为 f 值。 `summary.json` 保留事件、阶跃响应和标记。 `report.md` 用于人工核查时间序列、首帧和候选耦合。输出使用新目录。分析只读取输入文件。

## 验证与实机待补

系统 Python 3.9 和 macOS `sips` 已跑通。首版 8 项新增测试覆盖合成小端 ARW/TIFF、大端 JPEG EXIF、恒定光离群、阶跃响应与时间不确定性、快门路径对照、缺帧/时钟倒退、EXIF-only、无效输入和真实 `sips` JPEG 转换。E26 capture model（11）、E27 RAW validation（11）、E30 call probe（10）和 M3 只读夹具（17）共 49 项既有离线回归通过。M0/M1 反汇编脚本需要系统未提供的 Capstone，本次沿用已记录的静态结果。

JPEG 与可被 `sips` 打开的 ARW 可提供显示亮度，工具将长边缩至最多 640 像素、转换 BMP，再按归一化 ROI 算加权 luma 中位数（0–255）。ARW 渲染值受系统色调处理影响，JPEG 也受白平衡和风格影响。仅比较同渲染来源、方向和相同区域，避开黑白剪裁。解码失败则保留该帧的 EXIF 分析，ROI 留空。 `--rawpy` 仅在主机已有 rawpy 时可选，用可见 RAW 区域中黑电平校正的绿色感光点中位数，单位 DN。该路径及真实 Sony ARW 尚待用机主样本验证，合成夹具不含 Sony 像素数据。

仍需原厂 4.03 的重复序列和实拍光变/帧时序，才能判断是否有可复现异常。M1 的事后读数无法给出逐帧锁、AE 代际或写回执。本次工作为主机离线开发，没有连接相机、执行设备操作、写 Flash 或发布推送。

## 机主症状更新 · A 档日转夜 ISO 停滞

今晚先做 [ISO 最小实验](../../../docs/A7M3_403_INTERVAL_METERING_REPRO.md#iso-卡住最小实验)。第一组约 5–6 分钟、8 张，必要时补到 10 张；只有出现疑点才加 5–6 张普通单张临界对照。用稳定直流灯分档变暗约 4–6 EV，光变放在曝光之间，给 Tv 到达长端后保留 ISO 余量。已定位 ISO 范围和最小快门的命名键，但 30 s 后的交接、逐帧限幅和 1/3 EV 仍需从样本检验。[静态复核](ISO_AUTO_STATIC_REVIEW.md)

复制 [ISO 设置模板](../../../tools/interval_metering_repro/templates/settings_iso.json)，填实际菜单范围、观察到的 Tv 边界和请求间隔。沿用上面的分析命令和对时方法，需要节省时间时加 `--no-preview`。在 `events.csv` 为每次变暗填一行，例如 `1080,dim,-1,,0.25,灯移到位置2`，负数是相对上一个灯位的变化，注明估算。若有外部照度记录，`--light-csv` 优先使用曝光前后包围且稳定的样本。工具输出每帧 ISO 变化 EV、接近 1/3 EV 网格的标记、Tv 首次达边界和同边界连续帧 ISO 增长的位置。平台报告要求至少 3 张连续有效帧，缺对齐或光变证据只保留描述性平台。配置的 Tv 边界和 ISO 范围来自设置/实测。

最少回传每轮 `frames.csv`、`summary.json`、`events.csv`、`settings.json` 加手记菜单 AUTO 最小快门、跟踪及半按锁状态。照片先留本地，需核查亮度或时钟才补临界前、首个可疑、最暗三张 JPEG 或 ARW。工具原生读取本地 ARW/JPEG，回传 CSV 可供后续直接复核。机主症状更新后，新增套件共 10 项，既有离线回归 49 项。日转夜实拍、实际最长 Tv 和 AUTO ISO 行为仍待验证。
