"""Build a read-only capture AE snapshot module; requires exact local image.
No hardware access, no firmware distribution, no automatic deploy."""
from pathlib import Path
import argparse, hashlib, subprocess, re
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('av_cam',type=Path);p.add_argument('out',type=Path)
p.add_argument('--llvm',type=Path,default=Path('/opt/homebrew/opt/llvm/bin'))
p.add_argument('--lld',type=Path,default=Path('/opt/homebrew/opt/lld/bin/ld.lld'))
a=p.parse_args();b=a.av_cam.read_bytes();base=0x635c6000
sha='e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7'
if hashlib.sha256(b).hexdigest()!=sha:p.error('incorrect image; no override')
a.out.mkdir(parents=True,exist_ok=True)
# Handler table, native setters/checkers, AE smoothing consumer,
# capture context copy and override GOT calculation, existing Tv latch.
sites=[(a+n,z) for a in (0x6473abc0,0x6473add0,0x6473a5a0,0x6473a850) for n,z in ((0,2),(4,4),(12,4))]+[
       # Do not sign mutable bookkeeping at entry +8..+11 (dispatch touches +9).
       (0x63be0b90,52),(0x63be0678,52),(0x63be1d34,52),(0x63be259c,52),
       (0x63be5844,12),(0x63b0862c,34),(0x63b086c8,36),(0x63b08702,24),(0x63b08790,24),
       (0x63b98cee,32),(0x63b99494,4),(0x63b9aac4,48),(0x63b9acb4,8),
       (0x6391d89c,16),(0x638753ec,12)]
header=[]
for i,(addr,n) in enumerate(sites):
    header.append('static const unsigned char s%d[] = {%s};'%(i,','.join(hex(v) for v in b[addr-base:addr-base+n])))
header.append('static const struct {unsigned long addr;const unsigned char *data;unsigned int len;} sigs[] = {')
header.extend('{0x%xUL,s%d,%d},'%(addr,i,n) for i,(addr,n) in enumerate(sites))
header.append('};')
(a.out/'expected.h').write_text('\n'.join(header)+'\n')
src=Path(__file__).resolve().parent;cc=str(a.llvm/'clang')
common=[cc,'--target=arm-linux-gnueabi','-march=armv5te','-marm','-mfloat-abi=soft','-c']
flags=['-Os','-ffreestanding','-fno-builtin','-fno-pic','-fno-pie','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables']
subprocess.run(common+flags+['-I',str(a.out),str(src/'probe.c'),'-o',str(a.out/'probe.o')],check=True)
meta=a.out/'meta.S'
meta.write_text((src.parent/'r1_probe'/'meta.S').read_text().replace('a7m3_r1_probe','a7m3_m1_ae'))
subprocess.run(common+[str(meta),'-o',str(a.out/'meta.o')],check=True)
ko=a.out/'a7m3_m1_ae.ko'
subprocess.run([str(a.lld),'-r',str(a.out/'probe.o'),str(a.out/'meta.o'),'-o',str(ko)],check=True)
subprocess.run([str(a.llvm/'llvm-objcopy'),'-R','.ARM.exidx','-R','.rel.ARM.exidx','-R','.ARM.extab','-R','.rel.ARM.extab',str(ko)],check=True)
rel=subprocess.check_output([str(a.llvm/'llvm-readelf'),'-rW',str(ko)],text=True)
types=set(re.findall(r'R_ARM_[A-Z0-9_]+',rel));assert types<={'R_ARM_ABS32','R_ARM_CALL','R_ARM_JUMP24','R_ARM_V4BX'},types
nm=subprocess.check_output([str(a.llvm/'llvm-nm'),'-u',str(ko)],text=True)
assert {line.split()[-1] for line in nm.splitlines() if line.strip()}=={'printk','probe_kernel_read'},nm
print('relocations',sorted(types))
print(ko,ko.stat().st_size,hashlib.sha256(ko.read_bytes()).hexdigest())
print('OFFLINE BUILD ONLY; not runtime tested')
