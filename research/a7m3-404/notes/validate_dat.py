#!/usr/bin/env python3
"""Read-only Sony UFU DAT validator: bounds, chunk sequence and DEND CRC."""
import argparse, struct, pathlib, zlib, json
def validate(path):
    size = path.stat().st_size
    chunks = []
    with path.open('rb') as f:
        if f.read(8) != b'\x89UFU\r\n\x1a\n':
            raise ValueError('Wrong UFU signature')
        while f.tell() < size:
            pos=f.tell()
            header=f.read(8)
            if len(header)!=8: raise ValueError('Truncated chunk header')
            n,tag=struct.unpack('>I4s',header)
            if tag not in (b'DATV',b'PROV',b'UDID',b'FDAT',b'DEND'):
                raise ValueError(f'Unexpected chunk {tag!r} at {pos:#x}')
            if f.tell()+n>size: raise ValueError('Truncated chunk body')
            chunks.append((tag.decode(),pos+8,n))
            if tag==b'DEND':
                if n!=4 or f.tell()+n!=size: raise ValueError('Invalid DEND')
                expected=struct.unpack('>I',f.read(4))[0]
                f.seek(0); left=pos; actual=0
                while left:
                    data=f.read(min(left,1024*1024))
                    actual=zlib.crc32(data,actual); left-=len(data)
                if actual!=expected: raise ValueError(f'CRC mismatch: {actual:08x} != {expected:08x}')
                if [c[0] for c in chunks] != ['DATV','PROV','UDID','FDAT','DEND']: raise ValueError('Unexpected chunk sequence')
                return {'size':size,'crc32':f'{actual:08x}','chunks':chunks}
            f.seek(n,1)
    raise ValueError('Missing DEND')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('dat',type=pathlib.Path);a=p.parse_args()
    try: print(json.dumps(validate(a.dat),indent=2))
    except (OSError,ValueError) as e: p.exit(1,f'INVALID: {e}\n')
