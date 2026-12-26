"""Build reviewed experimental RAM patch/restore, not a firmware updater.
No device I/O. Explicit opt-in; exact user stock image only."""
from pathlib import Path
import argparse, hashlib, json, struct, subprocess, re
pa=argparse.ArgumentParser(description=__doc__)
pa.add_argument("av_cam",type=Path);pa.add_argument("out",type=Path)
pa.add_argument("--experimental",action="store_true",required=True)
pa.add_argument("--llvm",type=Path,default=Path("/opt/homebrew/opt/llvm/bin"))
pa.add_argument("--lld",type=Path,default=Path("/opt/homebrew/opt/lld/bin/ld.lld"))
a=pa.parse_args()
src=Path(__file__).resolve().parent
sha=lambda b: hashlib.sha256(b).hexdigest()
image=a.av_cam.read_bytes()
if len(image)!=18449784 or sha(image)!="e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7":pa.error("wrong image; no override")
base=0x635c6000
off=0x63d7f358-base
stock=image[off:off+62];patch=bytearray(stock)
# Nine original LDRH instructions are each replaced independently by MOVS r0,#imm8.
offsets=[0x04+6*i for i in range(8)]+[0x34]
original=[0x8800,0x8860,0x88a0,0x88e0,0x8920,0x8960,0x89a0,0x89e0,0x8a20]
coefficients=[54,0,0,183,16,0,19,0,16]
for k,old,value in zip(offsets,original,coefficients):
    assert struct.unpack_from("<H",stock,k)[0]==old and 0<=value<=255
    struct.pack_into("<H",patch,k,0x2000|value)
# Check that no byte outside the nine instruction slots changes.
assert all(x==y or (i&~1) in offsets for i,(x,y) in enumerate(zip(stock,patch)))
order=[3,6,0,4,8,1,2,5,7]
for n in range(10):
    for initial,desired,seq in [(stock,patch,order),(patch,stock,order[::-1])]:
        b=bytearray(initial)
        for j in seq[:n]:
            k=offsets[j];b[k:k+2]=desired[k:k+2]
        for j in seq[:n][::-1]:
            k=offsets[j];b[k:k+2]=initial[k:k+2]
        assert b==initial
a.out.mkdir(parents=True,exist_ok=True)
def arr(name,data):return "static const unsigned char "+name+"[] = {"+",".join(hex(x) for x in data)+"};\n"
(a.out/"patch_data.h").write_text(arr("stock",stock)+arr("patched",patch)+arr("offsets",offsets))
common=[str(a.llvm/"clang"),"--target=arm-linux-gnueabi","-march=armv5te","-marm","-mfloat-abi=soft","-c"]
flags=["-Os","-ffreestanding","-fno-builtin","-fno-pic","-fno-pie","-fno-stack-protector","-fno-unwind-tables","-fno-asynchronous-unwind-tables"]
def run(cmd):subprocess.run(cmd,check=True)
run(common+[str(src/"store.S"),"-o",str(a.out/"store.o")])
for restore in (False,True):
    name="a7m3_d12_red_"+("off" if restore else "on")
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
print("ordered prefix rollback: PASS; EXPERIMENTAL; RTOS pause/cache and RAW unverified")
