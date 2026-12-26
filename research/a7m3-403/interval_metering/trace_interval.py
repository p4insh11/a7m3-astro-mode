#!/usr/bin/env python3
"""Read-only ELF32 Thumb PIC strings and candidate xrefs; no live process access."""
import hashlib,struct,sys,re
from pathlib import Path
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB
b=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(b).hexdigest()=='14280d24a3fef4e2c629dc15cd87d732e28cdcec4759c1fd195f14a10653f40e'
# Program headers: all selected strings and code lie in the first executable PT_LOAD.
phoff=struct.unpack_from('<I',b,28)[0]; entsize,count=struct.unpack_from('<HH',b,42)
segments=[struct.unpack_from('<8I',b,phoff+i*entsize) for i in range(count)]
base=next(x[2]-x[1] for x in segments if x[0]==1 and x[6]&1)
assert base==0
pat=re.compile(rb'SeqIntervalRecStart\)|SeqSetIntervalRecAEMode\)|pvt_SetParamIntervalRecAEMode|aeTrackingSensibility|SetIntervalRecAEModeForLiro|m_IsIntervalRecStart|pvt_IntervalRecStartCmd|VALUEID_INTERVAL_REC_AE_MODE_(?:AE_LOCK|AE_TRACKING)')
targets={}
for m in re.finditer(rb'[ -~]{7,}',b):
 if pat.search(m.group()) and len(m.group())<=200:
  targets[m.start()]=m.group().decode('ascii')
for a,s in targets.items():print(f'ANCHOR {a:08x} {s}')
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
start,end=0x107a10,0xd2e5d8
for i in range(start,end-4,2):
 h=struct.unpack_from('<H',b,i)[0];pc=(i+4)&~3
 if h&0xf800==0x4800:reg=(h>>8)&7;loc=pc+4*(h&255);width=2
 elif h in (0xf8df,0xf85f):
  k=struct.unpack_from('<H',b,i+2)[0];reg=k>>12;loc=pc+(k&4095)*(1 if h==0xf8df else -1);width=4
 else:continue
 if not 0<=loc<=len(b)-4:continue
 val=struct.unpack_from('<I',b,loc)[0]
 for j in range(i+width,min(i+50,end),2):
  k=struct.unpack_from('<H',b,j)[0]
  if k&0xff78!=0x4478 or (k&7)|((k>>4)&8)!=reg:continue
  va=(val+j+4)&0xffffffff
  if va not in targets:continue
  print(f'PIC {i:08x} ADD_PC {j:08x} -> {va:08x} {targets[va]}')
  for x in md.disasm(b[i:j+12],i): print(f' {x.address:08x} {x.mnemonic:12} {x.op_str}')

# Inspected sequences, all offsets are ELF-relative, not live addresses.
for label,a,z in [
 ("AE tracking parameter conversion",0x70b978,0x70ba20),
 ("Interval start gate excerpt",0xa381ce,0xa38278),
 ("Gate state getters/setters",0xb0a6dc,0xb0a6f8),
 ("Gate flag writers and reader",0xb0aa76,0xb0aaf6),
 ("AE-mode message preparation",0xae6820,0xae684c),
]:
 print(f"=== {label} {a:08x}-{z:08x}")
 for x in md.disasm(b[a:z],a): print(f" {x.address:08x} {x.mnemonic:12} {x.op_str}")
