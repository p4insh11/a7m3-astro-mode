"""Offline binary audit and synthetic log contract."""
import re
import subprocess
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ELF = HERE.parents[1] / "tests/e25_native_dump/e25_native_dump.elf"
LLVM = Path("/opt/homebrew/opt/llvm/bin")

def check_sample(lines):
    records = list(zip(lines[::2], lines[1::2]))
    if len(lines) % 2 or any(not re.fullmatch("[0-9a-f]{8}", value) for _, value in records):
        raise ValueError("Invalid key/value record")
    pairs = [(key, int(value, 16)) for key, value in records]
    if [v for k, v in pairs if k == "E25D_ROOT_INDEX"] != list(range(12)):
        raise ValueError("Incomplete root capture")
    slots = [i for i, (k, _) in enumerate(pairs) if k == "E25D_SLOT_OFFSET"]
    if len(slots) != 10:
        raise ValueError("Incomplete slot capture")
    for i in slots:
        fields = pairs[i+1:i+5]
        if [key for key, _ in fields] != ["E25D_ACTUAL", "E25D_EXPECTED", "E25D_READ_OK", "E25D_MATCH"]:
            raise ValueError("Incomplete slot record")
        actual, expected, readable, match = [value for _, value in fields]
        if readable not in (0, 1) or match != int(bool(readable) and actual == expected):
            raise ValueError("Inconsistent slot result")

class DumpTests(unittest.TestCase):
    def test_binary_and_source_io(self):
        imports = subprocess.check_output([LLVM / "llvm-nm", "-D", ELF], text=True)
        names = set(re.findall(r"\bU (\w+)", imports))
        self.assertIn("pread", names)
        self.assertLessEqual(names, set(
            "__libc_start_main open close read pread write fopen fgets fclose sscanf strcmp strstr strtoul usleep memcpy memset".split()))
        dynamic = subprocess.check_output([LLVM / "llvm-readelf", "-d", ELF], text=True)
        self.assertNotIn("TEXTREL", dynamic)
        source = (HERE / "probe.c").read_text()
        self.assertEqual(re.findall(r'\bopen\((?!const)([^;]+?),\s*([0-9]+)\)', source),
                         [('p', '0'), ('"/proc/163/mem"', '0'), ('"/proc/163/pagemap"', '0')])
        self.assertTrue(all(fd == "1" for fd in re.findall(r'\bwrite\((?!int)([^,]+),', source)))

    def test_synthetic_log_with_changed_and_unreadable_slots(self):
        fields = [("ROOT_INDEX", i) for i in range(12)]
        for i in range(10):
            fields.extend([("SLOT_OFFSET", i), ("ACTUAL", int(i != 0)),
                           ("EXPECTED", 1), ("READ_OK", int(i != 1)), ("MATCH", int(i > 1))])
        lines = [line for key, value in fields for line in (f"E25D_{key}", f"{value:08x}")]
        check_sample(lines)
        with self.assertRaises(ValueError):
            check_sample(lines[:-2])
        with self.assertRaises(ValueError):
            check_sample(lines[:-1]+["00000000"])

if __name__ == "__main__":
    unittest.main()
