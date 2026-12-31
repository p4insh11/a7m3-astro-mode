"""Build reviewed experimental Lim28 single-byte RAM patch/restore, not a firmware updater.
No device I/O. Explicit opt-in; exact user stock image only."""
from pathlib import Path
import argparse, hashlib, re, subprocess
pa=argparse.ArgumentParser(description=__doc__)
pa.add_argument("av_cam",type=Path);pa.add_argument("out",type=Path)
pa.add_argument("--experimental",action="store_true",required=True)
pa.add_argument("--llvm",type=Path,default=Path("/opt/homebrew/opt/llvm/bin"))
pa.add_argument("--lld",type=Path,default=Path("/opt/homebrew/opt/lld/bin/ld.lld"))
a=pa.parse_args()
src=Path(__file__).resolve().parent
repo=src.parents[1]
sha=lambda b: hashlib.sha256(b).hexdigest()
STOCK_SHA="e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7"
IMAGE_SIZE=18449784
LINK_BASE=0x635c6000
WINDOW_VA=0x64689e00
TARGET_VA=0x64689e01
WINDOW_LEN=8
TARGET_OFF=1
STOCK_BYTE=0x00
PATCHED_BYTE=0x01
image=a.av_cam.read_bytes()
if len(image)!=IMAGE_SIZE or sha(image)!=STOCK_SHA:pa.error("wrong image; no override")
assert WINDOW_VA-TARGET_VA == -TARGET_OFF and TARGET_VA & 1 == 1
off=WINDOW_VA-LINK_BASE
assert off==0x010c3e00
stock=image[off:off+WINDOW_LEN]
assert len(stock)==WINDOW_LEN
# S4 static review: the 8-byte source option block at 0x64689e00 is all zero
# in this exact image; Lim28 is byte +1. Refuse if the image disagrees.
assert stock==bytes(WINDOW_LEN)
assert stock[TARGET_OFF]==STOCK_BYTE
patched=bytearray(stock)
patched[TARGET_OFF]=PATCHED_BYTE
assert patched!=stock and sum(x!=y for x,y in zip(stock,patched))==1
# Copy destination is overwritten by the RTOS and must never be a write target.
copy_off=(0x64689db7)-LINK_BASE
assert copy_off==0x010c3db7
offsets=[TARGET_OFF]
order=[0]
# Simulate each exact ordered prefix followed by its reverse; single byte is
# self-inverse, and OFF/ON restore round trips must leave neighbors untouched.
for n in range(len(offsets)+1):
    for initial,desired,seq in [(stock,patched,order),(patched,stock,order[::-1])]:
        b=bytearray(initial)
        for j in seq[:n]:
            k=offsets[j];b[k]=desired[k]
        for j in seq[:n][::-1]:
            k=offsets[j];b[k]=initial[k]
        assert b==initial
assert bytes(patched)[0]==STOCK_BYTE and patched[TARGET_OFF]==PATCHED_BYTE
assert bytes(patched)[2:]==bytes(stock)[2:]
a.out.mkdir(parents=True,exist_ok=True)
def arr(name,data):return "static const unsigned char "+name+"[] = {"+",".join(hex(x) for x in data)+"};\n"
(a.out/"patch_data.h").write_text(arr("stock",stock)+arr("patched",patched)+arr("offsets",offsets))
common=[str(a.llvm/"clang"),"--target=arm-linux-gnueabi","-march=armv5te","-marm","-mfloat-abi=soft","-c"]
flags=["-Os","-ffreestanding","-fno-builtin","-fno-pic","-fno-pie","-fno-stack-protector","-fno-unwind-tables","-fno-asynchronous-unwind-tables"]
def run(cmd):subprocess.run(cmd,check=True)
run(common+[str(src/"store.S"),"-o",str(a.out/"store.o")])
for restore in (False,True):
    name="a7m3_lim28_"+("off" if restore else "on")
    run(common+flags+(["-DRESTORE"] if restore else [])+["-I",str(a.out),str(src/"patch.c"),"-o",str(a.out/"patch.o")])
    meta=a.out/(name+".S")
    meta.write_text((src.parent/"r1_probe/meta.S").read_text().replace("a7m3_r1_probe",name))
    run(common+[str(meta),"-o",str(a.out/"meta.o")])
    ko=a.out/(name+".ko")
    run([str(a.lld),"-r",str(a.out/"patch.o"),str(a.out/"store.o"),str(a.out/"meta.o"),"-o",str(ko)])
    run([str(a.llvm/"llvm-objcopy"),"-R",".ARM.exidx","-R",".rel.ARM.exidx","-R",".ARM.extab","-R",".rel.ARM.extab",str(ko)])
    rel=subprocess.check_output([str(a.llvm/"llvm-readelf"),"-rW",str(ko)],text=True)
    assert set(re.findall(r"R_ARM_[A-Z0-9_]+",rel))<={"R_ARM_ABS32","R_ARM_CALL","R_ARM_JUMP24","R_ARM_V4BX"}
    nm=subprocess.check_output([str(a.llvm/"llvm-nm"),"-u",str(ko)],text=True)
    assert {line.split()[-1] for line in nm.splitlines() if line.strip()}=={"printk","probe_kernel_read","stop_machine","on_each_cpu"},nm
    assert "Relocation section '.rel__ex_table'" in rel
    print(name,ko.stat().st_size,sha(ko.read_bytes()))
print("ordered prefix rollback: PASS; target 0x64689e01 00->01; EXPERIMENTAL; RTOS pause/cache/CamShadow unverified; OFFLINE ONLY")
