"""Read-only baseline for uncompressed ILCE-7M3 TIFF-based ARW files.
No MakerNote identifiers, thumbnails or private metadata are exported.
"""
from pathlib import Path
import struct, json, sys

def inspect(p):
    with p.open("rb") as f:
        h=f.read(8)
        if h[:4]!=b'II*\0': raise ValueError('Expected little-endian TIFF')
        def ifd(off):
            f.seek(off)
            n=struct.unpack('<H',f.read(2))[0]
            if n>512:raise ValueError('Unexpected IFD count')
            d={}
            for j in range(n):
                f.seek(off+2+12*j)
                tag,t,c,v=struct.unpack('<HHI4s',f.read(12))
                sz={1:1,2:1,3:2,4:4,5:8}.get(t,0)*c
                if not sz or sz>1024:continue
                if sz<=4:b=v[:sz]
                else:f.seek(struct.unpack('<I',v)[0]);b=f.read(sz)
                if t==2:val=b.rstrip(b'\0').decode('ascii','replace')
                elif t in (1,3,4):val=list(struct.unpack('<'+{1:'B',3:'H',4:'I'}[t]*c,b))
                else:val=[a/z if z else None for a,z in struct.iter_unpack('<II',b)]
                d[tag]=val
            return d
        d=ifd(struct.unpack('<I',h[4:])[0]);raw=ifd(d[0x14a][0]);ex=ifd(d[0x8769][0])
        def scalar(t):return raw[t][0]
        w,h=scalar(0x100),scalar(0x101);start=scalar(0x111);size=scalar(0x117)
        if scalar(0x103)!=1 or scalar(0x115)!=1 or scalar(0x116)!=h or size!=w*h*2 or start+size>p.stat().st_size:raise ValueError('Not a single uncompressed 16-bit storage strip')
        return dict(group=p.parent.name,file=p.name,model=d[0x110],firmware=d[0x131],iso=ex[0x8827][0],exposure=ex[0x829a][0],bits_tag=scalar(0x102),compression=scalar(0x103),width=w,height=h,offset=start,strip_bytes=size,cfa=raw[0x828e],black=raw[0x7310],white=scalar(0xc61d),active_origin=raw[0xc61f],active_size=raw[0xc620])
if __name__=='__main__':
    pp=Path(sys.argv[1]); rows=[inspect(p) for p in sorted(pp.rglob('*.ARW'))]
    json.dump(rows,sys.stdout,indent=2)
