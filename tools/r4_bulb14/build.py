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
repo=src.parents[1]
m=json.loads((repo/"patches/bulb14/candidate_manifest_403.json").read_text())
sha=lambda b: hashlib.sha256(b).hexdigest()
image=a.av_cam.read_bytes()
if len(image)!=18449784 or sha(image)!=m["stock_image_sha256"]:pa.error("wrong image; no override")
off=int(m["file_offset"],16);stock=image[off:off+96];patch=bytearray(stock)
assert sha(stock)==m["original_block_sha256"]
offsets=[]
for item in m["modified_halfwords"]:
    k=int(item["file_offset"],16)-off
    assert k%2==0 and struct.unpack_from("<H",stock,k)[0]==int(item["stock_halfword"],16)
    struct.pack_into("<H",patch,k,int(item["candidate_halfword"],16));offsets.append(k)
assert offsets==[0,12,22,88,90,94] and sha(patch)==m["candidate_block_sha256"]
# Simulate each exact ordered prefix followed by its reverse; check mixed instruction order.
order=[4,3,5,2,1,0]
for n in range(7):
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
    name="a7m3_bulb14_"+("off" if restore else "on")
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
