from dataclasses import replace
import unittest

from model import (
    ALL_QUERY_BITS,
    ALL_SIGNALS,
    Query,
    Sample,
    Signal,
    State,
    Stream,
    Verdict,
    audit,
)


IDLE_SAMPLE = Sample(1, 2, 1, 100, 0, ALL_QUERY_BITS, 0, 2, ALL_SIGNALS, Signal(0))
BEGIN = "E26_BEGIN 1 403 1 1 2\n"
END = "E26_END 1 0 1\n"


def log_sample(sample=IDLE_SAMPLE):
    fields = (
        sample.epoch, sample.generation, sample.seq, sample.ms, sample.shot,
        sample.query, sample.capture_raw, sample.timer_raw, sample.valid, sample.active,
    )
    return "E26_SAMPLE " + " ".join(str(int(field)) for field in fields) + "\n"


class ClassificationTests(unittest.TestCase):
    def setUp(self):
        self.stream = Stream(1, 2, 20)

    def test_idle_needs_fresh_complete_snapshot(self):
        self.assertIn("no_sample", self.stream.classify(100).reasons)
        self.stream.ingest(IDLE_SAMPLE)
        self.assertTrue(self.stream.classify(120).idle)
        for time in (99, 121):
            self.assertIn("stale_or_future", self.stream.classify(time).reasons)

    def test_failure_defaults_and_missing_params(self):
        for bit in Query:
            with self.subTest(bit=bit):
                stream = Stream(1, 2, 20)
                stream.ingest(replace(IDLE_SAMPLE, query=ALL_QUERY_BITS & ~bit))
                self.assertEqual(stream.classify(100).states, (State.UNKNOWN,))

    def test_overlap_survives_unrelated_missing_validity(self):
        active = Signal.EXPOSURE | Signal.CARD_ACTIVE
        self.stream.ingest(replace(
            IDLE_SAMPLE, active=active, valid=ALL_SIGNALS & ~Signal.S1,
        ))
        result = self.stream.classify(100)
        self.assertEqual(result.states, (State.EXPOSURE, State.CARD, State.UNKNOWN))
        self.assertEqual(result.active, active)
        self.assertIn("missing_validity", result.reasons)

    def test_busy_states_and_context(self):
        for active, expected in (
            (Signal.S1, State.HALF_PRESS),
            (Signal.CARD_PENDING, State.CARD),
            (Signal.SELF_TIMER, State.WAIT),
            (Signal.INTERVAL_SESSION, State.WAIT),
            (Signal.INTERVAL_WAIT, State.UNKNOWN),
            (Signal.S2, State.UNKNOWN),
            (Signal.PLAYBACK, State.UNKNOWN),
            (Signal.OWNER_UNCERTAIN, State.UNKNOWN),
        ):
            with self.subTest(active=active):
                stream = Stream(1, 2, 20)
                stream.ingest(replace(IDLE_SAMPLE, active=active))
                self.assertIn(expected, stream.classify(100).states)
                self.assertFalse(stream.classify(100).idle)

    def test_failed_timer_activity_is_not_trusted(self):
        self.stream.ingest(replace(
            IDLE_SAMPLE, query=Query.CAPTURE_OK | Query.CAPTURE_PARAM,
            active=Signal.SELF_TIMER,
        ))
        self.assertEqual(self.stream.classify(100).states, (State.UNKNOWN,))

    def test_stream_discontinuities_latch(self):
        for change, reason in (
            (dict(seq=3), "sample_gap"),
            (dict(seq=1), "out_of_order"),
            (dict(ms=99), "out_of_order"),
            (dict(ms=121), "sampling_interval_exceeded"),
            (dict(epoch=2), "identity_changed"),
            (dict(generation=3), "identity_changed"),
        ):
            with self.subTest(change=change):
                stream = Stream(1, 2, 20)
                stream.ingest(IDLE_SAMPLE)
                stream.ingest(replace(IDLE_SAMPLE, **({"seq": 2, "ms": 101} | change)))
                stream.ingest(replace(IDLE_SAMPLE, seq=2, ms=101))
                self.assertEqual(stream.classify(101).states, (State.UNKNOWN,))
                self.assertIn(reason, stream.classify(101).reasons)

    def test_idle_recheck_requires_new_sample_same_revision_and_stream(self):
        self.stream.ingest(IDLE_SAMPLE)
        check = self.stream.remember_idle(7, 100)
        self.assertFalse(self.stream.recheck_idle(check, 7, 100))
        self.stream.ingest(replace(IDLE_SAMPLE, seq=2, ms=101))
        self.assertTrue(self.stream.recheck_idle(check, 7, 101))
        self.assertFalse(self.stream.recheck_idle(check, 8, 101))
        self.assertFalse(self.stream.recheck_idle(check, 7, 122))
        another = Stream(1, 2, 20)
        another.ingest(IDLE_SAMPLE)
        another.ingest(replace(IDLE_SAMPLE, seq=2, ms=101))
        self.assertFalse(another.recheck_idle(check, 7, 101))

    def test_new_capture_between_idle_samples_and_observed_busy(self):
        self.stream.ingest(IDLE_SAMPLE)
        check = self.stream.remember_idle(7, 100)
        self.stream.ingest(replace(IDLE_SAMPLE, seq=2, ms=101, shot=1))
        self.assertFalse(self.stream.recheck_idle(check, 7, 101))
        check = self.stream.remember_idle(7, 101)
        self.stream.ingest(replace(IDLE_SAMPLE, seq=3, ms=102, shot=1, active=Signal.S2))
        self.stream.ingest(replace(IDLE_SAMPLE, seq=4, ms=103, shot=1))
        self.assertFalse(self.stream.recheck_idle(check, 7, 103))


class AuditTests(unittest.TestCase):
    def test_complete_sequence_with_independent_labels(self):
        transition = (
            (Signal(0), (State.IDLE,)),
            (Signal.S1, (State.HALF_PRESS,)),
            (Signal.EXPOSURE | Signal.CARD_ACTIVE, (State.EXPOSURE, State.CARD)),
            (Signal.CARD_PENDING, (State.CARD,)),
            (Signal.INTERVAL_SESSION | Signal.INTERVAL_WAIT, (State.WAIT,)),
            (Signal(0), (State.IDLE,)),
        )
        records = [BEGIN]
        labels = {}
        for seq, (active, states) in enumerate(transition, 1):
            records.append(log_sample(replace(IDLE_SAMPLE, seq=seq, ms=100 + seq, active=active)))
            labels[seq] = states
        records.append("E26_END 6 0 1\n")
        self.assertEqual(audit(records, 20, labels).verdict, Verdict.PASS)

    def test_unconfirmed_on_cut_gap_unmatched_label_or_unknown(self):
        for records, labels in (
            ([BEGIN, log_sample()[:-1]], {1: (State.IDLE,)}),
            ([BEGIN, log_sample(), END[:-1]], {1: (State.IDLE,)}),
            ([BEGIN, log_sample()], {1: (State.IDLE,)}),
            ([BEGIN, log_sample(), "E26_END 1 1 1\n"], {1: (State.IDLE,)}),
            ([BEGIN, log_sample(), "E26_END 2 0 1\n"], {1: (State.IDLE,)}),
            ([BEGIN, log_sample(), END, END], {1: (State.IDLE,)}),
            ([BEGIN, log_sample(), END], {}),
            ([BEGIN, log_sample(), END], {1: (State.IDLE,), 2: (State.WAIT,)}),
            ([BEGIN, log_sample(replace(IDLE_SAMPLE, query=Query(0))), END], {1: (State.IDLE,)}),
        ):
            with self.subTest(records=records, labels=labels):
                self.assertEqual(audit(records, 20, labels).verdict, Verdict.UNCONFIRMED)

    def test_false_idle_and_restoration_failure(self):
        result = audit([BEGIN, log_sample(), END], 20, {1: (State.EXPOSURE,)})
        self.assertEqual(result.verdict, Verdict.FAIL)
        self.assertIn("false_idle", result.reasons)
        result = audit([BEGIN, log_sample(), "E26_END 1 0 0\n"], 20, {1: (State.IDLE,)})
        self.assertEqual(result.verdict, Verdict.FAIL)
        self.assertIn("restoration_failed", result.reasons)


if __name__ == "__main__":
    unittest.main()
