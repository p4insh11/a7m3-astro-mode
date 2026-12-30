import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from check import evaluate, parse


GOOD = """E25_BEGIN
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
00000000
E25_EVENT_COUNT
0000000b
E25_ACTIVE_EVENT
0000007f
E25_EVENT_COUNT
00000002
E25_PASS_MENU_STOCK_RESTORED
"""
TERMINAL = "E25_PASS_MENU_STOCK_RESTORED\n"


class LogCheckTest(unittest.TestCase):
    def test_parse_crlf_and_standalone_markers(self):
        records = parse("ignore E25_STOP_LOG\r\nE25_RESTORE_MASK\r\n0000003f\r\n")
        self.assertEqual([(r.marker, r.value, r.line) for r in records],
                         [("E25_RESTORE_MASK", 63, 2)])

    def test_pass_and_decode_events(self):
        result = evaluate(GOOD)
        self.assertEqual(result["verdict"], "pass")
        self.assertEqual(result["reasons"], [])
        self.assertEqual(result["events"], [{"event": 0, "count": 11},
                                            {"event": 127, "count": 2}])
        self.assertTrue(all(item["status"] == "pass" for item in result["checks"]))

    def test_trace_and_future_markers_preserve_pass(self):
        trace = ("E25_TRACE 00000001 ffffffff 0601001d\n"
                 "E25_TRACE_FUTURE 00000001\nE25_FUTURE\n")
        result = evaluate(GOOD.replace(TERMINAL, trace + TERMINAL))
        self.assertEqual(result["verdict"], "pass")
        self.assertEqual(result["trace"], {"rows": 1, "warnings": []})

    def test_trace_gap_markers_warn_without_changing_verdict(self):
        trace = ("E25_TRACE 00000003 00000080 0601001d\n"
                 "E25_TRACE_LOST\n00000002\n"
                 "E25_TRACE_MISSING\n00000004\n"
                 "E25_TRACE_READ_FAILED\n")
        result = evaluate(trace + GOOD)
        self.assertEqual(result["verdict"], "pass")
        self.assertEqual(result["trace"]["rows"], 1)
        for marker in ("E25_TRACE_LOST", "E25_TRACE_MISSING", "E25_TRACE_READ_FAILED"):
            self.assertIn(marker, result["trace"]["warnings"][0])

    def test_missing_and_malformed_trace_are_advisory(self):
        for trace in ("", "E25_TRACE 00000001 80 00000000\n"):
            with self.subTest(trace=trace):
                result = evaluate(trace + GOOD)
                self.assertEqual(result["verdict"], "pass")
                self.assertEqual(result["trace"]["rows"], 0)
                self.assertIn("未发现有效 E25_TRACE", result["trace"]["warnings"][-1])
                if trace:
                    self.assertIn("格式无效", result["trace"]["warnings"][0])

    def test_stop_and_restore_markers(self):
        for marker in (
            "E25_STOP_PREFLIGHT", "E25_STOP_ACTIVE_POWER_CYCLE",
            "E25_RESTORE_UNCONFIRMED", "E25_RESTORE_UNCONFIRMED_POWER_CYCLE",
            "E25_PARTIAL", "E25_PARTIAL_ON_ATTEMPT_RESTORE",
        ):
            with self.subTest(marker=marker):
                result = evaluate(f"E25_BEGIN\n{marker}\n")
                self.assertEqual(result["verdict"], "fail")
                self.assertIn(marker, result["reasons"][0]["detail"])

    def test_preliminary_errors_override_pass(self):
        for marker in (
            "E25_HOOK_CHANGED", "E25_COMMIT_REFUSED_CONTEXT",
            "E25_BACKEND_FAILURE_STOP", "E25_MENU_ERROR", "E25_UI_APPLY_FAILED",
        ):
            with self.subTest(marker=marker):
                self.assertEqual(evaluate(f"{marker}\n{GOOD}")["verdict"], "fail")
                self.assertEqual(evaluate(f"{marker}\n")["verdict"], "fail")

    def test_nonterminal_wrapup(self):
        for log in ("", "E25_DEADLINE\nE25_CLOSE_REQUESTED\n",
                    GOOD[:-len(TERMINAL)],
                    GOOD[:-len(TERMINAL)].replace("0000003f", "00000000")):
            with self.subTest(log=log):
                self.assertEqual(evaluate(log)["verdict"], "unconfirmed")

    def test_truncated_marker_or_value(self):
        for log in (GOOD[:-1], GOOD[:-5], GOOD[:GOOD.index("0000003f")] + "0000"):
            with self.subTest(log=log):
                self.assertEqual(evaluate(log)["verdict"], "unconfirmed")

    def test_missing_duplicate_or_invalid_fields(self):
        for old, new in (
            ("E25_BOTH_STOCK_SLOTS_VERIFIED\n", ""),
            ("E25_RENDER\n00000010\n", ""),
            ("E25_FAILURE\n00000000\n", "E25_FAILURE\n"),
            ("0000003f", "003f"),
            ("E25_RENDER\n", "E25_RENDER\n00000010\nE25_RENDER\n"),
        ):
            with self.subTest(old=old, new=new):
                self.assertEqual(evaluate(GOOD.replace(old, new))["verdict"], "unconfirmed")

    def test_complete_log_with_wrong_statistics_fails(self):
        for old, new in (
            ("E25_APPLIED_REVISION\n0000000a", "E25_APPLIED_REVISION\n00000009"),
            ("E25_FAILURE\n00000000", "E25_FAILURE\n00000001"),
            ("E25_ICON_RESTORE\n00000001", "E25_ICON_RESTORE\n00000000"),
            ("E25_RESTORE_MASK\n0000003f", "E25_RESTORE_MASK\n0000001f"),
        ):
            with self.subTest(old=old):
                self.assertEqual(evaluate(GOOD.replace(old, new))["verdict"], "fail")

    def test_event_evidence_missing_or_invalid(self):
        events_start = GOOD.index("E25_ACTIVE_EVENT")
        for events in (
            "", "E25_EVENT_COUNT\n00000002\n", "E25_ACTIVE_EVENT\n00000000\n",
            "E25_ACTIVE_EVENT\n00000080\nE25_EVENT_COUNT\n00000002\n",
            "E25_ACTIVE_EVENT\n00000000\nE25_EVENT_COUNT\n00000000\n",
            ("E25_ACTIVE_EVENT\n00000000\nE25_EVENT_COUNT\n00000002\n" * 2),
        ):
            with self.subTest(events=events):
                report = evaluate(GOOD[:events_start] + events + TERMINAL)
                self.assertEqual(report["verdict"], "unconfirmed")
                self.assertIn("E25_ACTIVE_EVENT", report["reasons"][0]["name"])

    def test_multiple_runs_or_content_after_pass(self):
        for log in (GOOD * 2, "E25_BEGIN\n" + GOOD, GOOD + "E25_DEADLINE\n",
                    GOOD + "E25_ST"):
            with self.subTest(log=log):
                self.assertEqual(evaluate(log)["verdict"], "unconfirmed")

    def test_cli_text_json_exit_codes(self):
        script = Path(__file__).with_name("check.py")
        with TemporaryDirectory(dir="/tmp") as temporary:
            path = Path(temporary) / "e25.log"
            for log, status, code in (
                (GOOD, "pass", 0), ("E25_STOP_LOG\n", "fail", 1),
                ("E25_CLOSE_REQUESTED\n", "unconfirmed", 2),
            ):
                with self.subTest(status=status):
                    path.write_text(log, encoding="utf-8")
                    command = [sys.executable, "-B", str(script), str(path)]
                    result = subprocess.run(command + ["--json"], capture_output=True,
                                            text=True)
                    self.assertEqual(result.returncode, code)
                    self.assertEqual(json.loads(result.stdout)["verdict"], status)
            path.write_bytes(GOOD.replace("\n", "\r\n").encode("utf-8-sig"))
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0)
            self.assertIn("日志判定　通过", result.stdout)
            self.assertIn("未发现有效 E25_TRACE", result.stdout)


if __name__ == "__main__":
    unittest.main()
