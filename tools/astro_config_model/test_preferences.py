"""Offline ASTRO preference-format experiment. No device or filesystem I/O.
This is a host design model, not a camera config format or a deployment component.
"""
from dataclasses import dataclass
from itertools import product
import struct
import unittest
import zlib


@dataclass(frozen=True)
class Preferences:
    mode: int = 0
    brightness: int = 0
    evf: int = 0
    bulb_test: int = 0


DEFAULT = Preferences()
_HEADER = struct.Struct('<4sI4I')
_RECORD = struct.Struct('<4sI4II')
_MAGIC = b'ASTP'
_VERSION = 1
_LIMITS = (3, 2, 2, 2)


def encode(p):
    values = (p.mode, p.brightness, p.evf, p.bulb_test)
    if any(type(v) is not int or not 0 <= v < limit
           for v, limit in zip(values, _LIMITS)):
        raise ValueError('invalid preference')
    body = _HEADER.pack(_MAGIC, _VERSION, *values)
    return body + struct.pack('<I', zlib.crc32(body))


def decode(data):
    """Strict decode: only an exact valid, known record is accepted."""
    if len(data) != _RECORD.size:
        raise ValueError('bad length')
    magic, version, *values, checksum = _RECORD.unpack(data)
    if magic != _MAGIC or version != _VERSION:
        raise ValueError('unsupported format')
    if checksum != zlib.crc32(data[:-4]):
        raise ValueError('checksum mismatch')
    if any(v >= limit for v, limit in zip(values, _LIMITS)):
        raise ValueError('invalid preference')
    return Preferences(*values)


def inspect_record(data):
    """Return desired preferences and validation status, never applied state."""
    if data is None:
        return DEFAULT, 'missing'
    try:
        return decode(data), 'valid'
    except ValueError:
        return DEFAULT, 'invalid'


class PreferenceTests(unittest.TestCase):
    def test_all_24_preference_combinations(self):
        for fields in product(*(range(n) for n in _LIMITS)):
            with self.subTest(fields=fields):
                p = Preferences(*fields)
                self.assertEqual(inspect_record(encode(p)), (p, 'valid'))

    def test_all_prefix_truncations_and_single_bit_faults(self):
        for fields in product(*(range(n) for n in _LIMITS)):
            record = encode(Preferences(*fields))
            for cut in range(len(record)):
                self.assertEqual(inspect_record(record[:cut]), (DEFAULT, 'invalid'))
            for pos in range(len(record)):
                for bit in range(8):
                    changed = bytearray(record)
                    changed[pos] ^= 1 << bit
                    self.assertEqual(inspect_record(changed), (DEFAULT, 'invalid'))

    def test_unsupported_version_and_range_even_with_valid_checksum(self):
        for fields in ((2, 0, 0, 0, 0), (1, 3, 0, 0, 0),
                       (1, 0, 2, 0, 0), (1, 0, 0, 2, 0), (1, 0, 0, 0, 2)):
            body = _HEADER.pack(_MAGIC, *fields)
            record = body + struct.pack('<I', zlib.crc32(body))
            self.assertEqual(inspect_record(record), (DEFAULT, 'invalid'))

    def test_missing_and_trailing_bytes(self):
        self.assertEqual(inspect_record(None), (DEFAULT, 'missing'))
        self.assertEqual(inspect_record(encode(DEFAULT) + b'\x00'), (DEFAULT, 'invalid'))

    def test_invalid_inputs_rejected(self):
        for bad in (Preferences(-1), Preferences(3), Preferences(0, 2),
                    Preferences(0, 0, 2), Preferences(0, 0, 0, 2),
                    Preferences(True)):
            with self.assertRaises(ValueError):
                encode(bad)

    def test_off_preserves_dependent_preferences(self):
        p = Preferences(0, 1, 1, 0)
        self.assertEqual(inspect_record(encode(p)), (p, 'valid'))
        # OFF preserves preferences, not a claim that either display is active.


if __name__ == '__main__':
    unittest.main(verbosity=2)
