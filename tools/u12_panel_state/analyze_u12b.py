#!/usr/bin/env python3
"""Compare six U12b read-only ObjDisplay snapshots; stable correlations only."""
import argparse
import struct
from pathlib import Path

SIZE = 0x2C8
SIG = {0: 0x0783BD58, 0x270: 0x0783BE98, 0x2A0: 0x0783C3B0}
ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('capture', type=Path)
a = ap.parse_args().capture.read_bytes()
if len(a) != 6 * SIZE:
    raise SystemExit(f'STOP_LENGTH {len(a)} != {6 * SIZE}')
s = [a[i:i+SIZE] for i in range(0, len(a), SIZE)]
if any(struct.unpack_from('<I', x, k)[0] != v for x in s for k, v in SIG.items()):
    raise SystemExit('STOP_IDENTITY')
print('SERVICE LCD1 EVF1 LCD2 EVF2 LCD3')
for off in range(SIZE):
    vals = [x[off] for x in s]
    if vals[1] == vals[3] == vals[5] and vals[2] == vals[4] and vals[1] != vals[2]:
        print(f'PANEL_CORRELATION +0x{off:03x}:', ' '.join(f'{x:02x}' for x in vals))
print('PanelViewPatternMgr:', ' '.join(x[0x2a4:0x2a8].hex() for x in s))
print('Correlation does not prove semantics or safe write/call path.')
