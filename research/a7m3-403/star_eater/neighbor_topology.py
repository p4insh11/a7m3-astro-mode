#!/usr/bin/env python3
"""Aggregate topology statistics without publishing file names or raw data."""
import argparse, collections, json, subprocess, sys
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('root',type=Path); p.add_argument('inventory',type=Path)
p.add_argument('program',type=Path); p.add_argument('out',type=Path); p.add_argument('--full',action='store_true')
a=p.parse_args()
rows=json.loads(a.inventory.read_text())
keys="n gt eq gt4 bright8 bright8gt bright8eq bright16 bright16gt bright16eq".split()
groups=collections.defaultdict(collections.Counter)
frames=collections.Counter()
for r in rows:
    assert r['model']=='ILCE-7M3' and r['firmware']=='ILCE-7M3 v4.03'
    assert r['compression']==1 and r['cfa']==[0,1,1,2] and r['strip_bytes']==r['width']*r['height']*2
    g=r['group'];frames[g]+=1
    path=a.root/g/r['file']
    args=[str(a.program.resolve()),str(path),str(r['width']),str(r['height']),str(r['offset']),*map(str,r['black'])]
    if a.full: args.append('--full')
    for line in subprocess.check_output(args,text=True).splitlines():
        phase,topology,*counts=line.split(',')
        groups[g,phase,topology].update(dict(zip(keys,map(int,counts))))
    print(g,frames[g],file=sys.stderr,flush=True)
out={}
for (g,ph,t),v in sorted(groups.items()):
    out.setdefault(g,{'frames':frames[g],'phases':{}})['phases'].setdefault(ph,{})[t]=dict(v)
a.out.write_text(json.dumps(out,indent=2)+'\n')
