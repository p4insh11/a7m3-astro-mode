"""Generate a fixed-address, read-only, self-rejecting probe for offline review.
No camera communication. Firmware-provided bytes generated only in local output.
Do not deploy until the runtime preflight and loader policy have been checked."""
from pathlib import Path
import hashlib, argparse, subprocess
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("av_cam",type=Path)
p.add_argument("out",type=Path)
p.add_argument("--sync",action="store_true",help="Build Linux synchronization dry run, not a patch")
p.add_argument("--llvm",type=Path,default=Path("/opt/homebrew/opt/llvm/bin"))
p.add_argument("--lld",type=Path,default=Path("/opt/homebrew/opt/lld/bin/ld.lld"))
a=p.parse_args()
image=a.av_cam.read_bytes()
if len(image)!=18449784 or hashlib.sha256(image).hexdigest()!="e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7":
    p.error("unexpected stock image; no override")
block=image[0x356292:0x356292+96]
assert hashlib.sha256(block).hexdigest()=="863ca0547ec902d5f2e18aa2ae867316ea02a3805c34fc5080f78cbff87fa7fa"
a.out.mkdir(parents=True,exist_ok=True)
(a.out/"expected.h").write_text("static const unsigned char expected[96] = {"+",".join(hex(b) for b in block)+"};\n")
src=Path(__file__).resolve().parent
cc=str(a.llvm/"clang")
common=[cc,"--target=arm-linux-gnueabi","-march=armv5te","-marm","-mfloat-abi=soft","-c"]
flags=["-Os","-ffreestanding","-fno-builtin","-fno-pic","-fno-pie","-fno-stack-protector","-fno-unwind-tables","-fno-asynchronous-unwind-tables"]
subprocess.run(common+flags+["-I",str(a.out),str(src/("sync_probe.c" if a.sync else "probe.c")),"-o",str(a.out/"probe.o")],check=True)
meta=a.out/"meta.S"
name="a7m3_sync_probe" if a.sync else "a7m3_r1_probe"
meta.write_text((src/"meta.S").read_text().replace("a7m3_r1_probe",name))
subprocess.run(common+[str(meta),"-o",str(a.out/"meta.o")],check=True)
ko=a.out/(name+".ko")
subprocess.run([str(a.lld),"-r",str(a.out/"probe.o"),str(a.out/"meta.o"),"-o",str(ko)],check=True)
subprocess.run([str(a.llvm/"llvm-objcopy"),"-R",".ARM.exidx","-R",".rel.ARM.exidx","-R",".ARM.extab","-R",".rel.ARM.extab",str(ko)],check=True)
import re
rel=subprocess.check_output([str(a.llvm/"llvm-readelf"),"-rW",str(ko)],text=True)
types=set(re.findall(r"R_ARM_[A-Z0-9_]+",rel))
assert types <= {"R_ARM_ABS32","R_ARM_CALL","R_ARM_JUMP24","R_ARM_V4BX"},types
print("relocations:",sorted(types))
nm=subprocess.check_output([str(a.llvm/"llvm-nm"),"-u",str(ko)],text=True)
expected_und={"printk","probe_kernel_read"}
if a.sync: expected_und |= {"stop_machine","on_each_cpu"}
assert {line.split()[-1] for line in nm.splitlines() if line.strip()}==expected_und,nm
print(ko,ko.stat().st_size,hashlib.sha256(ko.read_bytes()).hexdigest())
print("OFFLINE_BUILD_ONLY; do not load before remaining preflight")
