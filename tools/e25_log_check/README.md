# E25 实机日志核对

从仓库根目录运行，传入按实机测试文档取回的 `e25.log`。

```sh
python3 tools/e25_log_check/check.py e25.log
python3 tools/e25_log_check/check.py e25.log --json
python3 -B -m unittest discover -s tools/e25_log_check
```

文本输出包含总体判定、逐项检查、判定依据、事件计数和追踪诊断提示。JSON 包含 `verdict`、`checks`、`reasons` 、`events` 和 `trace`，每项检查有 `name`、`status`、`detail`。事件编号和计数在 JSON 中以整数输出。

| 退出码 | 判定 | 条件 |
|---|---|---|
| 0 | 通过（`pass`） | 完整的最终通过标记，双槽恢复标记在统计之前，统计及事件记录符合清单 |
| 1 | 失败（`fail`） | 出现停止、恢复未确认、部分通过或已知前置错误标记，或者完整结尾的统计值违反清单 |
| 2 | 未确认（`unconfirmed`） | 缺少完整终止标记、双槽恢复证据、所需统计或有效事件对，或者发现多次运行混在一起。CLI 参数或文件读取错误也返回 2，并向标准错误输出说明 |

`E25_DEADLINE` 和 `E25_CLOSE_REQUESTED` 记录收尾过程。没有最终通过标记时，明确的停止或前置错误仍判失败。修订号不一致在结尾和双槽恢复证据完整时判失败。终止行应保留换行符，便于识别截断。工具读取 UTF-8 文本，兼容 BOM 和 CRLF。

第二轮的 `E25_TRACE <序号> <事件> <上下文>` 单行使用三列八位十六进制，完整事件号可超过 127。`trace.rows` 为格式有效的行数，`trace.warnings` 提示格式无效、追踪缺失或诊断覆盖不完整。环形缓冲覆盖用 `E25_TRACE_LOST` 标出丢失条数，`E25_TRACE_MISSING` 标出未取得的记录序号，`E25_TRACE_READ_FAILED` 表示结束时未能读取追踪头。追踪提示独立于验收判定，旧日志缺少追踪也可按原清单核对。未知追踪标记可随新版日志保留，各字段含义见实机测试文档。

安装程序分两行写入字段名和八位十六进制值。下面是合成的最小通过样例，省略了清单未要求的其他字段。事件编号和计数供人工与中央 OK、波轮等实机操作记录对应。

```text
E25_BEGIN
E25_CLOSE_REQUESTED
E25_BOTH_STOCK_SLOTS_VERIFIED
E25_ENTER
00000002
E25_LEAVE
00000002
E25_RENDER
00000010
E25_ICON_RENDER
00000001
E25_ICON_RESTORE
00000001
E25_RESTORE_MASK
0000003f
E25_ERRORS
00000000
E25_ICON_ERROR
00000000
E25_ACTUAL
00000000
E25_BACKEND_ERROR
00000000
E25_FAILURE
00000000
E25_REVISION
0000000a
E25_APPLIED_REVISION
0000000a
E25_ACTIVE_EVENT
0000000a
E25_EVENT_COUNT
00000002
E25_PASS_MENU_STOCK_RESTORED
```

工具只核对日志文本。实机的按键响应、界面显示和原厂功能恢复仍须按[实机测试文档](../../docs/A7M3_403_E25_DEVICE_TEST.md)验收。
