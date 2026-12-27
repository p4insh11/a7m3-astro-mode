#!/usr/bin/env python3
"""Exact ILCE-7M3 4.03 D18 LCD cache higher-intensity red matrix; explicit experimental opt-in."""
import argparse, hashlib, subprocess, re, json, struct, sys
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('av_cam',type=Path);p.add_argument('out',type=Path)
p.add_argument('--experimental',action='store_true',required=True)
p.add_argument('--llvm',type=Path,default=Path('/opt/homebrew/opt/llvm/bin'))
p.add_argument('--lld',type=Path,default=Path('/opt/homebrew/opt/lld/bin/ld.lld'))
a=p.parse_args();src=Path(__file__).resolve().parent;b=a.av_cam.read_bytes();B=0x635c6000
assert len(b)==18449784 and hashlib.sha256(b).hexdigest()=='e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7'
a.out.mkdir(parents=True,exist_ok=True)
def run(args):subprocess.run(list(map(str,args)),check=True)
# Reuse D15 exact native source decoder and runtime signatures.
run([sys.executable,src.parent/'d15_profile_probe'/'build.py',a.av_cam,a.out,'--llvm',a.llvm,'--lld',a.lld])
m=json.loads((a.out/'profile_map.json').read_text())
assert int(m['ccm']['0'][14],16)==0x64632312 and int(m['ccm']['1'][2],16)==0x6462e522
assert int(m['gate']['0'],16)==0x6462fef2 and int(m['gate']['1'],16)==0x64630c02
# D18 modifies five coefficients of the exact LCD upstream matrix.
assert 0x64632312+0x2a+16==0x6463234c
assert b[0x64632312-B:0x64632312-B+0x70]==bytes(0x70)
# Match native CCM output wrapper, stock D12 state, backup reader and the four lookup sites.
sites=[(x,16) for x in range(0x63a508dc,0x63a5097c,0x10)]+[(0x63d7d3e0,44),(0x63a7eca8,12),(0x63a68b60,96),(0x63d7f358,62),(0x635e39c4,28),(0x63a602f0,26),(0x63a6266e,24),
       (0x63a607ea,18),(0x63a62b70,20)]
# Resolve paths exactly from the LDR literal and IDs; do not rely on guessed pool addresses.
u=lambda v:struct.unpack_from('<H',b,v-B)[0]
w=lambda v:struct.unpack_from('<I',b,v-B)[0]
def pool(v,r):
    h=u(v);assert h&0xf800==0x4800 and (h>>8)&7==r
    return ((v+4)&~3)+4*(h&255)
for x,add,id_,expected in [(0x63a602f8,0x63a602fc,0x660023,0x64632312),(0x63a62676,0x63a6267a,0x660023,0x64632312),
                           (0x63a607ea,0x63a607ee,0x6604dd,0x64632312),(0x63a62b72,0x63a62b76,0x6604dd,0x64632312)]:
    ptr,ident=pool(x,1),pool(x+2,0)
    assert w(ptr)+add+4==expected and w(ident)==id_ and u(add)==0x4479
    sites.extend([(ptr,4),(ident,4)])
h=[]
for i,(addr,n) in enumerate(sites):
    h.append('static const unsigned char q%d[]={%s};'%(i,','.join(hex(v) for v in b[addr-B:addr-B+n])))
h.append('static const struct {unsigned long addr;const unsigned char *data;unsigned int len;} extra[] = {')
h.extend('{0x%xUL,q%d,%d},'%(addr,i,n) for i,(addr,n) in enumerate(sites));h.append('};')
(a.out/'extra.h').write_text('\n'.join(h)+'\n')
cc=str(a.llvm/'clang')
common=[cc,'--target=arm-linux-gnueabi','-march=armv5te','-marm','-mfloat-abi=soft','-c']
flags=['-Os','-ffreestanding','-fno-builtin','-fno-pic','-fno-pie','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables']
run(common+[src.parent/'d10_red_source'/'store.S','-o',a.out/'store.o'])
# Bound intermediate column sums to unity, use exact reverse prefix restoration.
stock=[512,0,0,0,512,0,0,0,512]
red=[81,0,0,274,24,0,29,0,24]
order=[0,4,8,3,6]
stages=[stock[:]]
for j in order:
    values=stages[-1][:]
    values[j]=red[j]
    assert all(sum(values[i::3])<=512 for i in range(3))
    stages.append(values)
assert stages[-1]==red
assert all(sum(1 for x,y in zip(a,b) if x!=y)==1 for a,b in zip(stages,stages[1:]))
(a.out/'stages.h').write_text('static const unsigned short stages[6][9]={'+','.join('{'+','.join(map(str,m))+'}' for m in stages)+'};\nstatic const unsigned char order[]={0,4,8,3,6};\n')
run(common+[src.parent/'d3_vph_read'/'read.S','-o',a.out/'mmio_read.o'])
for variant in ('on','off','read'):
    name='a7m3_d18_high_'+variant
    run(common+flags+['-D'+variant.upper(),'-I',a.out,src/'red.c','-o',a.out/'marker.o'])
    meta=a.out/(name+'.S');meta.write_text((src.parent/'r1_probe'/'meta.S').read_text().replace('a7m3_r1_probe',name))
    run(common+[meta,'-o',a.out/'meta.o'])
    ko=a.out/(name+'.ko')
    run([a.lld,'-r',a.out/'marker.o',a.out/'meta.o']+([a.out/'mmio_read.o'] if variant=='read' else [a.out/'store.o'])+['-o',ko])
    run([a.llvm/'llvm-objcopy','-R','.ARM.exidx','-R','.rel.ARM.exidx','-R','.ARM.extab','-R','.rel.ARM.extab',ko])
    rel=subprocess.check_output([a.llvm/'llvm-readelf','-rW',ko],text=True)
    types=set(re.findall(r'R_ARM_[A-Z0-9_]+',rel));assert types<={'R_ARM_ABS32','R_ARM_CALL','R_ARM_JUMP24','R_ARM_V4BX'}
    nm=subprocess.check_output([a.llvm/'llvm-nm','-u',ko],text=True)
    assert {x.split()[-1] for x in nm.splitlines() if x.strip()}==({'printk','probe_kernel_read','__arm_ioremap','__iounmap'} if variant=='read' else {'printk','probe_kernel_read','stop_machine'})
    assert "Relocation section '.rel__ex_table'" in rel
    print(name,ko.stat().st_size,hashlib.sha256(ko.read_bytes()).hexdigest())
print('OFFLINE BUILD ONLY; five ordered halfwords, readback; no code/MMIO/flash writes; no proof of cache writeback absence')
