#!/usr/bin/env python3
"""Exact 4.03 offline trace, Linux message converter -> RTOS handler -> consumer."""
import hashlib,struct,sys
from pathlib import Path
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB
linux=Path(sys.argv[1]).read_bytes(); rtos=Path(sys.argv[2]).read_bytes(); B=0x635c6000
assert hashlib.sha256(linux).hexdigest()=='14280d24a3fef4e2c629dc15cd87d732e28cdcec4759c1fd195f14a10653f40e'
assert hashlib.sha256(rtos).hexdigest()=='e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7'
u32=lambda b,o:struct.unpack_from('<I',b,o)[0]
u16=lambda b,o:struct.unpack_from('<H',b,o)[0]
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
def dis(b,base,a,z):
 print(f'=== {a:08x}-{z:08x}')
 for i in md.disasm(b[a-base:z-base],a): print(f'{i.address:08x} {i.mnemonic:12} {i.op_str}')
# ELF PT_LOAD translation is important for the GOT segment.
phoff=u32(linux,28); es,c=struct.unpack_from('<HH',linux,42)
ph=[struct.unpack_from('<8I',linux,phoff+i*es) for i in range(c)]
def fileoff(a):
 for t,o,v,p,fs,ms,fl,al in ph:
  if t==1 and v<=a<v+fs:return o+a-v
 raise ValueError(hex(a))
got=(u32(linux,0xacf6c0)+0xaced96)&0xffffffff
assert got==0x126ae00
msg=0x410f
t=0xacefd6+2*u16(linux,0xacefd6+2*(msg-0x4000))
assert t==0xacfbc4
slot=got+u32(linux,0xacff0c); target=u32(linux,fileoff(slot))
assert slot==0x1271774 and target==0xab5a71
print(f'Linux ID {msg:04x} -> table case {t:08x} -> GOT {slot:08x} -> {target:08x}')
for a,z in [(0xae6820,0xae684c),(0xab5a70,0xab5aa4),(0xab5aa4,0xab5ad4),(0xab5ae4,0xab5b1a)]:dis(linux,0,a,z)
table=(u32(rtos,0x63bdf9a4-B)+0x63bdf988)&0xffffffff
assert table==0x64739ca0
for n in range(0x142):
 a=table+16*n;msg,_,setfn,other,check=struct.unpack_from('<HHIII',rtos,a-B)
 if msg in (0x410f,0x4133,0x40a8,0x40d5):
  print(f'RTOS ID {msg:04x} index={n} entry={a:08x} handler={setfn:08x} check={check:08x}')
  dis(rtos,B,setfn&~1,(setfn&~1)+34)
  log_lit=(setfn&~1)+52 # native setters have shared 0x38-byte shape
  log_pc=(setfn&~1)+32
  # Specific strings checked via exact known literal addresses below.
for label,l,pc in [('base',0x63be0bb8,0x63be0b98),('smoothing log',0x63be0bc4,0x63be0bb0),
                   ('interval log',0x63be06ac,0x63be0698),('AE lock log',0x63be1d68,0x63be1d54),('S1 lock log',0x63be25d0,0x63be25bc)]:
 a=(u32(rtos,l-B)+pc)&0xffffffff
 if label=='base':print(label,hex(a))
 else:print(label,hex(a),rtos[a-B:a-B+100].split(b'\0')[0].decode('ascii','replace'))
g=(u32(rtos,0x63b99494-B)+0x63b98d0a)&0xffffffff;assert g==0x647538b4
for label,l in [('S1 override',0x63b9acb4),('smoothing override',0x63b9acb8)]:
 slot=g+u32(rtos,l-B);ptr=u32(rtos,slot-B);print(label,hex(slot),hex(ptr))
for a,z in [(0x63b0862c,0x63b08672),(0x63b086c8,0x63b08714),(0x63b08768,0x63b087d0),(0x63b9aac4,0x63b9aaf2)]:dis(rtos,B,a,z)
# Do not equate independently allocated smoothing-like structures by offset alone.
g2=(u32(rtos,0x63b08d14-B)+0x63b08242)&0xffffffff
slot=g2+u32(rtos,0x63b08d1c-B)
ptr=u32(rtos,slot-B)
assert g2==0x647538b4 and slot==0x6475538c and ptr==0x6433dc40
print(f'Candidate per-frame block {ptr:08x} != SET_CAP_AE_SMOOTHING block 645ff774; linkage UNPROVEN')
