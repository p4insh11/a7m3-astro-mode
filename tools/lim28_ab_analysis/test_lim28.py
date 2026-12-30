import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

import lim28
from metrics import CROSS, SAME, correlation, photometry, spectrum, topology


CFA = [["R", "G"], ["G", "B"]]
BLACK = [[512, 512], [512, 512]]


class MetricsTests(unittest.TestCase):
    def test_neighbors_and_zero_denominator(self):
        image = np.full((13, 15), 512)
        image[4, 5] = image[3, 4] = 525
        self.assertEqual(topology(image, (0, 1), SAME, 520)["above_rate"], 1)
        self.assertEqual(topology(image, (0, 1), CROSS, 520)["equal_rate"], 1)
        self.assertIsNone(topology(image, (0, 1), CROSS, 999)["above_rate"])

    def test_fft_axis_and_correlation(self):
        row = 100*np.cos(2*np.pi*np.arange(64)/8)
        plane = np.tile(row, (64, 1))
        result = spectrum(plane)
        self.assertAlmostEqual(abs(result["peak_fx"]), 1/8)
        self.assertEqual(result["peak_fy"], 0)
        self.assertEqual(np.shape(result["power_bins"]), (16, 16))
        self.assertAlmostEqual(correlation(plane[1:], plane[:-1]), 1)
        self.assertIsNone(correlation(np.ones(8), np.ones(8)))

    def test_psf_and_hot_pixel(self):
        y, x = np.mgrid[:40, :40]
        dark = np.full((40, 40), 512)
        image = dark + np.round(400*np.exp(-((x-20)**2+(y-19)**2)/2)).astype(int)
        args = (CFA, BLACK, 16383, 20, 19, 32)
        result = photometry(image, dark, *args)
        self.assertEqual(result["status"], "ok")
        self.assertAlmostEqual(result["psf_fwhm_moment"], 2.355, delta=0.05)
        self.assertAlmostEqual(result["psf_centroid_dx"], 0)
        self.assertGreater(result["core_flux"]["G"], 0)
        self.assertGreater(result["flux"]["G"], result["core_flux"]["G"])
        self.assertAlmostEqual(result["color_ratios"]["R/G"], 0.5, delta=0.05)
        dark[19, 20] = 600
        self.assertEqual(photometry(image, dark, *args)["status"], "hot_pixel_overlap")
        dark[19, 20] = 512
        image[19, 20] = 16383
        self.assertEqual(photometry(image, dark, *args)["status"], "saturated")

    def test_dark_decision(self):
        def item(eq, above):
            value = {"n": 100, "equal_rate": eq, "above_rate": above}
            return {"phases": {"00": {"color": "G", "cross8": value}}}
        limits = dict(min_centers=5, min_stock_equal=0.8, min_b_change=0.5,
                      max_restore_difference=0.05)
        a, b, restored = item(0.99, 0.01), item(0.03, 0.97), item(0.97, 0.03)
        self.assertEqual(lim28.dark_checks(4, [a, b, restored], limits)[0], "pass")
        self.assertEqual(lim28.dark_checks(4, [a, a, restored], limits)[0], "fail")
        self.assertEqual(lim28.dark_checks(4, [b, b, b], limits)[0], "unconfirmed")
        self.assertEqual(lim28.dark_checks(3.2, [b, b, b], limits)[0], "pass")
        self.assertEqual(lim28.dark_checks(3.2, [b, a, b], limits)[0], "fail")


class PackageTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(dir="/tmp")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        lim28.templates(self.root / "templates", 1)
        self.capture = self.root / "samples.csv"
        self.seed = self.root / "seed"
        self.seed.write_text("local test seed")
        self.metrics = self.root / "metrics.json"
        self.mapping = self.root / "mapping.json"
        self.rows = [row for row in lim28.csv_rows(self.root / "templates/capture.csv")
                     if row["scene"] == "dark" and row["exposure_s"] == "4.0"]
        for index, row in enumerate(self.rows):
            row.update(path=f"local-frame-{index}.npz", sample_id=str(index),
                       temperature_c="15", slot="1", volume_generation="v1",
                       readout="mechanical", optics="fixed", probe_ref="local log")
            image = np.full((32, 32), 512, dtype=np.uint16)
            image[12, 12] = 540+index
            np.savez(self.root / row["path"], codes=image, cfa=CFA, black=BLACK,
                     white=16383, bits=14)
        self.write_capture()

    def write_capture(self):
        with self.capture.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, lim28.FIELDS)
            writer.writeheader()
            writer.writerows(self.rows)

    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-B", lim28.__file__, *map(str, args)],
                              capture_output=True, text=True)

    def measure(self):
        return self.run_cli("measure", self.capture, self.seed, self.metrics, self.mapping)

    def test_templates_blind_map_and_decision(self):
        self.assertEqual(len(lim28.csv_rows(self.root / "templates/capture.csv")), 18)
        self.assertIn("恢复 A", (self.root / "templates/capture.md").read_text())
        result = self.measure()
        self.assertEqual(result.returncode, 0, result.stderr)
        metrics_text = self.metrics.read_text()
        self.assertNotIn("local-frame", metrics_text)
        self.assertNotIn("A_restore", metrics_text)
        self.assertNotIn("local log", metrics_text)
        samples = lim28.read_json(self.mapping)["samples"]
        for key, record in samples.items():
            self.assertEqual(key, lim28.blind_id("local test seed", record["sha256"]))
            self.assertNotEqual(key, lim28.blind_id("different seed", record["sha256"]))
        review = self.root / "templates/review.json"
        out = self.root / "decision"
        result = self.run_cli("assess", self.metrics, self.mapping, self.seed, review, out)
        self.assertEqual(result.returncode, 0, result.stderr)
        verdict = lim28.read_json(out / "decision.json")
        self.assertEqual(verdict["status"], "unconfirmed")
        self.assertEqual(len(verdict["exposures"]), 3)
        self.seed.write_text("wrong")
        self.assertNotEqual(self.run_cli("assess", self.metrics, self.mapping, self.seed,
                                         review, self.root / "wrong").returncode, 0)

    def test_registered_star_capture(self):
        star = dict(self.rows[0], scene="star", pair_id="stars-4-01", path="star.npz",
                    sample_id="s0", dark_id="0", stars='{"star01":[16,16]}')
        y, x = np.mgrid[:32, :32]
        image = np.round(512 + 400*np.exp(-((x-16)**2+(y-16)**2)/2)).astype(np.uint16)
        np.savez(self.root / star["path"], codes=image, cfa=CFA, black=BLACK,
                 white=16383, bits=14)
        self.rows.append(star)
        self.write_capture()
        result = self.measure()
        self.assertEqual(result.returncode, 0, result.stderr)
        key = lim28.blind_id("local test seed", lim28.file_hash(self.root / star["path"]))
        sample = lim28.read_json(self.metrics)["samples"][key]
        self.assertEqual(sample["stars"]["star01"]["status"], "ok")

    def test_missing_and_corrupt_input(self):
        path = self.root / self.rows[0]["path"]
        path.unlink()
        self.assertEqual(self.measure().returncode, 1)
        self.assertFalse(self.metrics.exists())
        path.write_bytes(b"bad archive")
        result = self.measure()
        self.assertEqual(result.returncode, 1)
        self.assertIn("sample ", result.stderr)
        self.assertFalse(self.mapping.exists())

    def test_bad_arw(self):
        try:
            import rawpy  # noqa: F401
        except ImportError:
            self.skipTest("rawpy is optional for synthetic input")
        path = self.root / "bad.arw"
        path.write_bytes(b"not an ARW")
        self.rows[0]["path"] = path.name
        self.write_capture()
        self.assertEqual(self.measure().returncode, 1)

    def test_record_conflicts(self):
        self.rows[1]["group"] = self.rows[0]["group"]
        self.write_capture()
        self.assertIn("repeated group", self.measure().stderr)
        self.rows[1]["group"] = "B"
        self.rows[1]["sha256"] = "0"*64
        self.write_capture()
        self.assertIn("hash mismatch", self.measure().stderr)


if __name__ == "__main__":
    unittest.main()
