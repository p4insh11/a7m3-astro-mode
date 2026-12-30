"""Synthetic TIFF/ARW fixtures contain EXIF only, with no Sony image payload."""

import csv
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

import analyze


def tiff(clock, shutter, endian="<", iso=100):
    # IFD0 occupies exactly 18 bytes, so the ExifIFD starts at 26.
    root = struct.pack(endian + "HHHIII", 1, 0x8769, 4, 1, 26, 0)
    fields = [
        (0x9003, 2, 20, clock.encode() + b"\0"),
        (0x9291, 2, 4, b"250\0"),
        (0x829A, 5, 1, struct.pack(endian + "II", *shutter)),
        (0x829D, 5, 1, struct.pack(endian + "II", 4, 1)),
        (0x8827, 3, 1, struct.pack(endian + "H", iso)),
        (0x9204, 10, 1, struct.pack(endian + "ii", -1, 3)),
        (0x9207, 3, 1, struct.pack(endian + "H", 5)),
        (0x8822, 3, 1, struct.pack(endian + "H", 3)),
    ]
    directory = struct.pack(endian + "H", len(fields))
    payload = b""
    offset = 26 + 2 + 12 * len(fields) + 4
    for tag, kind, count, data in fields:
        directory += struct.pack(endian + "HHI", tag, kind, count)
        if len(data) > 4:
            directory += struct.pack(endian + "I", offset + len(payload))
            payload += data
        else:
            directory += data.ljust(4, b"\0")
    return ((b"II" if endian == "<" else b"MM") + struct.pack(endian + "HI", 42, 8)
            + root + directory + b"\0" * 4 + payload)


class ReproTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.frames = self.root / "frames"
        self.frames.mkdir()
        self.events = self.root / "events.csv"
        self.settings = self.root / "settings.json"
        self.output = self.root / "result"
        self.configure()

    def configure(self, capture="internal", step=False, **kwargs):
        settings = dict(requested_interval_s=3, capture_path=capture, exposure_mode="A",
                        lighting="step" if step else "constant", clock_uncertainty_s=0.1,
                        clock_anchor=dict(camera_clock="2026:12:30 20:00:00.250", monotonic_s=1000))
        settings.update(kwargs)
        self.settings.write_text(json.dumps(settings))
        self.events.write_text("monotonic_s,event,amplitude_ev,filename,uncertainty_s,notes\n"
                               + ("1010,step,3,,,lamp on\n" if step else ""))

    def frame(self, counter, seconds, shutter=(1, 8), suffix=".ARW"):
        clock = f"2026:12:30 20:00:{seconds:02d}"
        data = tiff(clock, shutter, ">" if suffix == ".JPG" else "<")
        if suffix == ".JPG":
            data = b"Exif\0\0" + data
            data = b"\xff\xd8\xff\xe1" + struct.pack(">H", len(data) + 2) + data + b"\xff\xd9"
        (self.frames / f"DSC{counter:05d}{suffix}").write_bytes(data)

    def run_analysis(self, *extra, success=True):
        result = subprocess.run(
            [sys.executable, str(Path(analyze.__file__)), str(self.frames), str(self.events), str(self.settings),
             "--output", str(self.output), "--no-preview", *map(str, extra)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0 if success else 2, result.stderr)
        if not success:
            return result.stderr
        with (self.output / "frames.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        return rows, json.loads((self.output / "summary.json").read_text())

    def test_constant_outlier_first_frame_and_jpeg_pair(self):
        for i in range(12):
            self.frame(i + 1, i * 3, (1, 4) if i in (0, 6) else (1, 8))
        self.frame(7, 18, suffix=".JPG")
        rows, summary = self.run_analysis()
        self.assertEqual(len(rows), 12)
        self.assertEqual(summary["anomaly_frames"], [7])
        self.assertIn("first_frame_ev:brighter_setting", rows[0]["flags"])
        self.assertIn("constant_ev_outlier:brighter_setting", rows[6]["flags"])
        self.assertEqual(rows[6]["paired_jpeg"], "DSC00007.JPG")
        self.assertEqual(float(rows[6]["monotonic_s"]), 1018)
        self.assertEqual(float(rows[6]["ev"]), 6)
        self.assertAlmostEqual(float(rows[0]["comp_ev"]), -1 / 3)

    def test_step_delay_and_measured_light(self):
        self.configure(step=True)
        for i in range(12):
            self.frame(i + 1, i * 3, (1, 8) if i < 6 else (1, 64))
        light = self.root / "light.csv"
        light.write_text("monotonic_s,light_ev\n1005,10\n1012,13\n")
        _, summary = self.run_analysis("--light-csv", light)
        step = summary["step_responses"][0]
        self.assertEqual(step["status"], "settled")
        self.assertEqual(step["measured_step_ev"], 3)
        self.assertEqual(step["frames_before_response"], 2)
        self.assertEqual(step["frames_before_settling"], 2)
        self.assertEqual(summary["anomaly_frames"], [5, 6])

    def test_step_alignment_censors_lag(self):
        self.configure(step=True)
        self.events.write_text(self.events.read_text().replace("1010,", "1012,"))
        for i in range(12):
            self.frame(i + 1, i * 3, (1, 8) if i < 6 else (1, 64))
        _, summary = self.run_analysis()
        step = summary["step_responses"][0]
        self.assertEqual(step["status"], "response_timing_uncertain")
        self.assertEqual(step["ambiguous_frames"], [5])
        self.assertIsNone(step["frames_before_response"])

    def test_internal_external_comparison(self):
        for i in range(12):
            self.frame(i + 1, i * 3, (1, 4) if i == 6 else (1, 8))
        self.run_analysis()
        baseline = self.output / "summary.json"
        self.configure(capture="external")
        self.output = self.root / "external"
        self.frame(7, 18)
        _, summary = self.run_analysis("--compare-summary", baseline)
        self.assertTrue(summary["comparison"]["only_internal_candidates"])

    def test_gap_out_of_order_and_manual_time(self):
        self.frame(4, 6)
        self.frame(1, 0)
        self.frame(3, 9)
        self.events.write_text(self.events.read_text() + "1234,frame,,DSC00004.ARW,0.02,stopwatch\n")
        rows, _ = self.run_analysis()
        self.assertEqual([row["file_counter"] for row in rows], ["1", "3", "4"])
        self.assertIn("file_counter_discontinuity", rows[1]["flags"])
        self.assertIn("cadence_deviation", rows[1]["flags"])
        self.assertIn("clock_or_frame_order_reversal", rows[2]["flags"])
        self.assertEqual(float(rows[2]["monotonic_s"]), 1234)
        self.assertEqual(rows[2]["alignment_source"], "frame_event")

    def test_jpeg_exif_only_and_corrupt_input(self):
        self.frame(1, 0, suffix=".JPG")
        (self.frames / "DSC00002.JPG").write_bytes(b"\xff\xd8\xff\xe1\xff")
        rows, summary = self.run_analysis()
        self.assertEqual(rows[0]["camera_clock"], "2026:12:30 20:00:00.250")
        self.assertEqual(rows[0]["metering"], "multi")
        self.assertEqual(rows[0]["exposure_program"], "A")
        self.assertEqual(rows[0]["roi_source"], "exif_only")
        self.assertEqual(rows[1]["ev"], "")
        self.assertIn("EXIF", rows[1]["diagnostics"])
        self.assertEqual(summary["ev_frames"], 1)

    def test_iso_ramp_plateaus_handoff_and_missing_alignment(self):
        for suffix, levels, expected in (
            ("stall", [100, 100, 100, 100, 100], "iso_stall_candidate"),
            ("ceiling", [100, 100, 400, 400, 400], "configured_iso_max"),
            ("handoff", [100, 100, 125, 160, 200], None),
            ("unaligned", [100, 100, 100, 100, 100], "plateau_light_unconfirmed"),
        ):
            with self.subTest(suffix=suffix):
                self.configure(lighting="ramp", requested_interval_s=45,
                               iso_auto={"min": 100, "max": 400, "tv_limit_s": 30})
                self.events.write_text(self.events.read_text() + (
                    "1080,dim,-1,,,lamp position 2\n1125,dim,-1,,,lamp position 3\n"
                    "1170,dim,-1,,,lamp position 4\n" if suffix != "unaligned" else ""))
                self.output = self.root / suffix
                for index, iso in enumerate(levels):
                    clock = f"2026:12:30 20:{index * 45 // 60:02d}:{index * 45 % 60:02d}"
                    shutter = (8, 1) if index == 0 else (30, 1)
                    data = tiff(clock, shutter, iso=iso)
                    (self.frames / f"DSC{index + 1:05d}.ARW").write_bytes(data)
                rows, summary = self.run_analysis()
                result = summary["iso_analysis"]
                self.assertEqual(result["first_tv_limit_frame"], 2)
                self.assertEqual(summary["anomaly_frames"], [])
                if expected:
                    self.assertIn(expected, [run["status"] for run in result["plateaus"]])
                else:
                    self.assertEqual(result["iso_increases_while_tv_at_limit"], [3, 4, 5])
                    self.assertIn("iso_change_near_third_ev_grid", rows[2]["iso_flags"])

    def test_iso_sparse_sequence(self):
        self.configure(lighting="ramp", iso_auto={"min": 100, "max": 6400})
        self.frame(1, 0, (30, 1))
        _, summary = self.run_analysis()
        self.assertEqual(summary["iso_analysis"]["plateaus"], [])
        self.assertEqual(summary["iso_analysis"]["usable_frames"], 1)

    def test_parameters(self):
        self.configure(requested_interval_s=0)
        self.assertIn("requested_interval_s", self.run_analysis(success=False))
        self.configure(roi=[0.5, 0.5, 0.4, 0.6])
        self.assertIn("roi", self.run_analysis(success=False))
        self.configure()
        self.assertIn("no ARW/JPG", self.run_analysis(success=False))
        self.configure(step=True)
        self.events.write_text("monotonic_s,event,amplitude_ev\n1010,step,0\n")
        self.assertIn("nonzero", self.run_analysis(success=False))

    def test_bmp_roi_and_sips_jpeg_preview(self):
        # Two-row bottom-up 24-bit BMP with 2 bytes of row padding.
        pixels = bytes([0, 0, 0, 255, 255, 255, 0, 0, 40, 40, 40, 80, 80, 80, 0, 0])
        bmp = (b"BM" + struct.pack("<IHHI", 54 + len(pixels), 0, 0, 54)
               + struct.pack("<IiiHHIIiiII", 40, 2, 2, 1, 24, 0, len(pixels), 0, 0, 0, 0)
               + pixels)
        self.assertEqual(analyze.bmp_median(bmp, [0, 0, 1, 0.5]), 60)
        sips = shutil.which("sips")
        if sips:
            source = self.root / "source.bmp"
            source.write_bytes(bmp)
            jpeg = self.frames / "DSC00001.JPG"
            subprocess.run([sips, "-s", "format", "jpeg", str(source), "--out", str(jpeg)],
                           check=True, capture_output=True)
            args = type("Args", (), {"rawpy_module": None})()
            value, label, warning = analyze.roi_brightness(jpeg, None, args, dict(roi=[0, 0, 1, 1]), sips)
            self.assertEqual(label, "jpeg_display_luma", warning)
            self.assertGreater(value, 0)


if __name__ == "__main__":
    unittest.main()
