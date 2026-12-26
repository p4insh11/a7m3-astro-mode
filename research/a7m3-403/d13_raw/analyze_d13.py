#!/usr/bin/env python3
"""Read-only three-arm A/B/A2 uncompressed ARW analysis; aggregate output only."""
import argparse, collections, json, statistics as st, subprocess, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'baseline'))
from inspect_arw import inspect

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path);p.add_argument('pair_tool',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args(); data={}; settings={}
    keys=('model','firmware','iso','exposure','bits_tag','compression','width','height','cfa','black','white','active_origin','active_size')
    rkeys='n min max mean std unique gap_gcd mod0 mod1 mod2 mod3 greater equal greater4 p99 p999'.split()
    pkeys='n temporal_noise horizontal_corr vertical_corr'.split()
    def stats(v):return {'mean':st.mean(v),'min':min(v),'max':max(v)}
    for group in ('a','b','a2'):
        for kind in ('flat','dark'):
            label=f'{group}/{kind}'; paths=sorted((a.root/group/kind).glob('*.ARW')); assert len(paths)==4,label
            meta=[inspect(f) for f in paths];desc={k:meta[0][k] for k in keys}
            assert all({k:m[k] for k in keys}==desc for m in meta),label
            if kind in settings:assert settings[kind]==desc,label
            settings[kind]=desc
            raw=collections.defaultdict(list);pair=collections.defaultdict(list)
            for i in (0,2):
                x,y=meta[i:i+2]
                rows=subprocess.check_output([str(a.pair_tool),str(paths[i]),str(paths[i+1]),str(x['width']),str(x['height']),str(x['offset']),str(y['offset'])],text=True)
                for line in rows.splitlines():
                    t,fr,roi,ph,*values=line.split(',')
                    d=dict(zip(rkeys if t=='raw' else pkeys,map(float,values)))
                    (raw if t=='raw' else pair)[f'{roi}:{ph}'].append(d)
            data[label]={'frames':len(paths),'settings':desc,'roi_phase':{}}
            for key,records in raw.items():
                data[label]['roi_phase'][key]={'raw':{k:stats([r[k] for r in records]) for k in rkeys},'pair':{k:stats([r[k] for r in pair[key]]) for k in pkeys}}
            print('processed',label,flush=True)
    a.out.write_text(json.dumps(data,indent=2)+'\n')
if __name__=='__main__':main()
