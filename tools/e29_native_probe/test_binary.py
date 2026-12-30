"""Verify the staged standalone probe with the local LLVM toolchain."""
import re
import subprocess
import unittest
from pathlib import Path

BIN = Path("/opt/homebrew/opt/llvm/bin")
ELF = Path(__file__).resolve().parents[2] / "tests/e29_native_probe/e29_native_probe.elf"


def llvm(tool, *args):
    return subprocess.check_output([BIN / tool, *args, ELF], text=True)


class ProbeBinaryTests(unittest.TestCase):
    def test_imports_restrict_process_access_to_reads(self):
        names = set(re.findall(r"\bU (\w+)", llvm("llvm-nm", "-D")))
        self.assertIn("pread", names)
        self.assertLessEqual(names, {
            "__libc_start_main", "open", "close", "read", "pread", "write",
            "fopen", "fgets", "fclose", "sscanf", "strcmp", "strstr",
            "strtoul", "usleep", "memcpy", "memset",
        })

    def test_size_and_text_relocation(self):
        sizes = re.findall(r"^\.(?:text|rodata)\s+(\d+)", llvm("llvm-size", "-A"), re.M)
        self.assertEqual(len(sizes), 2)
        self.assertLessEqual(sum(map(int, sizes)), 4096)
        self.assertNotIn("TEXTREL", llvm("llvm-readelf", "-d"))


if __name__ == "__main__":
    unittest.main()
