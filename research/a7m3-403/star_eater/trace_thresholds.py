#!/usr/bin/env python3
"""Offline inspect three shutter-code comparators and A7R2 homolog (optional)."""
from pathlib import Path
import sys,hashlib,struct
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB,CS_MODE_LITTLE_ENDIAN
b=Path(sys.argv[1]).read_bytes();B=0x635c6000
if hashlib.sha256(b).hexdigest()!='e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7':raise SystemExit('wrong M3 image')
def w(a):return struct.unpack_from('<I',b,a-B)[0]
for name,l1,l2,pc,off in [('A',0x637b5224,0x637b5228,0x637b5214,0x3a),('B',0x637b523c,0x637b5240,0x637b5234,0x9e),('C',0x637b5704,0x637b5708,0x637b5700,0xe)]:
    slot=(w(l1)+w(l2)+pc)&0xffffffff;ptr=w(slot)
    val=struct.unpack_from('<H',b,ptr-B+off)[0]
    print(f'{name}: slot={slot:08x} ptr={ptr:08x} field={ptr+off:08x} static_value={val:04x}')
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB|CS_MODE_LITTLE_ENDIAN)
md.skipdata=True
def dis(label,a,z):
    print(f'=== {label} {a:08x}-{z:08x}')
    for i in md.disasm(b[a-B:z-B],a):print(f'{i.address:08x} {i.mnemonic:10} {i.op_str}')
for x in [('threshold A',0x637b5208,0x637b5222),('threshold B',0x637b522c,0x637b523a),('threshold C',0x637b56f8,0x637b5704),('comparison A',0x63906b70,0x63906be2),('comparison B excerpt',0x639099a4,0x63909a0a),('comparison C',0x63909556,0x639095ac),('exposure-like scaling',0x63d3d5c4,0x63d3d618),('copy of capture value',0x6391d89c,0x6391d8a6)]:
    dis(*x)
if len(sys.argv)>2:
    b=Path(sys.argv[2]).read_bytes();B=0x43541000
    if hashlib.sha256(b).hexdigest()!='a7ba80fca928a77c47d6b99c8f64660992d9f59f4a0852ead1d715aaa1e8b417':raise SystemExit('wrong R2 image')
    dis('R2 4.01 homolog C getter',0x437186d0,0x437186dc)
    dis('R2 4.01 homolog C comparison',0x43882ea8,0x43882efc)
