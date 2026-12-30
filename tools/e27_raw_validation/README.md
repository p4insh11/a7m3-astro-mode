# E27 盲化与 RAW 主机验收

使用 Python 3.9 标准库。流程分为私有采集记录、盲读码值和事后解盲。所有命令在仓库根目录运行，示例输出写入 /tmp 下的新目录。

```sh
work=$(mktemp -d /tmp/e27.XXXXXX)
tool=tools/e27_raw_validation/e27.py
python3 -B "$tool" plan --seed 'replace-with-a-private-seed' --bulb-s 30 31 \
  --public "$work/public.json" > "$work/private.json"
python3 -B "$tool" display-matrix > "$work/display.json"
mkdir "$work/samples"
```

为每个已拍的样本填写两份表中的 `sha256`，填写私有采集记录和配置，然后运行以下命令。使用 `plan --csv` 可另导出人工记录模板，`review` 读取 JSON。普通组模板固定 30 s，每个 A/B/C 状态各四张；每个选定的 B 门时长另有四张。允许追加有效样本，需使用独立盲 ID 和组内序号。私下保存 seed、采集顺序与 A/B/C 对照，盲分析员仅接收公开表、以盲 ID 命名的码值文件及预先锁定的 ROI。源文件名、EXIF 和纵向时序不要随盲样本传递。码值和位深标签本身可能使人推测组别。先归档盲报告，再解盲；SHA-256 校验覆盖提交分析的 JSON 文件字节，若有授权的原始输入，应另留原文件哈希及提取记录。

```sh
python3 -B "$tool" blind "$work/public.json" "$work/samples" "$work/rois.json" \
  > "$work/blind.json"
python3 -B "$tool" review "$work/private.json" "$work/blind.json" "$work/config.json" \
  > "$work/verdict.json"
python3 -B -m unittest discover -s tools/e27_raw_validation -v
```

## 输入

- 私有表由 `plan` 生成。填入同一机身、镜头、焦点、光圈、场景和卡槽，记录温度（同一摄氏度测量或代理）、曝光计时方法与 EXIF 秒数。用 JSON 数字记录时间、温度与 ISO，用 `true` / `false` 记录写卡完成和回放。固定设置为 M、机械快门、单张、未压缩 RAW、ISO100、LENR OFF 和静音 OFF。A 使用原厂签名，B 记录启用签名，C 记录恢复后的同一原厂签名；全部使用同一 epoch。B/C 的 `request` 与 `receipt` 填可追溯的 revision 和事件引用，由审核人逐条核对。
- `rois.json` 是 `[[x,y,width,height], ...]`，零基完整传感器坐标。至少一个 ROI，每个 ROI 包含四个 Bayer 相位。
- `samples/<id>.json` 包含 `width`、`height`、`bits`（BitsPerSample）、`black`、`white` 与行优先整数数组 `codes`。也可在同一结构内以 `byte_order`（`little` 或 `big`）及 `strips`（依行序排列的十六进制字节串数组）替代 `codes`，输入从标准 TIFF IFD 提取的完整、无压缩、每像素一个 16-bit 容器的 strip。提取方负责选择 RAW IFD 并读出标签及电平；工具读 strip 载荷，不直接解析 TIFF/ARW 容器、压缩数据、平铺或 packed RAW。码值不去马赛克、不减黑、不缩放。
- `config.json` 例为 `{"scope":"synthetic","bulb_s":[30,31],"duration_tolerance_s":0.49,"max_temperature_span":2,"evidence":{}}`。按预先约定填写时长容差（必须小于 0.5 秒）和温差上限。普通组为 30 秒，可用 `ordinary_s` 指定其他目标并同步调整私有表。分组以实测时长为准，EXIF 留档供复核。
- `evidence` 的键为 `e25`、`e26_observation`、`e26_rtos`、`owner_authorization`、`on_receipt`、`off_receipt`、`ordinary_playback`、`display_matrix` 和 `restored`。每项填写 `{"status":"pass","ref":"证据引用"}`，或填 `fail` / `unconfirmed`。RTOS 项引用独立评审。显示项可引用已填写的矩阵，LCD 和 EVF 实际效果分别记入引用记录。证据状态由审核人填写，程序只检查状态和引用字段。

## 判定

逐帧输出全幅、各固定 ROI 及各相位的 mod4、码间隔 GCD、上下界、低于黑电平数及饱和数，Bayer 相位顺序为 (偶行偶列、偶行奇列、奇行偶列、奇行奇列)。GCD 通过码值与本区域首个码值之差计算，与排序去重后相邻码间隔的 GCD 等价。任何 ROI 或相位常量或达到 90% 饱和时标未确认。A/C 的 B 门要求全幅低两位为零且各 ROI 和相位 GCD=4，B 的 B 门及普通对照要求各 ROI 和相位出现非 4 倍数且 GCD=1。每个组/时长至少四张不同哈希的合格帧，逐帧判定以验证重复性。位深和白电平按历史配置交叉检查（12/16380 或 14/16383），黑电平在匹配批次内比较。

`review` 输出逐帧决策表和批次证据缺口。完整匹配且码值符合预期、全部验收证据通过时总表为通过；匹配有效的样本违背预期、哈希不符、坏文件、写卡/回放或证据项明确失败时为失败；标签与码值冲突、RTOS 证据不足、缺少恢复样本、条件不匹配、组合缺失时为未确认。明确失败优先于未确认。

本轮验证仅使用主机合成码值。合成通过只验证工具逻辑。实机仍需确认真实曝光及计时、真实菜单 ON/OFF 请求和回执、独立 RTOS 安全窗口、A/B/C RAW、摄影/回放/显示组合与正常退出恢复。
