#!/usr/bin/env python3
"""Read-only exact-image audit of VPH register field setters and direct Thumb callers."""
import hashlib,struct,sys
from pathlib import Path
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB
b=Path(sys.argv[1]).read_bytes(); B=0x635c6000
assert hashlib.sha256(b).hexdigest()=='e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7'
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
sites=list(range(0x63a508dc,0x63a5097c,0x10))
for a in sites:
 print(f'=== setter {a:08x}')
 assert struct.unpack_from('<I',b,a+12-B)[0]==0xf3445300
 for i in md.disasm(b[a-B:a+12-B],a): print(f'{i.address:08x} {i.mnemonic:10} {i.op_str}')
print('=== direct BL/B.W callers (heuristic halfword scan; validate context)')
targets=set(sites)|{0x63d7f358}
for o in range(0,0x8c0000-4,2):
 h,k=struct.unpack_from('<HH',b,o)
 if h&0xf800!=0xf000 or k&0xd000 not in (0xd000,0x9000): continue
 s=(h>>10)&1; j1=(k>>13)&1;j2=(k>>11)&1
 imm=(s<<24)|((1^(j1^s))<<23)|((1^(j2^s))<<22)|((h&0x3ff)<<12)|((k&0x7ff)<<1)
 if s:imm-=1<<25
 a=B+o; dest=a+4+imm
 if dest not in targets:continue
 i=next(md.disasm(b[o:o+4],a),None)
 if i and i.mnemonic in ('bl','b.w'): print(f'{a:08x} -> {dest:08x}')

print("=== nine-coefficient wrapper")
for i in md.disasm(b[0x63d7f358-B:0x63d7f396-B],0x63d7f358): print(f"{i.address:08x} {i.mnemonic:10} {i.op_str}")

print("=== D1 native selector and source tables")
u32=lambda a:struct.unpack_from('<I',b,a-B)[0]
def rel(l,pc):return (u32(l)+pc)&0xffffffff
assert rel(0x63a7ecb0,0x63a7ecae)==0x6439c594
assert rel(0x63a7f2ac,0x63a7f29a)==0x6439c594
assert rel(0x63a68bb4,0x63a68b66)==0x6468bc88
assert rel(0x63a68bb8,0x63a68b6e)==0x6468b586
for n,a,src in [(0,0x63a68b60,0x646303da),(1,0x63a68bc0,0x64630d7a),(2,0x63a68c14,0x646302f8),(3,0x63a68c68,0x646318ba),(4,0x63a68cbc,0x64630a10)]:
 if n:
  assert rel(a+0x4c,a+6)==0x6468bc88
  p=rel(a+0x50,a+14)+0x2a
 else:p=rel(a+0x5c,a+22)+0x2a
 assert p==src,(n,hex(p),hex(src))
 print(f'selector {n} source {p:08x} getter {a:08x}')
for a,z in [(0x63a7eca8,0x63a7ecb0),(0x63a7f290,0x63a7f2aa),(0x63d7d1e4,0x63d7d40c),(0x63a68b60,0x63a68bb2),(0x63a68bc0,0x63a68c0a)]:
 print(f'=== {a:08x}-{z:08x}')
 for i in md.disasm(b[a-B:z-B],a):print(f'{i.address:08x} {i.mnemonic:10} {i.op_str}')
