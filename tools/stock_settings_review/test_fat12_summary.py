"""Synthetic FAT12 data only; no file or device writes."""
import struct
import unittest
from fat12_summary import compare


def image(c=2, payload=b'hello', bad=False):
    d = bytearray(32*512)
    struct.pack_into('<HBHBHHBH', d, 11, 512, 1, 1, 1, 16, 32, 0xf8, 1)
    d[510:512] = b'\x55\xaa'
    d[512:515] = b'\xf8\xff\xff'
    i = 512 + c + c//2
    v = d[i] | d[i+1]<<8
    q = c if bad else 0xfff
    v = (v & 0x000f) | (q<<4) if c&1 else (v & 0xf000) | q
    d[i:i+2] = struct.pack('<H',v)
    d[1024:1035] = b'TEST    BIN'
    d[1035] = 0x20
    struct.pack_into('<HI', d, 1050, c, len(payload))
    start=1536+(c-2)*512
    d[start:start+len(payload)] = payload
    return bytes(d)


class TestSummary(unittest.TestCase):
    def test_identical(self):
        x=compare(image(),image());self.assertEqual(x['common_unchanged'],1);self.assertEqual(x['logical_byte_distance'],0)

    def test_content_and_reallocation(self):
        x=compare(image(),image(3,b'hellA'));self.assertEqual(x['logical_byte_distance'],1);self.assertEqual(x['content_and_allocation_changed'],1);self.assertEqual(x['changed_size'],0)

    def test_reallocation_only(self):
        x=compare(image(),image(3));self.assertEqual(x['allocation_changed'],1);self.assertEqual(x['common_changed'],0)

    def test_refuse_cycle(self):
        with self.assertRaises(ValueError):compare(image(),image(bad=True))

    def test_refuse_truncation(self):
        with self.assertRaises(ValueError):compare(image(),image()[:-1])


if __name__ == '__main__':
    unittest.main()
