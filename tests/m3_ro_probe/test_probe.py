import importlib.util
import os
import signal
import hashlib
import base64
import shutil
import tempfile
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "tools/m3_ro_probe/probe.c"
ELF = Path(__file__).with_name("m3_ro_probe.elf")
LLVM = Path(os.getenv("LLVM_BIN", "/opt/homebrew/opt/llvm/bin"))
spec = importlib.util.spec_from_file_location("check_m3", SOURCE.with_name("check.py"))
stage_spec = importlib.util.spec_from_file_location("stage_m3", SOURCE.with_name("stage.py"))
stage = importlib.util.module_from_spec(stage_spec)
stage_spec.loader.exec_module(stage)
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


def synthetic(root="5", mask=3, ticks=range(102, 15100, 1000), counts="1,0"):
    def line(tag, seq, tick, bits, data):
        return f"{tag} 1 00abcdef {seq} {tick} linux_cs 0 12 {bits} {data}\n"
    lines = [
        line("M3_BEGIN", 0, 100, 0, "P1"),
        line("M3_STOCK_PRE", 1, 101, 1, "root,event,render"),
    ]
    for tick in ticks:
        lines.append(line("M3_HEARTBEAT", len(lines), tick, 0, counts))
        lines.append(line("M3_SAMPLE", len(lines), tick + 1, mask,
                          root + ",1,0,00000000,2," + ",".join(["0"] * 10)))
    lines.append(line("M3_STOCK_POST", len(lines), 15100, 1, "root,event,render"))
    lines.append(line("M3_END_READ_ONLY", len(lines), 15100, 0, "normal"))
    return "".join(lines)



def actions():
    return checker.parse_actions({
        "run": "00abcdef", "epoch": 12,
        "windows": [{"action": name, "begin": 102+1000*i, "end": 200+1000*i}
                    for i, name in enumerate(checker.ACTIONS)],
    })


class LogTests(unittest.TestCase):
    def test_clean_run_partial_evidence(self):
        result = checker.check(synthetic(), {"root_selection": [5]}, actions())
        self.assertEqual(result["run"], "pass")
        self.assertEqual(result["fields"], {"root_selection": "stock"})
        self.assertEqual(result["unconfirmed"]["mode"], "no_independent_stock_baseline")
        self.assertIn("bulb14_g_g2_and_capture", result["unconfirmed"])

    def test_absent_baseline(self):
        result = checker.check(synthetic())
        self.assertEqual(result["unconfirmed"]["root_selection"], "no_independent_stock_baseline")

    def test_wrong_baseline(self):
        result = checker.check(synthetic(), {"root_selection": [4]}, actions())
        self.assertEqual(result["run"], "failed")
        self.assertEqual(result["fields"]["root_selection"], "failed")

    def test_malformed_and_incomplete(self):
        original = synthetic()
        for log in (original.rsplit("\n", 2)[0] + "\n", original[:-1],
                    original.replace(" 12 3 5,", " 13 3 5,"),
                    original.replace(" 15100 ", " 1100 "),
                    original.replace("M3_SAMPLE", "M3_DROP"),
                    synthetic(mask=1)):
            with self.subTest(log=log):
                self.assertEqual(checker.check(log)["run"], "failed")

    def test_stop_preserved(self):
        log = synthetic().replace("M3_END_READ_ONLY", "M3_STOP").replace(" normal", " mem_permission_denied")
        result = checker.check(log, {"root_selection": [5]}, actions())
        self.assertIn("stop mem_permission_denied", result["errors"])
        self.assertNotEqual(result["fields"].get("root_selection"), "stock")

    def test_late_single_heartbeat_zero_candidate_forgery(self):
        forged = synthetic(ticks=[15090], counts="0,0", mask=3)
        result = checker.check(forged, {"mode": [2]}, actions())
        self.assertEqual(result["run"], "failed")
        self.assertNotIn("mode", result["fields"])
        self.assertIn("first heartbeat exceeded 20 seconds", result["gaps"])

    def test_missing_heartbeats_or_actions_unconfirmed(self):
        for log, table in ((synthetic(), None), (synthetic(ticks=[15090]), actions())):
            result = checker.check(log, {"mode": [2]}, table)
            self.assertEqual(result["run"], "unconfirmed")
            self.assertNotEqual(result["fields"].get("mode"), "stock")

    def test_action_window_checks_run_identity_and_full_sample(self):
        identity, windows = actions()
        result = checker.check(synthetic(), {"mode": [2]}, (identity, windows))
        self.assertEqual(result["fields"]["mode"], "stock")
        wrong = checker.check(synthetic(), {"mode": [2]}, ((0, 0), windows))
        self.assertEqual(wrong["run"], "failed")
        absent = [(name, start+5, end) for name, start, end in windows]
        lacking = checker.check(synthetic(), {"mode": [2]}, (identity, absent))
        self.assertEqual(lacking["run"], "unconfirmed")
        self.assertNotEqual(lacking["fields"].get("mode"), "stock")

    def test_missing_vmflags_is_explicitly_unconfirmed(self):
        begin = synthetic().splitlines()[0]
        log = begin + "\nM3_UNCONFIRMED 1 00abcdef 1 102 linux_cs 0 12 0 vmflags_unavailable\n"
        result = checker.check(log, {"mode": [2]})
        self.assertEqual(result["run"], "unconfirmed")
        self.assertIn("vmflags_unavailable", result["gaps"])
        self.assertNotIn("mode", result["fields"])
        self.assertEqual(checker.check(log + begin + "\n")["run"], "failed")

    def test_hard_timeout_truncation_and_late_end(self):
        log = synthetic()
        for incomplete in (log.rsplit("\n", 3)[0]+"\n",
                           log.replace(" 15100 linux_cs", " 15601 linux_cs")):
            self.assertEqual(checker.check(incomplete, {"mode": [2]}, actions())["run"], "failed")


class ProbeFixtureTests(unittest.TestCase):
    def test_mapping_proof_batch_relocation_and_deadline(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            command = Path(tmp) / "probe_fixture"
            subprocess.run([os.getenv("CC", "cc"), "-ffreestanding", "-fno-builtin",
                            str(Path(__file__).with_name("probe_fixture.c")), "-o", command],
                           check=True)
            result = subprocess.run([command], capture_output=True, text=True, timeout=5)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            deadline = subprocess.run([command, "deadline"], timeout=5)
            self.assertEqual(deadline.returncode, -signal.SIGALRM)


class StageTests(unittest.TestCase):
    def run_stage(self, fault, stalled=False):
        with tempfile.TemporaryDirectory(dir="/tmp") as temp:
            root = Path(temp).resolve()
            pinned = root / "staging"
            diverted = root / "wrong"
            tools = root / "bin"
            for directory in (pinned, diverted, tools):
                directory.mkdir()
            stat = tools / "stat"
            stat.write_text(
                "#!/bin/sh\ncase \"$*\" in\n"
                f"'-f -c %t .') [ '{fault}' = wrong_fs ] && echo ef53 || echo 1021994;;\n"
                f"'-c %d .') case \"$PWD\" in *.d) [ '{fault}' = changed ] && echo 8 || echo 7;; *) echo 7;; esac;;\n"
                f"'-c %d:%i .') echo 7:42;;\n'-c %d:%i {pinned}') "
                f"[ '{fault}' = remount ] && echo 8:43 || echo 7:42;;\n"
                "'-c %a .') echo 700;;\n'-c %u .') id -u;;\nesac\n"
            )
            stat.chmod(0o755)
            # Simulate detaching the visible pathname after cwd was pinned, but
            # before creation. A following absolute write would land in wrong/.
            mkdir = tools / "mkdir"
            mkdir.write_text(
                "#!/bin/sh\n"
                f"if [ '{fault}' = remount ]; then mv '{pinned}' '{root / 'old'}'; "
                f"ln -s '{diverted}' '{pinned}'; fi\n"
                'exec /bin/mkdir "$@"\n'
            )
            mkdir.chmod(0o755)
            search_path = f"{tools}:/bin:/usr/bin:/sbin:/usr/sbin"
            box_path = root / "busybox"
            if fault in {"busybox_stat", "missing_stat"}:
                search_path = str(tools)
                stat.rename(root / "stat-applet")
                for tool in ("df", "chmod", "rm", "id", "awk", "sha256sum", "base64", "timeout"):
                    (tools / tool).symlink_to(shutil.which(tool))
                if fault == "busybox_stat":
                    box_path.write_text(
                        "#!/bin/sh\ncase $1 in\n"
                        f"--list) echo stat;;\nstat) shift; exec '{root / 'stat-applet'}' \"$@\";;\n"
                        "*) exit 127;;\nesac\n"
                    )
                    box_path.chmod(0o755)
            dummy = root / "child"
            dummy.write_text("#!/bin/sh\nprintf 'first log line\n'\n" +
                             ("trap '' TERM INT; exec sleep 20\n" if stalled else "exit 3\n"))
            dummy.chmod(0o755)
            mounts = root / "mounts"
            mounts.write_text(f"tmpfs {pinned} {'ext4' if fault == 'mount_row' else 'tmpfs'} rw 0 0\n")
            blob = ELF.read_bytes()
            command = (stage.render(blob, hashlib.sha256(blob).hexdigest(), "0123456789abcdef")
                       .replace("/tmp_network", str(pinned))
                       .replace("/proc/mounts", str(mounts))
                       .replace("PATH=/bin:/usr/bin:/sbin:/usr/sbin",
                                f"PATH={search_path}")
                       .replace("/bin/busybox /usr/bin/busybox", f"{box_path} {root}/absent")
                       .replace("158 ./m3_ro_probe.elf", f"1 {dummy}"))
            if fault == "hash":
                command = command.replace(hashlib.sha256(blob).hexdigest(), "0"*64)
            script = root / "outside-staging.sh"
            script.write_text(command)
            launch = ["/bin/sh", script] if fault in {"file", "mount_row"} else ["/bin/sh"]
            result = subprocess.run(launch, input=command if len(launch) == 1 else None,
                                    text=True, capture_output=True, timeout=5)
            location = root / "old" if fault == "remount" else pinned
            logs = [(log.parent.joinpath("m3_ro_probe.elf").read_bytes(), log.read_text())
                    for log in location.glob("*.d/m3ro.log")]
            artifacts = list(location.glob("*.d/m3_ro_probe.elf"))
            self.assertEqual(list(location.glob("*.d/m3_ro_probe.b64")), [])
            self.assertEqual(list(diverted.iterdir()), [])
            return result, logs, len(artifacts)

    @unittest.skipUnless(shutil.which("timeout"), "host timeout unavailable")
    def test_wrong_filesystem_and_changed_directory_create_no_payload_or_log(self):
        for fault in ("wrong_fs", "changed"):
            result, logs, artifacts = self.run_stage(fault)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertEqual((logs, artifacts), ([], 0))

    @unittest.skipUnless(shutil.which("timeout"), "host timeout unavailable")
    def test_path_replacement_stays_on_pinned_filesystem(self):
        result, logs, artifacts = self.run_stage("remount")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("staging_changed", result.stderr)
        self.assertEqual((logs, artifacts), ([], 0))

    @unittest.skipUnless(shutil.which("timeout"), "host timeout unavailable")
    def test_independent_watchdog_keeps_partial_log(self):
        result, logs, _ = self.run_stage("none", stalled=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("M3_STAGE_EXIT", result.stdout)
        self.assertEqual(logs, [(ELF.read_bytes(), "first log line\n")])

    def test_rendered_lines_and_payload(self):
        blob = ELF.read_bytes()
        digest = hashlib.sha256(blob).hexdigest()
        script = stage.render(blob, digest, "0123456789abcdef")
        self.assertTrue(all(len(line) <= 512 for line in script.encode("ascii").splitlines(keepends=True)))
        chunks = re.findall(r"'([A-Za-z0-9+/=]+)' >>m3_ro_probe\.b64", script)
        self.assertGreater(len(chunks), 1)
        self.assertEqual(hashlib.sha256(base64.b64decode("".join(chunks), validate=True)).hexdigest(),
                         digest)

    @unittest.skipUnless(shutil.which("timeout"), "host timeout unavailable")
    def test_hash_failure_cleans_temporary_payload(self):
        result, logs, artifacts = self.run_stage("hash")
        self.assertEqual(result.returncode, 2)
        self.assertIn("staging_hash", result.stderr)
        self.assertEqual((logs, artifacts), ([], 1))

    @unittest.skipUnless(shutil.which("timeout"), "host timeout unavailable")
    def test_busybox_stat_without_path_symlink(self):
        result, logs, artifacts = self.run_stage("busybox_stat")
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertEqual(artifacts, 1)
        self.assertEqual(logs, [(ELF.read_bytes(), "first log line\n")])

    @unittest.skipUnless(shutil.which("timeout"), "host timeout unavailable")
    def test_missing_stat_fails_before_staging(self):
        result, logs, artifacts = self.run_stage("missing_stat")
        self.assertEqual(result.returncode, 2)
        self.assertIn("M3_STAGE_STOP missing_stat", result.stderr)
        self.assertEqual((logs, artifacts), ([], 0))

    def test_compact_input(self):
        blob = ELF.read_bytes()
        digest = hashlib.sha256(blob).hexdigest()
        script = stage.render(blob, digest, compact=True)
        self.assertLess(len(script.splitlines()), len(stage.render(blob, digest).splitlines()))
        self.assertTrue(all(len(line) <= 2000 for line in script.encode("ascii").splitlines(keepends=True)))
        chunks = re.findall(r"'([A-Za-z0-9+/=]+)' >>m3_ro_probe\.b64", script)
        self.assertEqual(base64.b64decode("".join(chunks), validate=True), blob)

    @unittest.skipUnless(shutil.which("timeout"), "host timeout unavailable")
    def test_file_execution_checks_mount_independent_of_script_location(self):
        result, logs, artifacts = self.run_stage("file")
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertEqual((len(logs), artifacts), (1, 1))
        result, logs, artifacts = self.run_stage("mount_row")
        self.assertIn("M3_STAGE_STOP staging_mount_row", result.stderr)
        self.assertEqual((logs, artifacts), ([], 0))

    def test_generator_rejects_mismatched_hash(self):
        with self.assertRaisesRegex(ValueError, "rejected"):
            stage.render(ELF.read_bytes(), "0"*64)


class BinaryTests(unittest.TestCase):
    def llvm(self, tool, *args):
        return subprocess.check_output([LLVM / tool, *args, ELF], text=True)

    def test_arm_and_size(self):
        header = self.llvm("llvm-readelf", "-h", "-l", "-d")
        self.assertRegex(header, r"Machine:\s+ARM")
        self.assertRegex(header, r"Type:\s+EXEC")
        self.assertIn("/lib/ld-linux.so.3", header)
        self.assertIn("[libc.so.6]", header)
        self.assertNotIn("TEXTREL", header)
        self.assertNotRegex(header, r"GNU_STACK[^\n]*RWE")
        self.assertEqual(header.count("(NEEDED)"), 1)
        sizes = dict(re.findall(r"^(\.[\w.]+)\s+(\d+)\s+", self.llvm("llvm-size", "-A"), re.M))
        self.assertLessEqual(ELF.stat().st_size, 16384)
        self.assertLessEqual(int(sizes[".text"]) + int(sizes[".rodata"]), 7168)
        self.assertLessEqual(int(sizes[".bss"]), 96 * 1024)

    def test_imports_and_io_modes(self):
        names = set(re.findall(r"\bU (\w+)", self.llvm("llvm-nm", "-D")))
        self.assertTrue({"pread", "read", "open", "write", "fopen"} <= names)
        self.assertLessEqual(names, {
            "__libc_start_main", "__errno_location", "open", "close", "read",
            "pread", "write", "fopen", "fgets", "fclose", "feof", "ferror",
            "getpid", "snprintf", "sscanf", "strcmp", "strstr", "strtoul",
            "usleep", "signal", "memcpy", "memset", "__fxstat64", "alarm",
            "sigemptyset", "sigaddset", "sigprocmask", "mmap", "munmap", "fstatfs", "getpagesize", "__fxstatat64",
        })
        source = SOURCE.read_text()
        self.assertEqual(re.findall(r'\bopen\((.*?)\)', source)[1:],
                         ['p,0', '".",0', '"/proc/163/mem",0', '"/proc/163/pagemap",0'])
        self.assertEqual(re.findall(r'\bfopen\((.*?)\)', source)[1:],
                         ['"/proc/uptime","r"', '"/proc/163/stat","r"', '"/proc/self/maps","r"',
                          '"/proc/163/smaps","r"', '"/proc/meminfo","r"'])
        self.assertEqual(re.findall(r'\bwrite\((.*?)\)', source)[1:],
                         ["1,log_ring+tail,contiguous"])
        self.assertIn("alarm", names)
        self.assertIn("sigprocmask", names)
        self.assertEqual(re.findall(r"\bmmap\((.*?)\)", source)[1:], ["0,PAGE,0,2,f,0"])
        strings = self.llvm("llvm-strings")
        self.assertNotRegex(strings, r"/(?:dev|sys|mnt|tmp|etc)/|O_RDWR|O_WRONLY|ptrace|ioctl")


if __name__ == "__main__":
    unittest.main()
