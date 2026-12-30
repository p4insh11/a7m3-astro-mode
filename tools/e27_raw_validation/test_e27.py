import copy
import json
from pathlib import Path
import struct
import tempfile
import unittest

import e27


class E27Test(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(dir="/tmp")
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.records, self.public = e27.plan("private test seed", [30, 31])
        self.rois = [[0, 0, 8, 8], [1, 1, 6, 6]]
        self.config = dict(bulb_s=[30, 31], max_temperature_span=2,
                           evidence={name: dict(status="pass", ref="synthetic")
                                     for name in e27.GATES})
        for index, row in enumerate(self.records):
            row.update(body="body", lens="lens", focus="fixed", aperture=4,
                       scene="dark", slot=1, temperature=20, epoch="boot1",
                       signature="on" if row["group"] == "B" else "stock",
                       request="request", receipt="receipt", timing_method="clock",
                       exif_s=row["bucket_s"], measured_s=row["bucket_s"],
                       write_complete=True, playback=True)
            fine = row["mode"] == "ordinary" or row["group"] == "B"
            self.write(row, index, fine)

    def write(self, row, index, fine, bits=None, constant=None, strip=False):
        step = 1 if fine else 4
        codes = [512 + 4 * index + step * ((x // 2 + y // 2) % 4)
                 for y in range(8) for x in range(8)]
        if constant is not None:
            codes = [constant] * 64
        frame = dict(width=8, height=8, bits=bits or (14 if fine else 12),
                     black=512, white=16383 if fine else 16380)
        if strip:
            frame.update(byte_order="big", strips=[
                struct.pack(">32H", *codes[start:start + 32]).hex() for start in (0, 32)])
        else:
            frame["codes"] = codes
        payload = json.dumps(frame).encode()
        (self.directory / (row["id"] + ".json")).write_bytes(payload)
        row["sha256"] = e27.digest(payload)
        next(item for item in self.public if item["id"] == row["id"])["sha256"] = row["sha256"]

    def review(self):
        report = e27.blind(self.public, self.directory, self.rois)
        return e27.review(self.records, report, self.config)

    def test_plan_and_pass(self):
        private, public = e27.plan("private test seed", [30, 31])
        self.assertEqual([r["id"] for r in private], [r["id"] for r in self.records])
        self.assertEqual(len(public), 36)
        self.assertEqual(len({r["id"] for r in public}), 36)
        self.assertTrue(all(set(r) == {"id", "sha256"} for r in public))
        self.write(self.records[0], 0, False, strip=True)
        result = self.review()
        self.assertEqual((result["scope"], result["verdict"]), ("synthetic", "pass"))
        raw = result["decisions"][0]["raw"]
        self.assertEqual(raw["full"]["mod4"], [64, 0, 0, 0])
        self.assertEqual([p["gcd"] for p in raw["regions"][1]["phases"]], [4] * 4)

    def test_valid_unexpected_precision_fails(self):
        b_bulb = next(r for r in self.records if r["group"] == "B" and r["mode"] == "bulb")
        self.write(b_bulb, 100, False)
        self.assertEqual(self.review()["verdict"], "fail")

    def test_ordinary_precision_fails(self):
        ordinary = next(r for r in self.records if r["mode"] == "ordinary")
        self.write(ordinary, 100, False)
        self.assertEqual(self.review()["verdict"], "fail")

    def test_only_tag_change_is_unconfirmed(self):
        self.write(self.records[0], 0, False, bits=14)
        result = self.review()
        self.assertEqual(result["verdict"], "unconfirmed")
        self.assertIn("tags", result["decisions"][0]["reason"])

    def test_unusable_roi(self):
        for code in (512, 16380):
            with self.subTest(code=code):
                self.write(self.records[0], 0, False, constant=code)
                self.assertEqual(self.review()["verdict"], "unconfirmed")

    def test_missing_recovery_sample(self):
        c = next(r for r in self.records if r["group"] == "C")
        (self.directory / (c["id"] + ".json")).unlink()
        result = self.review()
        self.assertEqual(result["verdict"], "unconfirmed")
        self.assertTrue(any(row.get("group") == "C" for row in result["issues"]))

    def test_duration_buckets_are_separate(self):
        self.records[0]["measured_s"] = 31
        result = self.review()
        self.assertEqual(result["verdict"], "unconfirmed")
        self.assertTrue(any(row.get("group") == "A" and row.get("bucket_s") == 30
                            for row in result["issues"]))

    def test_settings_and_temperature_mismatch(self):
        self.records[0]["aperture"] = 5.6
        self.assertEqual(self.review()["verdict"], "unconfirmed")
        self.records[0].update(aperture=4, temperature=25)
        self.assertEqual(self.review()["verdict"], "unconfirmed")

    def test_missing_rtos_and_failed_recovery(self):
        del self.config["evidence"]["e26_rtos"]
        self.assertEqual(self.review()["verdict"], "unconfirmed")
        self.config["evidence"]["restored"] = dict(status="fail", ref="synthetic")
        self.assertEqual(self.review()["verdict"], "fail")

    def test_hash_and_file_failures(self):
        original = copy.deepcopy(self.records[0])
        self.records[0]["sha256"] = "0" * 64
        self.assertEqual(self.review()["verdict"], "fail")
        self.records[0].update(original)
        self.public[0]["sha256"] = "0" * 64
        self.assertEqual(self.review()["verdict"], "fail")
        changed = self.public[0]["id"]
        (self.directory / (changed + ".json")).write_text("{")
        self.assertEqual(self.review()["verdict"], "fail")

    def test_duplicate_id_rejected(self):
        with self.assertRaises(ValueError):
            e27.blind(self.public + self.public[:1], self.directory, self.rois)


if __name__ == "__main__":
    unittest.main()
