#!/usr/bin/env python3
"""Exact-image native profile path decoder and RAM-only snapshot module builder."""
from pathlib import Path
import argparse, hashlib, struct, subprocess, re, json
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('av_cam',type=Path);p.add_argument('out',type=Path)
p.add_argument('--llvm',type=Path,default=Path('/opt/homebrew/opt/llvm/bin'))
p.add_argument('--lld',type=Path,default=Path('/opt/homebrew/opt/lld/bin/ld.lld'))
a=p.parse_args();b=a.av_cam.read_bytes();B=0x635c6000
SHA='e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7'
assert len(b)==18449784 and hashlib.sha256(b).hexdigest()==SHA
a.out.mkdir(parents=True,exist_ok=True)
literal_sites=set()
u=lambda v:struct.unpack_from('<H',b,v-B)[0]
w=lambda v:struct.unpack_from('<I',b,v-B)[0]
def literal(v,r):
    assert u(v)==0xf8df and u(v+2)>>12==r
    loc=((v+4)&~3)+(u(v+2)&0xfff)
    literal_sites.add((loc,4));return w(loc)
def thumb_literal(v,r):
    assert u(v)&0xf800==0x4800 and (u(v)>>8)&7==r
    loc=((v+4)&~3)+(u(v)&255)*4
    literal_sites.add((loc,4));return w(loc)
def short_ptr(v,r,add):
    assert u(add)==0x4478|r
    return thumb_literal(v,r)+add+4
assert short_ptr(0x63a5e2ec,0,0x63a5e2ee)==0x6439a69c
assert short_ptr(0x63a7a8f0,0,0x63a7a8f2)==0x6439c590
assert short_ptr(0x63a6d058,3,0x63a6d05a)==0x6468bc88
assert short_ptr(0x63a6d060,3,0x63a6d062)+3==0x6468bc90
assert short_ptr(0x63a5e40e,3,0x63a5e410)==0x6468b453
# Validate actual native memcpy BLX destination rather than just matching opcode shape.
def blx_dest(v):
    h,k=u(v),u(v+2)
    assert h&0xf800==0xf000 and k&0xd001==0xc000
    s=h>>10&1;j1=k>>13&1;j2=k>>11&1
    n=(s<<24)|((1^(j1^s))<<23)|((1^(j2^s))<<22)|((h&0x3ff)<<12)|((k&0x7fe)<<1)
    if s:n-=1<<25
    return ((v+4)&~3)+n
def copy(v,n,dest):
    assert u(v+4)==0x2200|n and u(v+10)==0x4478 and u(v+12)==0x4479
    assert literal(v,0)+v+14==dest
    assert blx_dest(v+14)==0x63ad2a58
    return literal(v+6,1)+v+16
# Native dispatcher: r5 group 1/2/3 first, otherwise flag picks 0 or 4.
# Four TBHs indexed by r4-1, invalid indexes take default block.
rows={};gate={};sites=[(0x63a64598,42),(0x63a5e2ec,12),(0x63a7a8f0,12),(0x63a5e3fc,32),(0x63a6d058,24),(0x63a7eca8,12),(0x636b7ff4,78),(0x63a6ddd8,88),(0x63a68b60,96)]
for group,g,t in [(0,0x63a645c2,0x63a648a0),(4,0x63a64c08,0x63a64eae),(1,0x63a65c3c,0x63a65efa),(3,0x63a66b20,0x63a66dc6)]:
    gate[group]=copy(g,0x82,0x6462fd8a)
    sites.append((g,18))
    assert b[t-B:t-B+10]==bytes.fromhex('631e0e2b10d8dfe813f0')
    jt=t+10
    offsets=[jt+2*u(jt+2*i) for i in range(15)]
    default=jt+30
    assert len(set([default]+offsets))==16
    rows[group]=[copy(v,0x70,0x646303b0) for v in [default]+offsets]
    sites.append((t,40))
    sites.extend((v,18) for v in [default]+offsets)
# Special native group 2: direct source pointer retained across straight-line byte copies.
g=0x63a67588
assert u(g+4)==0x2282 and u(g+10)==0x447c and u(g+12)==0x4621 and u(g+14)==0x4478
assert literal(g+6,0)+g+18==0x6462fd8a
assert blx_dest(g+16)==0x63ad2a58
gate[2]=literal(g,4)+g+14
assert literal(0x63a675ea,0)+0x63a675fa==0x646303b0
assert u(0x63a675f6)==0x4478 and u(0x63a675f8)==0x4479
assert u(0x63a6783c)==0x2270 and blx_dest(0x63a6783e)==0x63ad2a58
rows[2]=[literal(0x63a675f0,1)+0x63a675fc]*16
sites.extend([(g,20),(0x63a675ea,16),(0x63a6783c,6)])
# Special group retains r0/r1 until memcpy; gate complete straight-line body.
sites.extend((x,min(96,0x63a6783e-x)) for x in range(0x63a675fc,0x63a6783e,96))
sites.extend(sorted(literal_sites))
for v in list(gate.values())+[x for r in rows.values() for x in r]:
    assert 0x64600000<=v<0x64690000 and v%2==0
header=[]
for i,(addr,n) in enumerate(sites):
    header.append('static const unsigned char s%d[] = {%s};'%(i,','.join(hex(v) for v in b[addr-B:addr-B+n])))
header.append('static const struct {unsigned long addr;const unsigned char *data;unsigned int len;} sigs[] = {')
header.extend('{0x%xUL,s%d,%d},'%(addr,i,n) for i,(addr,n) in enumerate(sites));header.append('};')
header.append('static const unsigned long gate_addr[5]={'+','.join(hex(gate[i]) for i in range(5))+'};')
header.append('static const unsigned long ccm_addr[5][16]={'+','.join('{'+','.join(hex(v) for v in rows[i])+'}' for i in range(5))+'};')
(a.out/'expected.h').write_text('\n'.join(header)+'\n')
(a.out/'profile_map.json').write_text(json.dumps({'image_sha256':SHA,'gate':{i:hex(gate[i]) for i in gate},'ccm':{i:[hex(v) for v in rows[i]] for i in rows},'signature_count':len(sites)},indent=2)+'\n')
src=Path(__file__).resolve().parent;cc=str(a.llvm/'clang')
common=[cc,'--target=arm-linux-gnueabi','-march=armv5te','-marm','-mfloat-abi=soft','-c']
flags=['-Os','-ffreestanding','-fno-builtin','-fno-pic','-fno-pie','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables']
subprocess.run(common+flags+['-I',str(a.out),str(src/'probe.c'),'-o',str(a.out/'probe.o')],check=True)
meta=a.out/'meta.S';meta.write_text((src.parent/'r1_probe'/'meta.S').read_text().replace('a7m3_r1_probe','a7m3_d15_profile'))
subprocess.run(common+[str(meta),'-o',str(a.out/'meta.o')],check=True)
ko=a.out/'a7m3_d15_profile.ko'
subprocess.run([str(a.lld),'-r',str(a.out/'probe.o'),str(a.out/'meta.o'),'-o',str(ko)],check=True)
subprocess.run([str(a.llvm/'llvm-objcopy'),'-R','.ARM.exidx','-R','.rel.ARM.exidx','-R','.ARM.extab','-R','.rel.ARM.extab',str(ko)],check=True)
rel=subprocess.check_output([str(a.llvm/'llvm-readelf'),'-rW',str(ko)],text=True)
types=set(re.findall(r'R_ARM_[A-Z0-9_]+',rel));assert types<={'R_ARM_ABS32','R_ARM_CALL','R_ARM_JUMP24','R_ARM_V4BX'},types
nm=subprocess.check_output([str(a.llvm/'llvm-nm'),'-u',str(ko)],text=True)
assert {line.split()[-1] for line in nm.splitlines() if line.strip()}=={'printk','probe_kernel_read'},nm
print('profile map',len(sites),'immutable signatures; native destinations and BLX validated')
print(ko,ko.stat().st_size,hashlib.sha256(ko.read_bytes()).hexdigest())
print('OFFLINE BUILD ONLY; no device access')
