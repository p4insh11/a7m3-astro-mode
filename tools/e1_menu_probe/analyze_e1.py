#!/usr/bin/env python3
"""Decode fixed-layout E1 snapshots from local 4.03 user-owned camera only."""
import argparse, struct, re
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('raw',type=Path)
p.add_argument('log',type=Path)
a=p.parse_args()
b=a.raw.read_bytes()
log=a.log.read_text(errors='replace')
layout=[('manager',8),('mgrvt',112),('tabvt',520),('popup',4),('text',4),('nodes',57344),('children',36864)]
size=sum(n for _,n in layout)
starts={}
pos=0
for k,n in layout:
    starts[k]=pos
    pos+=n
labels=re.findall(r'^E1_END (\w+)$',log,re.M)
bases={label:(int(vu,16),int(obj,16)) for label,vu,obj in re.findall(r'^E1_BEGIN (\w+) vu=(0x[0-9a-f]+) obj=(0x[0-9a-f]+)$',log,re.M)}
if len(b)!=size*len(labels) or not labels or len(set(labels))!=len(labels):
    raise SystemExit(f'STOP: unexpected size/labels {len(b)} / {labels}; expected {size} bytes per snapshot')
if len({bases[k] for k in labels})!=1:
    raise SystemExit('STOP: library bases changed')
base,obj=bases[labels[0]]
N=base+0xa63000
C=base+0x8f2000
def u(data,off):return struct.unpack_from('<I',data,off)[0]
def get_node(data,addr):
    off=addr-N
    if off%4 or not 0<=off<=57344-40:return None
    return struct.unpack_from('<10I',data,starts['nodes']+off)
snap=[b[i:i+size] for i in range(0,len(b),size)]
for lab,d in zip(labels,snap):
    print(lab,'guard/vptr',f'{u(d,0):08x}/{u(d,4):08x}', 'manager_vptr_match',u(d,4)==base+0x87f720,
          'tab_update_match',u(d,starts['tabvt']+8+0x1ac)==base+0x58308d)
candidates=[]
for off in range(0,57344-40,4):
    node=get_node(snap[0],N+off)
    vt,child,n,prop,parent,depth,*_=node
    if n!=6 or not vt or not C<=child<=C+36864-24:continue
    kids=struct.unpack_from('<6I',snap[0],starts['children']+child-C)
    ch=[get_node(snap[0],k) for k in kids]
    if not all(q and q[0]==vt and 0<=q[2]<=100 for q in ch):continue
    parent_count=sum(q[4]==N+off for q in ch)
    if not parent_count:continue
    vals=[get_node(d,N+off) for d in snap]
    changes=sum(x!=vals[0] for x in vals[1:])
    candidates.append((changes,parent_count,off,[q[2] for q in ch],vals))
print('ROOT_CANDIDATES',len(candidates),'not proven active root')
for changes,pc,off,counts,vals in sorted(candidates,key=lambda q:(q[0],q[1]),reverse=True)[:50]:
    print(f'VA={0xa63000+off:08x} changes={changes} child_parents={pc}/6 counts={counts}',
          'node_states=', [(k,tuple(v[4:])) for k,v in zip(labels,vals)])
