#!/usr/bin/env python3
"""Check the evidence present in an E25 device log."""

import argparse
import json
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


PASS = "E25_PASS_MENU_STOCK_RESTORED"
STOCK = "E25_BOTH_STOCK_SLOTS_VERIFIED"
EVENT = "E25_ACTIVE_EVENT"
COUNT = "E25_EVENT_COUNT"
REVISION = "E25_REVISION"
APPLIED_REVISION = "E25_APPLIED_REVISION"
WRAP_UP = {"E25_DEADLINE", "E25_CLOSE_REQUESTED"}
FRONT_ERRORS = {
    "E25_HOOK_CHANGED", "E25_COMMIT_REFUSED_CONTEXT",
    "E25_BACKEND_FAILURE_STOP", "E25_MENU_ERROR", "E25_MENU_ICON_ERROR",
    "E25_OFF_THEN_PANEL_CYCLE_REQUIRED", "E25_UI_PREFLIGHT_REFUSED",
    "E25_UI_PANEL_UNKNOWN", "E25_UI_CALIBRATION_TIMEOUT",
    "E25_UI_CAL_STOCK_CHANGED", "E25_UI_APPLY_FAILED",
    "E25_UI_RESTORE_REFUSED", "E25_UI_RESTORE_WRITE_FAILED",
    "E25_UI_RESTORE_DIRTY_FAILED", "E25_UI_STOCK_PAIR_UNCONFIRMED",
}
STATUS = {"pass": "通过", "fail": "失败", "unconfirmed": "未确认"}
NONZERO = ("E25_ENTER", "E25_LEAVE", "E25_RENDER",
           "E25_ICON_RENDER", "E25_ICON_RESTORE")
ZERO = ("E25_ERRORS", "E25_ICON_ERROR", "E25_ACTUAL",
        "E25_BACKEND_ERROR", "E25_FAILURE")
MARKER = re.compile(r"E25_[A-Z0-9_]+")
HEX = re.compile(r"[0-9a-fA-F]{8}")

TRACE_ROW = re.compile(r"E25_TRACE(?:[ \t]+[0-9a-fA-F]{8}){3}")
TRACE_GAPS = {"E25_TRACE_LOST", "E25_TRACE_MISSING", "E25_TRACE_READ_FAILED"}


@dataclass(frozen=True)
class Record:
    marker: str
    line: int
    value: Optional[int]


def parse(log):
    """Read standalone markers and their immediately following hex values."""
    lines = log.splitlines()
    records = []
    for index, line in enumerate(lines):
        marker = line.strip()
        if not MARKER.fullmatch(marker):
            continue
        value = None
        if index + 1 < len(lines) and HEX.fullmatch(lines[index + 1].strip()):
            value = int(lines[index + 1], 16)
        records.append(Record(marker, index + 1, value))
    return records


def is_stop(marker):
    return (marker.startswith(("E25_STOP_", "E25_PARTIAL_", "E25_RESTORE_UNCONFIRMED_"))
            or marker in {"E25_PARTIAL", "E25_RESTORE_UNCONFIRMED"})


def describe(records):
    return "、".join(f"{entry.marker}（第 {entry.line} 行）" for entry in records)


def check_events(records):
    """Pair adjacent log lines and validate the installer histogram format."""
    pairs = []
    problems = []
    seen = set()
    index = 0
    while index < len(records):
        entry = records[index]
        index += 1
        if entry.marker == COUNT:
            problems.append(f"第 {entry.line} 行计数缺少对应事件")
            continue
        if entry.marker != EVENT:
            continue
        if (index == len(records) or records[index].marker != COUNT
                or records[index].line != entry.line + 2):
            problems.append(f"第 {entry.line} 行事件缺少紧随其后的计数")
            continue
        count = records[index]
        index += 1
        if (entry.value is None or entry.value >= 128
                or count.value is None or count.value == 0 or entry.value in seen):
            problems.append(f"第 {entry.line} 行起事件编号或计数无效，或编号重复")
            continue
        seen.add(entry.value)
        pairs.append({"event": entry.value, "count": count.value})
    return pairs, problems


def check_trace(log, records):
    rows = 0
    warnings = []
    for number, line in enumerate(log.splitlines(), 1):
        parts = line.split(maxsplit=1)
        if not parts or parts[0] != "E25_TRACE":
            continue
        if TRACE_ROW.fullmatch(line.strip()):
            rows += 1
        else:
            warnings.append(f"第 {number} 行 E25_TRACE 格式无效")
    gaps = [entry for entry in records if entry.marker in TRACE_GAPS]
    if gaps:
        warnings.append(f"诊断覆盖不完整：{describe(gaps)}")
    if not rows:
        warnings.append("未发现有效 E25_TRACE，不影响原有验收判定")
    return {"rows": rows, "warnings": warnings}


def evaluate(log):
    """Return a verdict with individual checks and decoded event counts."""
    records = parse(log)
    by_marker = defaultdict(list)
    for entry in records:
        by_marker[entry.marker].append(entry)
    checks = []

    def add(name, status, detail):
        checks.append({"name": name, "status": status, "detail": detail})

    stops = [entry for entry in records if is_stop(entry.marker)]
    errors = [entry for entry in records if entry.marker in FRONT_ERRORS]
    add("停止或部分通过", "fail" if stops else "pass",
        describe(stops) or "未发现停止或部分通过标记")
    add("前置错误", "fail" if errors else "pass",
        describe(errors) or "未发现已知前置错误标记")

    passes = by_marker[PASS]
    final_pass = (len(passes) == 1 and records[-1] == passes[0]
                  and log.splitlines()[-1].strip() == PASS
                  and log.endswith(("\n", "\r")))
    single_run = len(by_marker["E25_BEGIN"]) <= 1
    add("单次运行", "pass" if single_run else "unconfirmed",
        "发现至多一个运行起始标记" if single_run else "发现多个 E25_BEGIN，日志可能混合了多次运行")
    wrap = [entry for entry in records if entry.marker in WRAP_UP]
    terminal_detail = describe(passes) if final_pass else "缺少唯一且完整的最终通过标记"
    if stops and not passes:
        terminal_detail = describe(stops)
    if wrap:
        terminal_detail += f"。收尾记录 {describe(wrap)}"
    add("最终标记", "pass" if final_pass else ("fail" if stops else "unconfirmed"),
        terminal_detail)

    pass_line = passes[0].line if final_pass else float("inf")
    stock = [entry for entry in by_marker[STOCK] if entry.line < pass_line]
    verified = len(stock) == 1
    add(STOCK, "pass" if verified else "unconfirmed",
        describe(stock) if verified else "终止前应有一条双槽恢复验证记录")
    stock_line = stock[0].line if verified else 0
    summary = [entry for entry in records if stock_line < entry.line < pass_line]
    fields = defaultdict(list)
    for entry in summary:
        fields[entry.marker].append(entry)

    def get_value(name):
        entries = fields[name]
        if not entries:
            return None, f"缺少 {name}"
        if len(entries) != 1:
            return None, f"{name} 重复出现"
        entry = entries[0]
        if entry.value is None:
            return None, f"第 {entry.line} 行后的八位十六进制值缺失或无效"
        return entry.value, f"{entry.value:08x}"

    requirements = [(name, None) for name in NONZERO]
    requirements += [(name, 0) for name in ZERO]
    requirements.append(("E25_RESTORE_MASK", 0x3f))
    for name, expected in requirements:
        value, detail = get_value(name)
        matches = value != 0 if expected is None else value == expected
        status = "unconfirmed" if value is None else ("pass" if matches else "fail")
        target = "非零" if expected is None else f"{expected:08x}"
        add(name, status, f"{detail}（要求 {target}）")

    revision, revision_detail = get_value(REVISION)
    applied, applied_detail = get_value(APPLIED_REVISION)
    revision_status = "unconfirmed"
    if revision is not None and applied is not None:
        revision_status = "pass" if revision == applied else "fail"
    add(f"{REVISION} / {APPLIED_REVISION}", revision_status,
        f"已确认 {revision_detail}，已应用 {applied_detail}（要求相等）")

    pairs, event_problems = check_events(summary)
    if not pairs and not event_problems:
        event_problems.append("缺少事件与计数记录")
    add(f"{EVENT} / {COUNT}", "unconfirmed" if event_problems else "pass",
        "。".join(event_problems) or f"共 {len(pairs)} 对，需与实机操作记录对应")

    failures = [item for item in checks if item["status"] == "fail"]
    unknowns = [item for item in checks if item["status"] == "unconfirmed"]
    if stops or errors or (final_pass and single_run and verified and failures):
        verdict, reasons = "fail", failures
    elif unknowns:
        verdict, reasons = "unconfirmed", unknowns
    else:
        verdict, reasons = "pass", []
    return {"verdict": verdict, "reasons": reasons, "checks": checks, "events": pairs,
            "trace": check_trace(log, records)}


def main():
    parser = argparse.ArgumentParser(description="核对 E25 实机日志中的验收证据")
    parser.add_argument("log", type=Path, help="e25.log 的路径")
    parser.add_argument("--json", action="store_true", help="输出 JSON 检查结果")
    args = parser.parse_args()
    try:
        log = args.log.read_bytes().decode("utf-8-sig", errors="replace")
    except OSError as error:
        parser.error(str(error))
    result = evaluate(log)
    verdict = result["verdict"]
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"日志判定　{STATUS[verdict]}")
        for item in result["checks"]:
            print(f"[{STATUS[item['status']]}] {item['name']}　{item['detail']}")
        for pair in result["events"]:
            print(f"  事件 0x{pair['event']:02x}　计数 {pair['count']}")
        trace = result["trace"]
        print(f"E25_TRACE　有效记录 {trace['rows']} 条")
        for warning in trace["warnings"]:
            print(f"[诊断提示] {warning}")
        if result["reasons"]:
            print("判定依据　" + "、".join(item["name"] for item in result["reasons"]))
        print("日志证据需结合实机操作记录和界面验收。")
    return {"pass": 0, "fail": 1, "unconfirmed": 2}[verdict]


if __name__ == "__main__":
    raise SystemExit(main())
