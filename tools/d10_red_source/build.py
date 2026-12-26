"""Build experimental display matrix source override/restore; requires exact local image.
No hardware access, no firmware distribution, no automatic deploy."""
from pathlib import Path
import argparse, hashlib, subprocess, re
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('av_cam',type=Path);p.add_argument('out',type=Path)
p.add_argument('--llvm',type=Path,default=Path('/opt/homebrew/opt/llvm/bin'))
p.add_argument('--lld',type=Path,default=Path('/opt/homebrew/opt/lld/bin/ld.lld'))
p.add_argument('--experimental',action='store_true',required=True)
a=p.parse_args();b=a.av_cam.read_bytes();base=0x635c6000
sha='e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7'
if hashlib.sha256(b).hexdigest()!=sha:p.error('incorrect image; no override')
a.out.mkdir(parents=True,exist_ok=True)
# Source getter, ready flags, native loader and register wrapper,
# gate helper, and native reload path. Exact immutable signature spans.
sites=[(0x63a7eca8,12),(0x63a68b60,96),(0x63d7d1e4,96),
       (0x63d7d340,96),(0x63d7f358,62),(0x63a5096c,16),
       (0x63a6ddd8,88),(0x63a69c88,48),(0x63d7d3e0,44),
       (0x63a7f2b0,72),(0x63a648c8,18)]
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
def run(cmd):subprocess.run(cmd,check=True)
run(common+[str(src/'store.S'),'-o',str(a.out/'store.o')])
for restore in (False,True):
    name='a7m3_d10_red_'+('off' if restore else 'on')
    run(common+flags+(['-DRESTORE'] if restore else [])+['-I',str(a.out),str(src/'patch.c'),'-o',str(a.out/'patch.o')])
    meta=a.out/(name+'.S')
    meta.write_text((src.parent/'r1_probe'/'meta.S').read_text().replace('a7m3_r1_probe',name))
    run(common+[str(meta),'-o',str(a.out/'meta.o')])
    ko=a.out/(name+'.ko')
    run([str(a.lld),'-r',str(a.out/'patch.o'),str(a.out/'store.o'),str(a.out/'meta.o'),'-o',str(ko)])
    run([str(a.llvm/'llvm-objcopy'),'-R','.ARM.exidx','-R','.rel.ARM.exidx','-R','.ARM.extab','-R','.rel.ARM.extab',str(ko)])
    rel=subprocess.check_output([str(a.llvm/'llvm-readelf'),'-rW',str(ko)],text=True)
    types=set(re.findall(r'R_ARM_[A-Z0-9_]+',rel))
    assert types<={'R_ARM_ABS32','R_ARM_CALL','R_ARM_JUMP24','R_ARM_V4BX'},types
    assert "Relocation section '.rel__ex_table'" in rel
    nm=subprocess.check_output([str(a.llvm/'llvm-nm'),'-u',str(ko)],text=True)
    assert {line.split()[-1] for line in nm.splitlines() if line.strip()}=={'printk','probe_kernel_read','stop_machine'},nm
    print(name,ko.stat().st_size,hashlib.sha256(ko.read_bytes()).hexdigest())
print('EXPERIMENTAL data-only; offline build; no proof of runtime coherency or display effect')
