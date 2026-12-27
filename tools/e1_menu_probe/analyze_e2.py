#!/usr/bin/env python3
"""E2 offline root/category properties and tab layout checks, exact 4.03."""
import argparse, hashlib, re, struct
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("raw",type=Path)
p.add_argument("log",type=Path)
p.add_argument("view_unified",type=Path)
a=p.parse_args()
raw=a.raw.read_bytes()
log=a.log.read_text(errors="replace")
elf=a.view_unified.read_bytes()
if hashlib.sha256(elf).hexdigest()!="f561a1e5fa0d10d55727dd4a10ced97c9613b698a40b489ff9317634485e5129":
    raise SystemExit("STOP: not verified 4.03 ELF")
labels=re.findall(r"^E2_END (\w+)$",log,re.M)
base_records=re.findall(r"^E2_BEGIN (\w+) vu=(0x[0-9a-f]+) obj=(0x[0-9a-f]+) cc=(0x[0-9a-f]+)$",log,re.M)
if len(raw)!=4656*len(labels) or not labels or len(set(labels))!=len(labels) or len(base_records)!=len(labels):
    raise SystemExit("STOP: frame mismatch")
if [x[0] for x in base_records]!=labels or len({x[1:] for x in base_records})!=1:
    raise SystemExit("STOP: library base/label mismatch")
vu,obj,cc=map(lambda s:int(s,16),base_records[0][1:])
phoff=struct.unpack_from("<I",elf,28)[0]
entsize,count=struct.unpack_from("<HH",elf,42)
ph=[struct.unpack_from("<8I",elf,phoff+i*entsize) for i in range(count)]
def va(addr,n):
    for t,o,v,_,fs,_,_,_ in ph:
        if t==1 and v<=addr and addr+n<=v+fs:
            return elf[o+addr-v:o+addr-v+n]
    raise ValueError(f"not file backed: {addr:x}")
for i,label in enumerate(labels):
    d=raw[i*4656:(i+1)*4656]
    nodes=[struct.unpack_from("<10I",d,128+40*j) for j in range(7)]
    kids=struct.unpack_from("<6I",d,408)
    expected=tuple(vu+x for x in (0xa69c88,0xa67274,0xa6c388,0xa6c3b0,0xa6c3d8,0xa6c400))
    if kids!=expected or nodes[0][2]!=6 or any(n[0]!=cc+0x918ec8 for n in nodes):
        raise SystemExit("STOP: root structural mismatch")
    print(label,"root depth",nodes[0][5],"selected",nodes[0][6],"counts",[n[2] for n in nodes[1:]])
    for j,n in enumerate(nodes):
        off=n[3]-(vu+0xa72000)
        if not 0<=off<=4088: raise SystemExit("STOP: property descriptor range")
        # Descriptor stores data pointer and count. Verify exact bounded native records.
        ptr,num=struct.unpack_from("<2I",d,432+off)
        if num!=(2 if j==0 else 6): raise SystemExit("STOP: property count")
        rec=[struct.unpack_from("<3I",va(ptr-vu+12*k,12)) for k in range(num)]
        if [r[0] for r in rec]!=sorted(set(r[0] for r in rec)):
            raise SystemExit("STOP: property order")
        if i==1:print("  node",j,"record VA",hex(ptr-vu),[(hex(k),hex(t),hex(v)) for k,t,v in rec])
for literal,pc in [(0x581eec,0x581d50),(0x581ef0,0x581d6a)]:
    addr=pc+struct.unpack("<I",va(literal,4))[0]
    print("TAB_GEOMETRY",hex(addr),[struct.unpack("<4h",va(addr+i*8,8)) for i in range(7)])
