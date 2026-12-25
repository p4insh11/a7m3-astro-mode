#!/usr/bin/env python3
"""Read-only RAW code statistics. Does not decide ADC bit depth automatically.
Install numpy/rawpy on the PC/Mac host, not on the camera.
"""
from pathlib import Path
from collections import defaultdict
import argparse, csv, sys

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder",type=Path,help="Root containing named test-group subfolders")
    ap.add_argument("--out",type=Path,default=Path("raw_stats.csv"))
    ap.add_argument("--roi",type=int,default=1024,help="Central square in mosaic pixels, even size")
    args=ap.parse_args()
    if args.roi<16 or args.roi%2: ap.error("ROI must be an even integer >=16")
    if args.out.exists(): ap.error("Output exists; choose a new CSV filename")
    try:
        import numpy as np
        import rawpy
    except ImportError:
        ap.exit(1,"Install dependencies: python -m pip install numpy rawpy\n")
    paths=sorted(p for p in args.folder.rglob("*") if p.is_file() and p.suffix.lower()==".arw")
    if not paths: ap.error("No ARW files found")
    groups=defaultdict(list)
    rows=[]
    def stats(a):
        a=np.asarray(a,dtype=np.int32).ravel()
        counts=np.bincount(a-a.min())
        occupied=np.flatnonzero(counts)
        out={"n":int(a.size),"min":int(a.min()),"max":int(a.max()),
             "mean":float(a.mean()),"std":float(a.std()),"unique_codes":len(occupied),
             "occupied_span_fraction":float(len(occupied)/len(counts)),
             "code_gap_gcd":int(np.gcd.reduce(np.diff(occupied))) if len(occupied)>1 else 0}
        for m in (2,4,8,16):
            h=np.bincount(a%m,minlength=m)
            out[f"mod{m}_fractions"]=";".join(f"{x/a.size:.6f}" for x in h)
            out[f"mod{m}_dominant"]=float(h.max()/a.size)
        return out
    for p in paths:
        group=str(p.parent.relative_to(args.folder))
        with rawpy.imread(str(p)) as raw:
            image=raw.raw_image_visible
            pattern=raw.raw_pattern
            if pattern is None or pattern.shape!=(2,2) or image.ndim!=2:
                raise RuntimeError(f"{p}: not a 2x2 Bayer mosaic")
            h,w=image.shape
            n=min(args.roi,h//2*2,w//2*2)
            if n<16: raise RuntimeError(f"{p}: ROI too small")
            y=((h-n)//2)//2*2;x=((w-n)//2)//2*2
            crop=image[y:y+n,x:x+n].astype(np.int32,copy=True)
            phases={}
            for dy in (0,1):
                for dx in (0,1):
                    name=f"{dy},{dx}"
                    c=int(raw.raw_colors_visible[y+dy,x+dx])
                    a=crop[dy::2,dx::2]
                    phases[name]=a
                    rows.append(dict(group=group,file=p.name,pair="",kind="raw",phase=name,
                        color_index=c,white_level=int(raw.white_level),
                        black_level=int(raw.black_level_per_channel[c]),**stats(a)))
            descriptor=(h,w,n,y,x,tuple(int(q) for q in pattern.ravel()),
                        int(raw.white_level),tuple(raw.black_level_per_channel))
            # Non-overlapping pairs; keep only one previous frame in each group.
            if groups[group]:
                oldname,olddesc,oldphases=groups[group].pop()
                if olddesc!=descriptor:
                    raise RuntimeError(f"{group}: inconsistent frame geometry/pattern/levels; split group")
                for phase,a in phases.items():
                    diff=a-oldphases[phase]
                    rows.append(dict(group=group,file=p.name,pair=oldname,kind="pair_difference",phase=phase,
                        color_index="",white_level="",black_level="",**stats(diff)))
            else:
                groups[group].append((p.name,descriptor,phases))
    with args.out.open("x",newline="",encoding="utf-8-sig") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader();writer.writerows(rows)
    print(f"{len(paths)} ARW; {len(rows)} statistics rows; written {args.out}")
    print("Compare stock 30s, stock BULB, candidate BULB, and restored BULB at the same ISO/exposure.")
    print("Residue/occupancy alone is not proof of ADC bit depth; verify dark/flat pairs and decoder scaling.")
if __name__=="__main__": main()
