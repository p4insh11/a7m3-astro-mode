# V0.5 SD 配置主机模型与测试卡样本

`sd_config.py` 实现 [A7CF v2 配置设计](../../research/a7m3-403/STAGE2_SD_CONFIG_DESIGN.md)。`test_preferences.py` 中的 ASTP v1 是独立的历史主机实验格式，供旧生命周期测试比较。

在仓库根目录运行。生成目录须为新目录。

```sh
case_root="$(mktemp -d)/v05-samples"
python3 -B -m tools.astro_config_model.card_samples generate "$case_root"
python3 -B -m tools.astro_config_model.card_samples verify "$case_root"
python3 -B -m unittest discover -s tools/astro_config_model
```

每个用例目录代表一个独立的模拟卷根目录，配置路径为 `A7M3AST/ASTRO.CFG`，暂存路径为 `A7M3AST/ASTRO.TMP`。生成后会立刻用主机模型自校验。单独验证可复查文件字节、出现或缺失，以及模型所报告的状态和偏好。

| 用例 | 预期结果 |
| --- | --- |
| `valid-0-0`、`valid-0-1`、`valid-1-0`、`valid-1-1` | `VALID`，目录名后两位依次为 Astro Mode、14-bit Bulb |
| `missing`、`temporary-only` | `MISSING`，两项 OFF。仅暂存样本中的暂存文件本身有效 |
| `empty`、`truncated-01` 至 `truncated-27` | `DAMAGED`，两项 OFF |
| `trailing-byte`、`bad-crc` | `DAMAGED`，两项 OFF |
| `invalid-astro-mode`、`invalid-bulb-test` | `DAMAGED`，两项 OFF。非法字段样本的 CRC 已重算 |
| `unknown-version` | `UNSUPPORTED`，两项 OFF，当前会话锁写 |

生成的数据只包含合成配置记录，可用于准备未来独立实机用例。主机校验覆盖配置文件语义，实机路径和文件系统行为仍按设备测试计划验收。
