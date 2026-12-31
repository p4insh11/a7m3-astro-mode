import hashlib
import itertools
import json
import os
from pathlib import Path
import struct
from threading import Event, Thread
import unittest

from contract import (
    Buffer, CHECK_FN, G2_SLOT, G_SLOT, HOOK, ORIG12, PATCH, R4, RESUME,
    R4_EDITS, STOCK, Result, State, Transaction, build_trampoline,
    decode_thumb_bl, validate_image,
)

ENTRY = 0x10000000


class FaultBuffer(Buffer):
    def __init__(self, hook=ORIG12, tail=STOCK):
        super().__init__(hook, tail)
        self.writes = []
        self.read_count = 0
        self.write_faults = {}
        self.read_faults = {}

    def read(self, address):
        self.read_count += 1
        data = super().read(address)
        fault = self.read_faults.get(self.read_count)
        if fault == "error":
            raise OSError("injected read failure")
        if fault == "diff":
            return bytes([data[0] ^ 1]) + data[1:]
        return data

    def write(self, address, offset, data):
        self.writes.append((address, offset))
        fault = self.write_faults.get(len(self.writes))
        if fault == "before":
            raise OSError("injected write failure")
        if fault == "partial":
            super().write(address, offset, data[:1])
            raise OSError("injected partial write")
        if fault == "silent":
            return
        super().write(address, offset, data)


class InterworkingTests(unittest.TestCase):
    def test_trampoline_target_and_stock_replay(self):
        target = 0x1ABCDEF0
        trampoline = build_trampoline(target)
        self.assertEqual(len(trampoline), 12)
        movw_a, movw_b, movt_a, movt_b, branch, padding = struct.unpack("<6H", trampoline)
        self.assertEqual((movw_a & 0xFBF0, movt_a & 0xFBF0), (0xF240, 0xF2C0))
        self.assertEqual((branch, padding), (0x4760, 0xBF00))
        self.assertEqual((branch >> 3) & 15, 12)

        def decode_immediate(first, second):
            self.assertEqual((second >> 8) & 15, 12)
            return ((first & 15) << 12) | ((first & 0x400) << 1) | (
                (second & 0x7000) >> 4) | (second & 255)

        decoded_target = (decode_immediate(movt_a, movt_b) << 16) | decode_immediate(movw_a, movw_b)
        self.assertEqual(decoded_target, target)
        self.assertEqual(decoded_target & 3, 0)
        self.assertEqual((CHECK_FN & 1, RESUME & 1), (1, 1))
        self.assertEqual(decode_thumb_bl(ORIG12[4:8], HOOK + 4) | 1, CHECK_FN)
        self.assertEqual(decode_thumb_bl(STOCK[72:76], R4 + 72) | 1, CHECK_FN)
        self.assertEqual(HOOK + len(ORIG12), RESUME & ~1)
        self.assertEqual(ORIG12[:4], bytes.fromhex("d4 f8 f4 04"))
        self.assertEqual(ORIG12[8:], bytes.fromhex("d4 f8 f4 54"))
        got = 0x647538B4
        self.assertEqual((got + 0x49F8, got + 0x17A4), (G_SLOT, G2_SLOT))

    def test_invalid_arm_entry(self):
        for entry in (0, -4, 0x10000001, 0x10000002, 0x10000003, 0x100000000):
            with self.subTest(entry=entry), self.assertRaises(ValueError):
                build_trampoline(entry)

    def test_r4_manifest(self):
        root = Path(__file__).resolve().parents[2]
        manifest = json.loads((root / "patches/bulb14/candidate_manifest_403.json").read_text())
        self.assertEqual(hashlib.sha256(STOCK).hexdigest(), manifest["original_block_sha256"])
        self.assertEqual(hashlib.sha256(PATCH).hexdigest(), manifest["candidate_block_sha256"])
        self.assertEqual(STOCK[74:76], b"\xfb\xfa")
        self.assertEqual(PATCH[74:76], b"\xfb\xfa")

    @unittest.skipUnless(os.environ.get("BULB14_STOCK_IMAGE"), "set BULB14_STOCK_IMAGE")
    def test_local_stock_image(self):
        image = Path(os.environ["BULB14_STOCK_IMAGE"]).read_bytes()
        self.assertEqual(hashlib.sha256(image).hexdigest(),
                         "e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7")
        validate_image(image)


class TransactionTests(unittest.TestCase):
    def assert_snapshot(self, buffer, hook, tail):
        self.assertEqual((buffer.read(HOOK), buffer.read(R4)), (hook, tail))

    def test_all_r4_combinations_and_exclusive_signatures(self):
        trampoline = build_trampoline(ENTRY)
        for bits in itertools.product((False, True), repeat=6):
            tail = bytearray(STOCK)
            for offset, edited in zip(R4_EDITS, bits):
                if edited:
                    tail[offset:offset + 2] = PATCH[offset:offset + 2]
            for hook in (ORIG12, trampoline):
                buffer = FaultBuffer(hook, tail)
                tx = Transaction(buffer, ENTRY)
                expected = State.UNKNOWN
                if not any(bits):
                    expected = State.ON if hook == trampoline else State.OFF
                elif all(bits) and hook == ORIG12:
                    expected = State.OLD_R4
                with self.subTest(bits=bits, hook=hook):
                    self.assertEqual(tx.classify((hook, bytes(tail))), expected)
                    if expected is State.UNKNOWN:
                        for enable in (True, False):
                            self.assertEqual(tx.request(enable), (Result.REJECTED, State.UNKNOWN))
                        self.assertEqual(buffer.writes, [])

    def test_foreign_bl_and_partial_hook_rejected(self):
        foreign = STOCK[:74] + bytes.fromhex("cbfe") + STOCK[76:]
        arm = build_trampoline(ENTRY)
        mixed = arm[:6] + ORIG12[6:]
        # The old encoder set address bit 0 in the MOVW immediate.
        wrong_state = arm[:2] + bytes([arm[2] | 1]) + arm[3:]
        for hook, tail in ((ORIG12, foreign), (mixed, STOCK),
                           (build_trampoline(ENTRY + 4), STOCK), (wrong_state, STOCK)):
            buffer = FaultBuffer(hook, tail)
            self.assertEqual(Transaction(buffer, ENTRY).request(True), (Result.REJECTED, State.UNKNOWN))
            self.assertEqual(buffer.writes, [])

    def test_migrate_disable_and_repeat(self):
        buffer = FaultBuffer(tail=PATCH)
        tx = Transaction(buffer, ENTRY)
        self.assertEqual(tx.request(True), (Result.APPLIED, State.ON))
        self.assertEqual(buffer.writes, [(R4, n) for n in (0, 12, 22, 94, 88, 90)] + [(HOOK, 0)])
        self.assert_snapshot(buffer, build_trampoline(ENTRY), STOCK)
        self.assertEqual(tx.request(True), (Result.ALREADY, State.ON))
        self.assertEqual(tx.request(False), (Result.APPLIED, State.OFF))
        self.assertEqual(tx.request(False), (Result.ALREADY, State.OFF))
        self.assertEqual(len(buffer.writes), 8)
        self.assert_snapshot(buffer, ORIG12, STOCK)

    def test_disable_legacy_only(self):
        buffer = FaultBuffer(tail=PATCH)
        self.assertEqual(Transaction(buffer, ENTRY).request(False), (Result.APPLIED, State.OFF))
        self.assert_snapshot(buffer, ORIG12, STOCK)

    def test_each_migration_write_failure_rolls_back(self):
        for step, fault in itertools.product(range(1, 8), ("before", "partial", "silent")):
            with self.subTest(step=step, fault=fault):
                buffer = FaultBuffer(tail=PATCH)
                buffer.write_faults[step] = fault
                tx = Transaction(buffer, ENTRY)
                self.assertEqual(tx.request(True), (Result.ROLLED_BACK, State.OLD_R4))
                self.assertEqual(buffer.writes[step:], list(reversed(buffer.writes[:step])))
                self.assert_snapshot(buffer, ORIG12, PATCH)

    def test_read_failure_or_mismatch_before_commit_rolls_back(self):
        # Reads 1–2 are preflight; read 3 verifies the write; 4–5 verify commit.
        for fault, read in itertools.product(("diff", "error"), (3, 4, 5)):
            with self.subTest(fault=fault, read=read):
                buffer = FaultBuffer()
                buffer.read_faults[read] = fault
                self.assertEqual(Transaction(buffer, ENTRY).request(True), (Result.ROLLED_BACK, State.OFF))
                self.assert_snapshot(buffer, ORIG12, STOCK)

    def test_unconfirmed_rollback_and_unknown_next_request(self):
        buffer = FaultBuffer()
        buffer.write_faults = {1: "partial", 2: "silent"}
        tx = Transaction(buffer, ENTRY)
        self.assertEqual(tx.request(True), (Result.UNCONFIRMED, State.UNKNOWN))
        self.assertEqual(tx.request(False), (Result.REJECTED, State.UNKNOWN))
        self.assertEqual(len(buffer.writes), 2)

    def test_disable_rollback_preserves_on(self):
        hook = build_trampoline(ENTRY)
        buffer = FaultBuffer(hook)
        buffer.write_faults[1] = "partial"
        tx = Transaction(buffer, ENTRY)
        self.assertEqual(tx.request(False), (Result.ROLLED_BACK, State.ON))
        self.assert_snapshot(buffer, hook, STOCK)
        self.assertEqual(tx.request(False), (Result.APPLIED, State.OFF))

    def test_rollback_readback_is_required(self):
        for fault in ("error", "diff"):
            with self.subTest(fault=fault):
                buffer = FaultBuffer()
                buffer.write_faults[1] = "partial"
                buffer.read_faults[3] = fault
                tx = Transaction(buffer, ENTRY)
                self.assertEqual(tx.request(True), (Result.UNCONFIRMED, State.UNKNOWN))
                self.assert_snapshot(buffer, ORIG12, STOCK)

    def test_preflight_read_failure_writes_nothing(self):
        buffer = FaultBuffer()
        buffer.read_faults[2] = "error"
        self.assertEqual(Transaction(buffer, ENTRY).request(True), (Result.UNCONFIRMED, State.UNKNOWN))
        self.assertEqual(buffer.writes, [])

    def test_opposing_request_during_commit_is_busy(self):
        for first in (True, False):
            with self.subTest(first=first):
                entered, release = Event(), Event()

                class PausedBuffer(FaultBuffer):
                    def read(self, address):
                        if self.read_count == 3:
                            entered.set()
                            if not release.wait(5):
                                raise OSError("test gate timeout")
                        return super().read(address)

                buffer = PausedBuffer(ORIG12 if first else build_trampoline(ENTRY))
                tx = Transaction(buffer, ENTRY)
                results = []
                thread = Thread(target=lambda: results.append(tx.request(first)))
                thread.start()
                try:
                    self.assertTrue(entered.wait(5))
                    # A separate transaction object still shares the physical buffer lock.
                    self.assertEqual(Transaction(buffer, ENTRY).request(not first), (Result.BUSY, None))
                    self.assertEqual(len(buffer.writes), 1)
                finally:
                    release.set()
                    thread.join(5)
                self.assertFalse(thread.is_alive())
                self.assertEqual(results, [(Result.APPLIED, State.ON if first else State.OFF)])
                self.assertEqual(tx.request(not first), (Result.APPLIED, State.OFF if first else State.ON))
