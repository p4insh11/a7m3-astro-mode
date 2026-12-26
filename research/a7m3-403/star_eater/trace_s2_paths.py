#!/usr/bin/env python3
"""Exact-image offline disassembly/PC literal reconstruction of S2 evidence."""
from pathlib import Path
import hashlib,struct,sys
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB,CS_MODE_LITTLE_ENDIAN
B=0x635c6000
b=Path(sys.argv[1]).read_bytes()
if hashlib.sha256(b).hexdigest()!='e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7':
    raise SystemExit('unexpected image')
def w(a): return struct.unpack_from('<I',b,a-B)[0]
def literal(lit,pc): return (w(lit)+pc)&0xffffffff
def cstr(a): return b[a-B:a-B+150].split(b'\0')[0].decode('ascii','replace')
for l,p in [(0x63906be4,0x63906bc8),(0x63becb1c,0x63becaf0),(0x63becb24,0x63becb10),(0x63becb64,0x63becb3a),(0x63becb6c,0x63becb5a)]:
    a=literal(l,p);print('log',hex(a),cstr(a))
slot=(w(0x639a2f88)+0x639a2f52+w(0x639a2f8c))&0xffffffff
ptr=w(slot)
print(f'DFE: slot {slot:08x} -> {ptr:08x}; byte {ptr+0x1434:08x} disk={b[ptr+0x1434-B]:02x}')
a=literal(0x638753f4,0x638753f2)
assert a==0x64751294
print(f'Latched capture field {a:08x}, disk={struct.unpack_from("<H",b,a-B)[0]:04x}')
for i in range(6):
    print(f'imager config entry {i}: key {w(0x646f1e08+i*4):08x} pointer {w(0x646f1e70+i*4):08x}')
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB|CS_MODE_LITTLE_ENDIAN)
md.skipdata=True
for name,a,z in [
 ('A sleep selector',0x63906b70,0x63906be2),
 ('B power save ON',0x63becadc,0x63becb16),
 ('B power save OFF',0x63becb28,0x63becb60),
 ('C long exposure correction dispatch',0x63902d24,0x63902e6c),
 ('C SA defect task',0x637b97cc,0x637b982c),
 ('DFE debug command',0x63ae0b74,0x63ae0b96),
 ('IsDfeNrDisabled override',0x639a2f48,0x639a2f88),
 ('DFE gated path',0x63d49cba,0x63d49ce0),
 ('DFE alternate config',0x639a4cec,0x639a4e8e),
 ('Capture value latch',0x6391d89c,0x6391d8a6),
 ('Latch writer',0x638753ec,0x638753f4),
 ('Latch consumer',0x63874bae,0x63874bb8),
 ('Imager config loader',0x637b4f40,0x637b4f6a),
 ('Imager config registration',0x637ae988,0x637ae9c4),
]:
 print(f'=== {name} {a:08x}-{z:08x}')
 for i in md.disasm(b[a-B:z-B],a):
    print(f'{i.address:08x} {i.mnemonic:12} {i.op_str}')
