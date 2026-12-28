#!/usr/bin/env python3
"""Offline check of uncompressed ILCE-7M3 ARW stored-code precision.

Reads photographs only. Reports aggregate results, not device identifiers or
file names. A 14-bit stored-code result is not proof of ADC precision.
"""
import argparse
import importlib.util
import struct
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "research/a7m3-403/baseline/inspect_arw.py"
spec = importlib.util.spec_from_file_location("arw_metadata", BASE)
meta = importlib.util.module_from_spec(spec)
spec.loader.exec_module(meta)

def inspect_frame(path):
    m = meta.inspect(path)
    if m["model"] != "ILCE-7M3":
        raise ValueError("Unsupported model for this check")
    w, h = m["width"], m["height"]
    # Central crop: two rows per 16, full 1024-column span, all Bayer phases.
    x = ((w - 1024) // 2) // 2 * 2
    y = ((h - 1024) // 2) // 2 * 2
    if x < 0 or y < 0:
        raise ValueError("Unexpected image dimensions")
    hist = [[0] * 4 for _ in range(4)]
    with path.open("rb") as f:
        for dy in range(0, 1024, 16):
            for r in (0, 1):
                f.seek(m["offset"] + ((y+dy+r)*w+x)*2)
                buf = f.read(2048)
                if len(buf)!=2048:
                    raise ValueError("Truncated image")
                codes = struct.unpack("<1024H", buf)
                for c in (0, 1):
                    counts = Counter(v % 4 for v in codes[c::2])
                    for i in range(4):
                        hist[2*r+c][i] += counts[i]
    # Conservative positive criterion: each phase has all four residues in
    # at least 0.1% of its sampled pixels. This is not an ADC measurement.
    if m["bits_tag"]==14 and all(min(a)/sum(a)>=0.001 for a in hist):
        classification="14bit-code"
    elif m["bits_tag"]==12 and all(sum(a[1:])==0 for a in hist):
        classification="12bit-code"
    else:
        classification="inconclusive"
    n=sum(map(sum,hist))
    non4=sum(sum(a[1:]) for a in hist)
    return classification, m["iso"], m["exposure"], non4/n

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folders", type=Path, nargs="+")
    args=p.parse_args()
    for folder in args.folders:
        paths=sorted(x for x in folder.iterdir() if x.is_file() and x.suffix.lower()==".arw")
        if not paths:
            print(folder.name, ": no ARW files"); continue
        results=[]
        invalid=0
        for path in paths:
            try: results.append(inspect_frame(path))
            except (ValueError,OSError,KeyError,struct.error,IndexError): invalid+=1
        counts=Counter(r[0] for r in results)
        print(f"{folder.name}: n={len(paths)} 14-bit={counts['14bit-code']} "
              f"12-bit={counts['12bit-code']} inconclusive={counts['inconclusive']} invalid={invalid}")
        if results:
            print(f"  ISO={sorted(set(r[1] for r in results))}; "
                  f"exposure(s)={sorted(set(r[2] for r in results))}; "
                  f"non-multiple-of-4 range={min(r[3] for r in results):.2%}–{max(r[3] for r in results):.2%}")
    print("Stored-code evidence only; use matched exposure/ISO and known capture settings. No camera access.")

if __name__=="__main__":
    main()
