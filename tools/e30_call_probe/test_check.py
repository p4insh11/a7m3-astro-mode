import unittest

from check import check


START = ["E30_BEGIN"]
IN = "E30_IN 1 11 2 SET 10 0 1 0"
OUT = "E30_OUT 1 11 3 SET 1"
END = ["E30_BYTES_STOCK", "E30_ROOT_STOCK", "E30_SLOTS_STOCK", "E30_END"]


class CallRecords(unittest.TestCase):
    def test_interleaved_calls(self):
        nested = IN.replace(" 1 11", " 2 22").replace("SET", "GET")
        returned = OUT.replace(" 1 11", " 2 22").replace("SET", "GET")
        self.assertEqual(check(START + [IN, nested, returned, OUT] + END), (2, []))

    def test_no_verified_draining_while_call_is_in_flight(self):
        _, errors = check(START + [IN] + END)
        self.assertIn("calls still in flight", errors)
        self.assertTrue(any("before call drain" in error for error in errors))

    def test_missing_trace_and_wrong_thread_are_failures(self):
        _, errors = check(START + [IN, "E30_LOST 1", OUT.replace("11", "12")] + END[:-1])
        self.assertTrue(any("E30_LOST" in error for error in errors))
        self.assertTrue(any("unmatched return" in error for error in errors))
        self.assertIn("missing final end", errors)

    def test_duplicate_entry_and_call_after_restoration_fail(self):
        _, errors = check(START + [IN, OUT] + END[:-1] + [IN] + END[-1:])
        self.assertTrue(any("duplicate call ID" in error for error in errors))
        self.assertTrue(any("after stock" in error for error in errors))
