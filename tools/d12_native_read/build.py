"""Build a read-only display snapshot module; requires exact local image.
Read-only native VPH address candidate; no automatic deploy."""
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
# Native selector, selector producer, five matrix source getters and
# selector-dependent dispatch, native matrix output wrapper and enable setter.
# All native VPH CCM field read/modify/write instructions including literal,
# wrapper, source selection and enable path; reading VPH requires an active panel.
sites=[(x,16) for x in range(0x63a508dc,0x63a5097c,0x10)]+[
       (0x63d7f358,62),(0x63d7d3e0,44),(0x63a7eca8,12),(0x63a68b60,96)]
# Require exact D12 nine-instruction native wrapper.
b=bytearray(b)
offsets=[0x04+6*i for i in range(8)]+[0x34]
original=[0x8800,0x8860,0x88a0,0x88e0,0x8920,0x8960,0x89a0,0x89e0,0x8a20]
coefficients=[54,0,0,183,16,0,19,0,16]
for k,old,val in zip(offsets,original,coefficients):
    k+=0x63d7f358-base
    assert int.from_bytes(b[k:k+2],'little')==old
    b[k:k+2]=(0x2000|val).to_bytes(2,'little')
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
subprocess.run(common+[str(src/'read.S'),'-o',str(a.out/'read.o')],check=True)
meta=a.out/'meta.S'
meta.write_text((src.parent/'r1_probe'/'meta.S').read_text().replace('a7m3_r1_probe','a7m3_d12_native_read'))
subprocess.run(common+[str(meta),'-o',str(a.out/'meta.o')],check=True)
ko=a.out/'a7m3_d12_native_read.ko'
subprocess.run([str(a.lld),'-r',str(a.out/'probe.o'),str(a.out/'read.o'),str(a.out/'meta.o'),'-o',str(ko)],check=True)
subprocess.run([str(a.llvm/'llvm-objcopy'),'-R','.ARM.exidx','-R','.rel.ARM.exidx','-R','.ARM.extab','-R','.rel.ARM.extab',str(ko)],check=True)
rel=subprocess.check_output([str(a.llvm/'llvm-readelf'),'-rW',str(ko)],text=True)
types=set(re.findall(r'R_ARM_[A-Z0-9_]+',rel));assert types<={'R_ARM_ABS32','R_ARM_CALL','R_ARM_JUMP24','R_ARM_V4BX'},types
nm=subprocess.check_output([str(a.llvm/'llvm-nm'),'-u',str(ko)],text=True)
assert {line.split()[-1] for line in nm.splitlines() if line.strip()}=={'printk','probe_kernel_read','__arm_ioremap','__iounmap'},nm
assert "Relocation section '.rel__ex_table'" in rel
print('relocations',sorted(types))
print(ko,ko.stat().st_size,hashlib.sha256(ko.read_bytes()).hexdigest())
print('OFFLINE BUILD ONLY; not runtime tested')
