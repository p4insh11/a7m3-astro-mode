"""Host reference assertions for an observation-only call lifecycle."""
import unittest

from check import check


STOCK = ["E30_BYTES_STOCK", "E30_ROOT_STOCK", "E30_SLOTS_STOCK"]


class ObservationContract(unittest.TestCase):
    def test_scalar_arguments_and_return_value_survive_observation(self):
        records = ["E30_BEGIN"]
        seen = []

        def original(proc_id, value):
            seen.append((proc_id, value))
            return -7

        def observe(proc_id, value):
            records.append(f"E30_IN 1 11 2 SET 10 {proc_id:x} {value:x} 0")
            result = original(proc_id, value)
            records.append(f"E30_OUT 1 11 3 SET {result & 0xffffffff:x}")
            return result

        self.assertEqual(observe(0x15, 1), -7)
        self.assertEqual(seen, [(0x15, 1)])
        self.assertEqual(check(records + STOCK + ["E30_END"]), (1, []))

    def test_requested_shutdown_with_inflight_call_cannot_pass(self):
        records = ["E30_BEGIN", "E30_IN 1 11 2 SET 10 15 1 0",
                   "E30_STOP_DRAIN_TIMEOUT"]
        _, errors = check(records)
        self.assertIn("calls still in flight", errors)
        self.assertIn("missing stock verification", errors)

    def test_identity_change_cannot_be_hidden_by_stock_snapshot(self):
        records = ["E30_BEGIN", "E30_STOP_IDENTITY_CHANGED", *STOCK, "E30_END"]
        _, errors = check(records)
        self.assertTrue(any("IDENTITY_CHANGED" in error for error in errors))
