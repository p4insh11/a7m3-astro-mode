"""Read-only comparison of A7R3 source signature with extracted A7M3/A7R2 stock RTOS images."""
from pathlib import Path
import re, hashlib
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

ROOT=Path(__file__).resolve().parents[2]
source=ROOT/'local/a7r3-ram-extension-menu/src/kmod/a7r3_bulb14_data.h'
src=source.read_text()
def arr(name):
    m=re.search(r'\b'+name+r'\[A7R3_BULB14_LEN\]\s*=\s*\{([^}]+)\}',src)
    return bytes(int(x,16) for x in re.findall(r'0x([0-9a-fA-F]{2})\b',m.group(1)))
orig=arr('A7R3_BULB14_ORIG');patch=arr('A7R3_BULB14_PATCH')
assert len(orig)==len(patch)==96
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
def dis(b,a):
    for x in md.disasm(b,a):
        print(f'{x.address:08x} {x.bytes.hex():8} {x.mnemonic:10} {x.op_str}')
print('REFERENCE ORIGINAL');dis(orig,0x6390bafe)
print('REFERENCE PATCHED');dis(patch,0x6390bafe)
for m,base,a,z in [('a7m3-404',0x635c6000,0x6391c28a,0x6391c2f4),('a7r2-401',0x43541000,0x4388c628,0x4388c6de)]:
    b=(ROOT/f'local/firmware/{m}/av-cam.bin').read_bytes()
    print(m,'sha256',hashlib.sha256(b).hexdigest())
    # Distinctive invariant mode-selection instruction sequences.
    anchor=orig[48:64]
    hits=[x.start() for x in re.finditer(re.escape(anchor),b)]
    print('16-byte mode-map anchor matches:',[hex(base+i) for i in hits])
    if m=='a7m3-404':
        candidates=[i-48 for i in hits]
        for i in candidates:
            block=b[i:i+len(orig)]
            diffs=[(j,hex(x),hex(y)) for j,(x,y) in enumerate(zip(orig,block)) if x!=y]
            print('candidate VA',hex(base+i),'file offset',hex(i),'matching bytes',len(orig)-len(diffs),'/',len(orig),'differences',diffs)
    print('STOCK CANDIDATE DISASSEMBLY');dis(b[a-base:z-base],a)
