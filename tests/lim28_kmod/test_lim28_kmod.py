"""Offline checks for the experimental Lim28 single-byte kernel modules.

No camera, no device I/O, no module loading. Verifies ELF layout, sections,
relocations, symbols, exception table, guarded STRB, module struct, embedded
window constants, self-reject/logging behavior, and ON/OFF restore logic.
"""
import hashlib
import os
import re
import struct
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
LLVM = Path(os.getenv("LLVM_BIN", "/opt/homebrew/opt/llvm/bin"))
TARGET_DIR = ROOT / "tools/lim28_kmod"
PATCH_C = TARGET_DIR / "patch.c"
STORE_S = TARGET_DIR / "store.S"
BUILD_PY = TARGET_DIR / "build.py"

STOCK_SHA = "e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7"
WINDOW_VA = 0x64689E00
TARGET_VA = 0x64689E01
TARGET_OFF = 1
WINDOW_LEN = 8
STOCK_WINDOW = bytes(WINDOW_LEN)
PATCHED_WINDOW = bytes([0, 1, 0, 0, 0, 0, 0, 0])
COPY_VA = 0x64689DB7
VERMAGIC = b"vermagic=3.0.27_nl-rt106+ SMP preempt mod_unload ARMv7 "
EXPECTED = {
    "a7m3_lim28_off.ko": (3924, "8b5d4834f62b331f42b2c90ca3e162d7e377fdcf9244b7b518e5fa55856e4ea3"),
    "a7m3_lim28_on.ko": (3908, "443b6b951be68c958e6662c829dbd8b3d9c954fe2947d26079c346f45ec4b7a7"),
}
ACTIONS = {"a7m3_lim28_on.ko": "PATCH", "a7m3_lim28_off.ko": "RESTORE"}
MODULE_NAMES = {"a7m3_lim28_on.ko": "a7m3_lim28_on", "a7m3_lim28_off.ko": "a7m3_lim28_off"}
ARM_RELOC = {2: "R_ARM_ABS32", 28: "R_ARM_CALL", 29: "R_ARM_JUMP24", 40: "R_ARM_V4BX"}
FORBIDDEN_IO = (
    "filp_open", "kernel_read", "kernel_write", "vfs_read", "vfs_write",
    "sys_open", "sys_read", "sys_write", "request_firmware",
    "call_usermodehelper", "copy_from_user", "copy_to_user",
    "register_chrdev", "misc_register", "device_create",
)


def llvm(tool, *args):
    return subprocess.check_output([str(LLVM / tool), *args], text=True)


class ElfFile:
    """Minimal ELF32 little-endian REL parser for the built modules."""
    SHF_WRITE, SHF_ALLOC, SHF_EXECINSTR = 1, 2, 4
    SHT_PROGBITS, SHT_SYMTAB, SHT_NOBITS, SHT_REL = 1, 2, 8, 9

    def __init__(self, path):
        self.path = Path(path)
        self.data = self.path.read_bytes()
        ident = self.data[:16]
        assert ident[:4] == b"\x7fELF"
        assert ident[4] == 1 and ident[5] == 1  # ELFCLASS32, little endian
        fields = struct.unpack_from("<HHIIIIIHHHHHH", self.data, 16)
        (self.e_type, self.e_machine, self.e_version, self.e_entry,
         self.e_phoff, self.e_shoff, self.e_flags, self.e_ehsize,
         self.e_phentsize, self.e_phnum, self.e_shentsize, self.e_shnum,
         self.e_shstrndx) = fields
        raw = []
        for index in range(self.e_shnum):
            off = self.e_shoff + index * self.e_shentsize
            raw.append(struct.unpack_from("<IIIIIIIIII", self.data, off))
        shstr = raw[self.e_shstrndx]
        shstr_data = self.data[shstr[4]:shstr[4] + shstr[5]]
        self.sections = []
        self.by_name = {}
        for index, item in enumerate(raw):
            (name_off, sh_type, sh_flags, sh_addr, sh_offset, sh_size,
             sh_link, sh_info, sh_addralign, sh_entsize) = item
            end = shstr_data.find(b"\0", name_off)
            name = shstr_data[name_off:end].decode() if end >= 0 else ""
            section = {
                "index": index, "name": name, "type": sh_type,
                "flags": sh_flags, "addr": sh_addr, "offset": sh_offset,
                "size": sh_size, "link": sh_link, "info": sh_info,
                "align": sh_addralign, "entsize": sh_entsize,
            }
            self.sections.append(section)
            self.by_name[name] = section

    def section_data(self, name):
        section = self.by_name[name]
        if section["type"] == self.SHT_NOBITS:
            return bytes(section["size"])
        start = section["offset"]
        return self.data[start:start + section["size"]]

    def symbols(self):
        section = self.by_name[".symtab"]
        strtab = self.sections[section["link"]]
        strings = self.data[strtab["offset"]:strtab["offset"] + strtab["size"]]
        result = []
        step = section["entsize"] or 16
        for off in range(section["offset"], section["offset"] + section["size"], step):
            name_off, value, size, info, other, shndx = struct.unpack_from("<IIIBBH", self.data, off)
            end = strings.find(b"\0", name_off)
            name = strings[name_off:end].decode() if name_off < len(strings) and end >= 0 else ""
            sym_type = info & 0xF
            if not name and sym_type == 3 and 0 < shndx < len(self.sections):
                name = self.sections[shndx]["name"]  # STT_SECTION display name
            sec_name = (self.sections[shndx]["name"] if 0 < shndx < len(self.sections)
                        else ("UND" if shndx == 0 else str(shndx)))
            result.append({
                "name": name, "value": value, "size": size,
                "bind": info >> 4, "type": sym_type, "other": other,
                "shndx": shndx, "section": sec_name, "index": len(result),
            })
        return result

    def relocations(self):
        symbols = self.symbols()
        result = []
        for section in self.sections:
            if section["type"] != self.SHT_REL:
                continue
            target = self.sections[section["info"]]
            target_data = self.section_data(target["name"])
            step = section["entsize"] or 8
            data = self.section_data(section["name"])
            for off in range(0, section["size"], step):
                r_offset, r_info = struct.unpack_from("<II", data, off)
                sym_index, r_type = r_info >> 8, r_info & 0xFF
                symbol = symbols[sym_index] if sym_index < len(symbols) else None
                addend = (struct.unpack_from("<I", target_data, r_offset)[0]
                          if r_type == 2 and r_offset + 4 <= len(target_data) else None)
                result.append({
                    "section": section["name"], "target_section": target["name"],
                    "offset": r_offset, "type": r_type,
                    "type_name": ARM_RELOC.get(r_type, "TYPE_%d" % r_type),
                    "symbol": symbol["name"] if symbol else "",
                    "symbol_index": sym_index, "addend": addend,
                })
        return result

    def sym(self, symbols, name):
        matches = [s for s in symbols if s["name"] == name]
        assert len(matches) == 1, (self.path.name, name, len(matches))
        return matches[0]

    def rodata_at(self, symbols, offset):
        for symbol in symbols:
            if (symbol["section"] == ".rodata" and symbol["type"] == 1
                    and symbol["value"] == offset):
                return symbol
        return None


def disassemble(path):
    return llvm("llvm-objdump", "-d", str(path))


def parse_functions(text):
    functions = {}
    current = None
    for line in text.splitlines():
        match = re.match(r"^([0-9a-f]+) <([^>]+)>:", line)
        if match:
            current = match.group(2)
            functions[current] = []
            continue
        if current is None:
            continue
        insn = re.match(r"^\s*([0-9a-f]+):\s+([0-9a-f]{8})\s+(.*)$", line)
        if insn:
            functions[current].append((int(insn.group(1), 16), insn.group(2), insn.group(3).strip()))
    return functions


def rodata_arg_for_compare(elf, symbols, functions):
    """Resolve the first two compare() arguments in run() to stock/patched."""
    relocs = elf.relocations()
    call_symbols = {r["offset"]: r["symbol"] for r in relocs
                    if r["target_section"] == ".text" and r["type"] == 28}
    rodata_slots = {r["offset"]: r["addend"] for r in relocs
                    if r["target_section"] == ".text" and r["symbol"] == ".rodata" and r["type"] == 2}
    regs = {}
    args = []
    for addr, word, text in functions["run"]:
        ldr = re.search(r"\bldr\s+(r\d+),\s*\[pc,[^\]]+\]\s*@\s*0x([0-9a-f]+)", text)
        if ldr:
            slot = int(ldr.group(2), 16)
            if slot in rodata_slots:
                symbol = elf.rodata_at(symbols, rodata_slots[slot])
                regs[ldr.group(1)] = symbol["name"] if symbol else None
            else:
                regs.pop(ldr.group(1), None)
        mov = re.match(r"mov\s+(r\d+),\s*(r\d+)\s*$", text)
        if mov and mov.group(2) in regs:
            regs[mov.group(1)] = regs[mov.group(2)]
        if call_symbols.get(addr) == "compare":
            args.append(regs.get("r0"))
    return args


def function_for_offset(functions, offset):
    for name, insns in functions.items():
        if not insns or name in (".fixup",):
            continue
        start = insns[0][0]
        end = max(addr for addr, _, _ in insns) + 4
        if start <= offset < end:
            return name
    return None


class ArtifactTests(unittest.TestCase):
    def test_sha256_records_sizes_and_hashes(self):
        lines = (HERE / "SHA256.txt").read_text().splitlines()
        recorded = {}
        for line in lines:
            match = re.fullmatch(r"([0-9a-f]{64})  (\S+)", line)
            self.assertIsNotNone(match, line)
            recorded[match.group(2)] = match.group(1)
        self.assertEqual(set(recorded), set(EXPECTED))
        for name, (size, digest) in EXPECTED.items():
            data = (HERE / name).read_bytes()
            self.assertEqual(len(data), size, name)
            self.assertEqual(hashlib.sha256(data).hexdigest(), digest, name)
            self.assertEqual(recorded[name], digest, name)

    def test_constants_and_source_gates(self):
        self.assertEqual(WINDOW_VA + TARGET_OFF, TARGET_VA)
        self.assertEqual(TARGET_VA & 1, 1)
        self.assertEqual(list(STOCK_WINDOW), [0] * WINDOW_LEN)
        self.assertEqual(list(PATCHED_WINDOW), [0, 1, 0, 0, 0, 0, 0, 0])
        self.assertEqual(PATCHED_WINDOW[TARGET_OFF], 1)
        self.assertEqual(COPY_VA, 0x64689DB7)
        build = BUILD_PY.read_text()
        for required in (
            STOCK_SHA, "IMAGE_SIZE=18449784", "LINK_BASE=0x635c6000",
            "WINDOW_VA=0x64689e00", "TARGET_VA=0x64689e01",
            "TARGET_OFF=1", "STOCK_BYTE=0x00", "PATCHED_BYTE=0x01",
            "copy_off==0x010c3db7", "assert stock==bytes(WINDOW_LEN)",
            "--experimental", "R_ARM_ABS32", ".rel__ex_table",
        ):
            self.assertIn(required, build)


class ElfBinaryTests(unittest.TestCase):
    def test_elf_header_sections_and_modinfo(self):
        for name in EXPECTED:
            with self.subTest(module=name):
                elf = ElfFile(HERE / name)
                self.assertEqual((elf.e_type, elf.e_machine, elf.e_version), (1, 40, 1))
                for section in (".text", ".rodata", ".fixup", "__ex_table",
                                ".rel__ex_table", ".modinfo",
                                ".gnu.linkonce.this_module", ".symtab", ".strtab"):
                    self.assertIn(section, elf.by_name)
                for removed in (".ARM.exidx", ".rel.ARM.exidx", ".ARM.extab", ".rel.ARM.extab"):
                    self.assertNotIn(removed, elf.by_name)
                fixup = elf.by_name[".fixup"]
                self.assertEqual(fixup["type"], 1)
                self.assertEqual(fixup["flags"] & (2 | 4), 2 | 4)
                ex = elf.by_name["__ex_table"]
                self.assertEqual(ex["type"], 1)
                self.assertEqual(ex["flags"] & 2, 2)
                self.assertEqual(ex["size"], 8)
                modinfo = elf.section_data(".modinfo")
                self.assertIn(b"license=GPL\0", modinfo)
                self.assertIn(b"depends=\0", modinfo)
                self.assertIn(VERMAGIC + b"\0", modinfo)
                module = elf.by_name[".gnu.linkonce.this_module"]
                self.assertEqual(module["size"], 0x13C)
                self.assertEqual(module["align"], 16)
                module_data = elf.section_data(".gnu.linkonce.this_module")
                module_name = MODULE_NAMES[name].encode() + b"\0"
                self.assertEqual(module_data[0x0C:0x0C + len(module_name)], module_name)
                self.assertEqual(module_data[0x0C + len(module_name):0xBC], bytes(0xBC - 0x0C - len(module_name)))
                self.assertEqual(module_data[0xBC:0x13C], bytes(0x80))

    def test_symbols_relocations_and_module_struct_links(self):
        for name in EXPECTED:
            with self.subTest(module=name):
                path = HERE / name
                elf = ElfFile(path)
                symbols = elf.symbols()
                relocs = elf.relocations()
                for reloc in relocs:
                    self.assertIn(reloc["type"], ARM_RELOC, reloc)
                readelf = llvm("llvm-readelf", "-rW", str(path))
                found_types = set(re.findall(r"R_ARM_[A-Z0-9_]+", readelf))
                self.assertLessEqual(found_types, set(ARM_RELOC.values()))
                self.assertIn("Relocation section '.rel__ex_table'", readelf)
                # Undefined imports are exactly the R4-style kernel interface set.
                undef = {s["name"] for s in symbols if s["bind"] == 1 and s["shndx"] == 0 and s["name"]}
                self.assertEqual(undef, {"printk", "probe_kernel_read", "stop_machine", "on_each_cpu"})
                # The only global definitions are the loader ABI and guarded store.
                defined_globals = {s["name"] for s in symbols if s["bind"] == 1 and s["shndx"] != 0 and s["name"]}
                self.assertEqual(defined_globals, {"__this_module", "init_module", "cleanup_module", "guarded_store8"})
                # No file/device IO or other unknown function symbols.
                all_names = {s["name"] for s in symbols}
                for forbidden in FORBIDDEN_IO:
                    self.assertNotIn(forbidden, all_names)
                # .rel__ex_table wires .text STRB and .fixup EFAULT pair.
                ex_relocs = [r for r in relocs if r["target_section"] == "__ex_table"]
                self.assertEqual([(r["offset"], r["type_name"], r["symbol"]) for r in ex_relocs],
                                 [(0, "R_ARM_ABS32", ".text"), (4, "R_ARM_ABS32", ".fixup")])
                # .gnu.linkonce.this_module init/cleanup slots at 0xbc and 0x134.
                mod_relocs = [r for r in relocs if r["target_section"] == ".gnu.linkonce.this_module"]
                self.assertEqual([(r["offset"], r["type_name"], r["symbol"]) for r in mod_relocs],
                                 [(0xBC, "R_ARM_ABS32", "init_module"),
                                  (0x134, "R_ARM_ABS32", "cleanup_module")])
                # Extern calls present in .rel.text.
                text_calls = {r["symbol"] for r in relocs
                              if r["target_section"] == ".text" and r["type"] == 28}
                self.assertLessEqual({"stop_machine", "on_each_cpu", "printk",
                                      "probe_kernel_read", "guarded_store8", "compare"}, text_calls)
                # Types and sizes for loader ABI.
                self.assertEqual(elf.sym(symbols, "__this_module")["size"], 0x13C)
                self.assertEqual(elf.sym(symbols, "__this_module")["section"], ".gnu.linkonce.this_module")
                for func in ("init_module", "cleanup_module", "guarded_store8"):
                    sym = elf.sym(symbols, func)
                    self.assertEqual((sym["type"], sym["section"]), (2, ".text"))
                self.assertEqual(elf.sym(symbols, "guarded_store8")["size"], 12)

    def test_rodata_window_constants_and_target_literals(self):
        for name in EXPECTED:
            with self.subTest(module=name):
                elf = ElfFile(HERE / name)
                symbols = elf.symbols()
                rodata = elf.section_data(".rodata")
                self.assertEqual(len(rodata), 2 * WINDOW_LEN)
                self.assertIn(rodata, (STOCK_WINDOW + PATCHED_WINDOW,
                                       PATCHED_WINDOW + STOCK_WINDOW))
                for sym_name, expected in (("stock", STOCK_WINDOW), ("patched", PATCHED_WINDOW)):
                    sym = elf.sym(symbols, sym_name)
                    self.assertEqual((sym["type"], sym["size"], sym["section"]), (1, WINDOW_LEN, ".rodata"))
                    self.assertEqual(rodata[sym["value"]:sym["value"] + WINDOW_LEN], expected)
                text = elf.section_data(".text")
                # Only the verified image addresses appear as image-range literal words.
                image_words = set()
                for off in range(0, len(text) - 3, 4):
                    word = struct.unpack_from("<I", text, off)[0]
                    if 0x63000000 <= word <= 0x65000000:
                        image_words.add(word)
                self.assertEqual(image_words, {WINDOW_VA, TARGET_VA})
                for forbidden in (COPY_VA, 0x64689DC6, 0x64689E03, 0x64689DB8):
                    for section in (".text", ".rodata", ".rodata.str1.1"):
                        self.assertNotIn(struct.pack("<I", forbidden), elf.section_data(section))

    def test_guarded_write_strb_fixup_and_exception_entry(self):
        for name in EXPECTED:
            with self.subTest(module=name):
                path = HERE / name
                elf = ElfFile(path)
                symbols = elf.symbols()
                dis = disassemble(path)
                functions = parse_functions(dis)
                funcs = functions["guarded_store8"]
                self.assertEqual(len(funcs), 3)
                addr, word, text = funcs[0]
                self.assertEqual(word, "e5c01000")
                self.assertRegex(text, r"^strb\s+r1,\s*\[r0\]$")
                self.assertRegex(funcs[1][2], r"^mov\s+r0,\s*#0$")
                self.assertRegex(funcs[2][2], r"^bx\s+lr$")
                self.assertNotIn("strh", dis)
                store_sym = elf.sym(symbols, "guarded_store8")
                self.assertEqual(addr, store_sym["value"])
                self.assertEqual(funcs[-1][0] + 4 - funcs[0][0], store_sym["size"])
                self.assertEqual(elf.section_data(".fixup"), struct.pack("<II", 0xE3E0000D, 0xE12FFF1E))
                self.assertIn("mvn\tr0, #13", dis)
                ex_data = elf.section_data("__ex_table")
                fault_offset, fixup_offset = struct.unpack("<II", ex_data)
                self.assertEqual(fault_offset, store_sym["value"])
                self.assertEqual(fixup_offset, 0)
                self.assertEqual(elf.section_data(".text")[fault_offset:fault_offset + 4],
                                 struct.pack("<I", 0xE5C01000))
                self.assertEqual(elf.section_data(".fixup")[fixup_offset:fixup_offset + 4],
                                 struct.pack("<I", 0xE3E0000D))
                # All calls to guarded_store8 are inside the stop_machine callback run().
                relocs = elf.relocations()
                calls = [r for r in relocs if r["target_section"] == ".text"
                         and r["type"] == 28 and r["symbol"] == "guarded_store8"]
                self.assertEqual(len(calls), 2)
                for call in calls:
                    self.assertEqual(function_for_offset(functions, call["offset"]), "run")
                # Self-reject: init_module ends with mvn r0, #124 (-125); cleanup is bx lr only.
                init_codes = [word for _, word, _ in functions["init_module"]]
                self.assertIn("e3e0007c", init_codes)
                self.assertEqual(functions["cleanup_module"][0][1], "e12fff1e")
                self.assertEqual(elf.sym(symbols, "cleanup_module")["size"], 4)

    def test_on_off_constants_are_swapped_and_log_markers_distinct(self):
        for name in EXPECTED:
            with self.subTest(module=name):
                path = HERE / name
                elf = ElfFile(path)
                symbols = elf.symbols()
                functions = parse_functions(disassemble(path))
                args = rodata_arg_for_compare(elf, symbols, functions)
                action = ACTIONS[name]
                if action == "PATCH":
                    self.assertEqual(args[:2], ["patched", "stock"])
                else:
                    self.assertEqual(args[:2], ["stock", "patched"])
                rodata_relocs = [r for r in elf.relocations()
                                 if r["target_section"] == ".text" and r["symbol"] == ".rodata" and r["type"] == 2]
                resolved = []
                for reloc in rodata_relocs:
                    sym = elf.rodata_at(symbols, reloc["addend"])
                    resolved.append(sym["name"] if sym else None)
                if action == "PATCH":
                    self.assertEqual(resolved.count("patched"), 2)
                    self.assertEqual(resolved.count("stock"), 1)
                else:
                    self.assertEqual(resolved.count("stock"), 2)
                    self.assertEqual(resolved.count("patched"), 1)
                strings = elf.section_data(".rodata.str1.1")
                self.assertIn(b"a7m3_lim28: " + action.encode() + b"_OK", strings)
                self.assertIn(b"a7m3_lim28: " + action.encode() + b"_REFUSED", strings)
                self.assertIn(b"a7m3_lim28: " + action.encode() + b"_FAILED", strings)
                self.assertIn(b"already", strings)
                self.assertIn(b"changed", strings)
                other = "RESTORE" if action == "PATCH" else "PATCH"
                self.assertNotIn(other.encode() + b"_OK", strings)
                self.assertNotIn(other.encode() + b"_REFUSED", strings)
                self.assertNotIn(other.encode() + b"_FAILED", strings)


class SourceGuardTests(unittest.TestCase):
    def test_patch_c_interface_guards_and_self_reject(self):
        text = PATCH_C.read_text()
        externs = set(re.findall(r"extern\s+[^;]*?\b(\w+)\s*\(", text))
        self.assertEqual(externs, {"probe_kernel_read", "guarded_store8", "printk",
                                   "stop_machine", "on_each_cpu"})
        for token in FORBIDDEN_IO:
            self.assertNotRegex(text, r"\b%s\b" % re.escape(token))
        self.assertIn("return -125;", text)
        self.assertIn("probe_kernel_read(actual,(const void *)WINDOW,N)", text)
        self.assertIn("guarded_store8((volatile unsigned char *)(WINDOW+off),desired[off])", text)
        self.assertIn("stop_machine(run,0,0)", text)
        self.assertIn("if(touched) on_each_cpu(flush_local,0,1)", text)
        self.assertIn("#define WINDOW 0x64689e00UL", text)
        self.assertIn("#define N 8", text)
        self.assertIn("#define COUNT 1", text)
        self.assertIn("#define FROM patched", text)
        self.assertIn("#define TO stock", text)
        self.assertIn('#define ACTION "RESTORE"', text)
        self.assertIn("#define FROM stock", text)
        self.assertIn("#define TO patched", text)
        self.assertIn('#define ACTION "PATCH"', text)
        self.assertIn("order[COUNT-1-i]", text)
        self.assertIn(".inst 0xf57ff04f", text)  # DSB
        self.assertIn(".inst 0xf57ff06f", text)  # ISB
        self.assertIn("c7, c10, 1", text)  # clean D-cache line by MVA
        self.assertIn("c7, c1, 0", text)  # ICIALLU
        self.assertIn("c7, c5, 0", text)  # ICIALLUIS per CPU
        self.assertIn("cleanup_module(void) {}", text)

    def test_store_s_single_strb_and_exception_table(self):
        text = STORE_S.read_text()
        self.assertIn("strb r1,[r0]", text)
        self.assertNotIn("strh", text)
        self.assertNotIn("ldrb", text)
        self.assertIn(".section .fixup", text)
        self.assertIn("mvn r0,#13", text)
        self.assertIn(".section __ex_table", text)
        self.assertIn(".word 1b,2b", text)


class Lim28Model:
    """Host model mirroring patch.c (single-byte guarded write state machine)."""
    def __init__(self, action, window, probe_fault=False, store_fault=False,
                 after_store=None, stop_machine_fault=None):
        assert action in ("PATCH", "RESTORE")
        self.action = action
        self.window = bytearray(window)
        self.probe_fault = probe_fault
        self.store_fault = store_fault
        self.after_store = after_store
        self.stop_machine_fault = stop_machine_fault
        self.FROM = PATCHED_WINDOW if action == "RESTORE" else STOCK_WINDOW
        self.TO = STOCK_WINDOW if action == "RESTORE" else PATCHED_WINDOW
        self.touched = 0
        self.result = 5
        self.last_target = 0
        self.before_byte = 0
        self.store_attempts = []
        self.writes = []
        self.target_flushes = 0
        self.local_flushes = 0
        self.logs = []

    def compare(self, expected):
        if self.probe_fault:
            return -14
        actual = bytes(self.window)
        self.last_target = actual[TARGET_OFF]
        return 0 if actual == bytes(expected) else -22

    def store(self, desired):
        value = desired[TARGET_OFF]
        self.store_attempts.append((TARGET_OFF, value))
        if self.store_fault:
            return -14
        self.window[TARGET_OFF] = value
        self.writes.append((TARGET_OFF, value))
        if self.after_store:
            self.after_store(self.window)
        return 0

    def flush_target(self):
        self.target_flushes += 1

    def run(self):
        if self.compare(self.TO) == 0:
            self.result = 1
            self.before_byte = self.last_target
            return 0
        rc = self.compare(self.FROM)
        if rc:
            self.result = 2
            return rc
        self.before_byte = self.last_target
        intermediate = bytearray(self.FROM)
        n = 0
        self.touched = 1
        rc = self.store(self.TO)
        if rc == 0:
            n = 1
            intermediate[TARGET_OFF] = self.TO[TARGET_OFF]
        if n == 1:
            self.flush_target()
            if self.compare(self.TO) == 0:
                self.result = 0
                return 0
        if self.compare(intermediate) != 0:
            self.flush_target()
            self.result = 4
            return -5
        while n:
            n -= 1
            if self.store(self.FROM) != 0:
                self.flush_target()
                self.result = 4
                return -5
        self.flush_target()
        if self.compare(self.FROM):
            self.result = 4
            return -5
        self.result = 3
        return -5

    def init_module(self):
        self.result = 5
        self.before_byte = 0
        self.last_target = 0
        if self.stop_machine_fault is not None:
            rc = self.stop_machine_fault
        else:
            rc = self.run()
        if self.touched:
            self.local_flushes += 1
        if rc == 0 and self.result in (0, 1) and self.compare(self.TO) == 0:
            state = "already" if self.result else "changed"
            self.logs.append(
                "<6>a7m3_lim28: %s_OK %s target %02x->%02x 8-byte window verified; experimental"
                % (self.action, state, self.before_byte, self.last_target))
        elif self.result == 2:
            self.logs.append(
                "<4>a7m3_lim28: %s_REFUSED window/byte signature mismatch rc=%d target=%02x; no write"
                % (self.action, rc, self.last_target))
        elif self.result == 3:
            self.logs.append(
                "<3>a7m3_lim28: %s_FAILED store error or unchanged input; STOP" % self.action)
        else:
            self.logs.append(
                "<2>a7m3_lim28: %s_FAILED critical rc=%d state=%d target=%02x; STOP, do not shoot"
                % (self.action, rc, self.result, self.last_target))
        return -125


class LogicSimulationTests(unittest.TestCase):
    def run_module(self, model):
        rc = model.init_module()
        self.assertEqual(rc, -125)
        return rc

    def test_on_changes_only_target_byte_and_off_restores(self):
        on = Lim28Model("PATCH", STOCK_WINDOW)
        self.run_module(on)
        self.assertEqual(on.result, 0)
        self.assertEqual(bytes(on.window), PATCHED_WINDOW)
        self.assertEqual(on.store_attempts, [(TARGET_OFF, 0x01)])
        self.assertEqual(on.writes, [(TARGET_OFF, 0x01)])
        self.assertEqual(on.local_flushes, 1)
        self.assertGreaterEqual(on.target_flushes, 1)
        self.assertEqual(on.logs, ["<6>a7m3_lim28: PATCH_OK changed target 00->01 8-byte window verified; experimental"])
        off = Lim28Model("RESTORE", bytes(on.window))
        self.run_module(off)
        self.assertEqual(off.result, 0)
        self.assertEqual(bytes(off.window), STOCK_WINDOW)
        self.assertEqual(off.store_attempts, [(TARGET_OFF, 0x00)])
        self.assertEqual(off.writes, [(TARGET_OFF, 0x00)])
        self.assertEqual(off.local_flushes, 1)
        self.assertEqual(off.logs, ["<6>a7m3_lim28: RESTORE_OK changed target 01->00 8-byte window verified; experimental"])
        self.assertEqual(bytes(on.window)[:1] + bytes(on.window)[2:], bytes(STOCK_WINDOW)[:1] + bytes(STOCK_WINDOW)[2:])

    def test_already_states_are_read_only(self):
        on = Lim28Model("PATCH", PATCHED_WINDOW)
        self.run_module(on)
        self.assertEqual(on.result, 1)
        self.assertEqual(on.store_attempts, [])
        self.assertEqual(on.writes, [])
        self.assertEqual(on.touched, 0)
        self.assertEqual(on.target_flushes, 0)
        self.assertEqual(on.local_flushes, 0)
        self.assertEqual(bytes(on.window), PATCHED_WINDOW)
        self.assertEqual(on.logs, ["<6>a7m3_lim28: PATCH_OK already target 01->01 8-byte window verified; experimental"])
        off = Lim28Model("RESTORE", STOCK_WINDOW)
        self.run_module(off)
        self.assertEqual(off.result, 1)
        self.assertEqual(off.store_attempts, [])
        self.assertEqual(off.writes, [])
        self.assertEqual(off.touched, 0)
        self.assertEqual(off.local_flushes, 0)
        self.assertEqual(off.logs, ["<6>a7m3_lim28: RESTORE_OK already target 00->00 8-byte window verified; experimental"])

    def test_unknown_window_or_probe_fault_refuses_without_write(self):
        cases = [
            ("PATCH", bytes([0, 2, 0, 0, 0, 0, 0, 0]), False),
            ("PATCH", bytes([1, 0, 0, 0, 0, 0, 0, 0]), False),  # LGA neighbor differs
            ("PATCH", bytes(STOCK_WINDOW), True),
            ("RESTORE", bytes([0, 2, 0, 0, 0, 0, 0, 0]), False),
            ("RESTORE", bytes([1, 1, 0, 0, 0, 0, 0, 0]), False),  # neighbor differs
            ("RESTORE", bytes(PATCHED_WINDOW), True),
            ("PATCH", bytes([0, 1, 0, 1, 0, 0, 0, 0]), False),  # SHD neighbor differs
        ]
        for action, window, probe_fault in cases:
            with self.subTest(action=action, window=list(window), probe=probe_fault):
                model = Lim28Model(action, window, probe_fault=probe_fault)
                self.run_module(model)
                self.assertEqual(model.result, 2)
                self.assertEqual(model.store_attempts, [])
                self.assertEqual(model.writes, [])
                self.assertEqual(model.touched, 0)
                self.assertEqual(model.target_flushes, 0)
                self.assertEqual(model.local_flushes, 0)
                self.assertEqual(bytes(model.window), window)
                self.assertIn(action + "_REFUSED", model.logs[-1])
                self.assertIn("no write", model.logs[-1])

    def test_store_fault_fails_without_retry(self):
        on = Lim28Model("PATCH", STOCK_WINDOW, store_fault=True)
        self.run_module(on)
        self.assertEqual(on.result, 3)
        self.assertEqual(on.store_attempts, [(TARGET_OFF, 0x01)])  # single attempt only
        self.assertEqual(on.writes, [])
        self.assertEqual(bytes(on.window), STOCK_WINDOW)
        self.assertEqual(on.local_flushes, 1)
        self.assertEqual(on.logs, ["<3>a7m3_lim28: PATCH_FAILED store error or unchanged input; STOP"])
        off = Lim28Model("RESTORE", PATCHED_WINDOW, store_fault=True)
        self.run_module(off)
        self.assertEqual(off.result, 3)
        self.assertEqual(off.store_attempts, [(TARGET_OFF, 0x00)])
        self.assertEqual(off.writes, [])
        self.assertEqual(bytes(off.window), PATCHED_WINDOW)
        self.assertEqual(off.logs, ["<3>a7m3_lim28: RESTORE_FAILED store error or unchanged input; STOP"])

    def test_post_write_race_is_critical_and_never_rewrites(self):
        def neighbor_race(window):
            window[2] = 0xAA

        on = Lim28Model("PATCH", STOCK_WINDOW, after_store=neighbor_race)
        self.run_module(on)
        self.assertEqual(on.result, 4)
        self.assertEqual(len(on.store_attempts), 1)
        self.assertEqual(on.writes, [(TARGET_OFF, 0x01)])
        self.assertIn("PATCH_FAILED critical", on.logs[-1])
        self.assertIn("STOP, do not shoot", on.logs[-1])

        def lost_write(window):
            window[TARGET_OFF] = 0x01

        off = Lim28Model("RESTORE", PATCHED_WINDOW, after_store=lost_write)
        self.run_module(off)
        self.assertEqual(off.result, 4)
        self.assertEqual(len(off.store_attempts), 1)
        self.assertEqual(off.writes, [(TARGET_OFF, 0x00)])
        self.assertIn("RESTORE_FAILED critical", off.logs[-1])

    def test_stop_machine_fault_reports_critical_failed(self):
        model = Lim28Model("PATCH", STOCK_WINDOW, stop_machine_fault=-5)
        self.run_module(model)
        self.assertEqual(model.result, 5)
        self.assertEqual(model.writes, [])
        self.assertEqual(model.touched, 0)
        self.assertEqual(model.logs, ["<2>a7m3_lim28: PATCH_FAILED critical rc=-5 state=5 target=00; STOP, do not shoot"])

    def test_repeated_on_off_roundtrip_is_exact_inverse(self):
        window = STOCK_WINDOW
        for _ in range(3):
            on = Lim28Model("PATCH", window)
            self.run_module(on)
            self.assertEqual(on.writes, [(TARGET_OFF, 0x01)])
            self.assertEqual(len(on.window), WINDOW_LEN)
            self.assertEqual(bytes(on.window)[0:1] + bytes(on.window)[2:],
                             window[0:1] + window[2:])
            off = Lim28Model("RESTORE", bytes(on.window))
            self.run_module(off)
            self.assertEqual(off.writes, [(TARGET_OFF, 0x00)])
            self.assertEqual(bytes(off.window), window)
        # Single-byte order reversed is itself; ON and OFF write the same offset only.
        self.assertEqual(TARGET_OFF, 1)
        self.assertEqual(list(STOCK_WINDOW).index(0), 0)


if __name__ == "__main__":
    unittest.main()
