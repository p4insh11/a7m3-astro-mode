#!/usr/bin/env python3
"""Decode independently captured A7M3 RGBA4444 linear OSD candidate, offline only."""
import argparse, collections, hashlib, json, struct, zlib
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('capture',type=Path)
p.add_argument('output',type=Path)
a=p.parse_args();b=a.capture.read_bytes()
if len(b)!=640*480*2:p.error('Expected exactly 614400 bytes')
v=struct.unpack('<307200H',b)
a.output.mkdir(parents=True,exist_ok=True)
def chunk(k,d):
    return struct.pack('>I',len(d))+k+d+struct.pack('>I',zlib.crc32(k+d)&0xffffffff)
def png(name,rows,kind):
    header=struct.pack('>2I5B',640,480,8,kind,0,0,0)
    (a.output/name).write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',header)+chunk(b'IDAT',zlib.compress(b''.join(rows)))+chunk(b'IEND',b''))
png('osd_rgba.png',(b'\0'+bytes(c for n in v[y*640:(y+1)*640] for c in (((n>>12)&15)*17,((n>>8)&15)*17,((n>>4)&15)*17,(n&15)*17)) for y in range(480)),6)
png('alpha.png',(b'\0'+bytes((n&15)*17 for n in v[y*640:(y+1)*640]) for y in range(480)),0)
hist=collections.Counter(v)
report={'sha256':hashlib.sha256(b).hexdigest(),'size':len(b),'unique_words':len(hist),'alpha_histogram':dict(sorted(collections.Counter(n&15 for n in v).items())),'top_words':{f'{n:04x}':c for n,c in hist.most_common(20)}}
(a.output/'stats.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
