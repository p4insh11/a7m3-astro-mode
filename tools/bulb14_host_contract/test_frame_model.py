import os
from itertools import product
from pathlib import Path as FilePath
from struct import unpack_from
import unittest

from contract import BASE
from frame_model import Frame, GROUP_A, GROUP_B, PAIRS, Path, compare


class FrameModelTests(unittest.TestCase):
    def test_exhaustive_ordinary_paths(self):
        ids = tuple(PAIRS) + tuple(PAIRS.values()) + (0x2F,)
        cases = product(ids, range(0x23), (0, 1, 2, 3), (0, 1, 2),
                        (0, 0x40, None), (0, 1, 2, None), (0, 6),
                        (False, True), (0, 1), (0, 1), (0, 1))
        for i, mode, f3c, f40, g, g2, cls, override, s1, s2, r4_gate in cases:
            frame = Frame(i, mode, cls, f3c, f40, g, g2,
                          i if override else 0, s1, s2, r4_gate)
            stock, r4, scheme = compare(frame)
            group = (mode in GROUP_A and cls == 0
                     or mode in GROUP_B and f40 == 1)
            common = (i in PAIRS and group and f3c in (1, 2)
                      and (g == 0x40 or g2 == 1))
            tail = common and not override
            self.assertEqual(stock, Path(PAIRS.get(i) if tail and not (s1 or s2)
                                        else None, i, tail and not (s1 or s2)))
            self.assertEqual(r4, Path(PAIRS.get(i) if tail and not (s2 and r4_gate)
                                     else None, i, tail and not (s2 and r4_gate)))
            self.assertEqual(scheme, Path(PAIRS[i], PAIRS[i], False)
                             if common and cls == 0 else stock)

    def test_group_b_classification_and_override_differences(self):
        stock, r4, scheme = compare(Frame(0x0B, 1, classification=2))
        self.assertEqual(stock, Path(0x37, 0x0B, True))
        self.assertEqual(r4, stock)
        self.assertEqual(scheme, stock)  # The hook abstains, tail still maps.
        stock, r4, scheme = compare(Frame(0x0B, 0, override_86=0x0B))
        self.assertEqual(stock, Path(None, 0x0B, False))
        self.assertEqual(r4, stock)
        self.assertEqual(scheme, Path(0x37, 0x37, False))

    def test_off_and_guard_divergence(self):
        frame = Frame(0x35, 0, tail_7f6=1, tail_6390=1, tail_1b8=1)
        stock, r4, scheme = compare(frame)
        self.assertEqual(r4, stock)
        self.assertEqual(scheme, Path(0x38, 0x38, False))
        self.assertEqual(compare(frame, enabled=False)[2], stock)

    @unittest.skipUnless(os.environ.get("BULB14_STOCK_IMAGE"), "no image fixture")
    def test_mode_groups_against_image_tbh(self):
        image = FilePath(os.environ["BULB14_STOCK_IMAGE"]).read_bytes()
        table = 0x6391C152
        self.assertEqual(image[table - BASE - 4:table - BASE],
                         bytes.fromhex("df e8 13 f0"))
        slots = unpack_from("<34H", image, table - BASE)
        targets = [table + 2 * slot for slot in slots]
        self.assertEqual(GROUP_A, {i for i, t in enumerate(targets) if t == 0x6391C196})
        self.assertEqual(GROUP_B, {i for i, t in enumerate(targets) if t == 0x6391C232})
