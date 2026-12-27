#!/usr/bin/env python3
"""Locate ObjDisplay candidates in U12a bounded capture; no device access."""
import argparse
import hashlib
import struct
from pathlib import Path

BASE = 0x16000
SIZE = 160 * 4096
OBJECT_SIZE = 0x2C8
SIG = {0: 0x0783BD58, 0x270: 0x0783BE98, 0x2A0: 0x0783C3B0}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('capture', type=Path)
    ap.add_argument('--base', type=lambda x: int(x, 0), default=BASE)
    args = ap.parse_args()
    data = args.capture.read_bytes()
    if args.base < BASE or args.base % 4096 or not data or len(data) % 4096 or len(data) > SIZE:
        raise SystemExit(f'STOP_LENGTH_OR_BASE: {len(data)} base={args.base:#x}')
    print('SHA256', hashlib.sha256(data).hexdigest())
    hits = 0
    for off in range(0, len(data) - OBJECT_SIZE + 1, 4):
        if struct.unpack_from('<I', data, off)[0] != SIG[0]:
            continue
        n = sum(struct.unpack_from('<I', data, off + k)[0] == v for k, v in SIG.items())
        print(f'CANDIDATE 0x{args.base+off:08x} vptr_matches={n}/3')
        if n == 3:
            hits += 1
            print('  PanelViewPattern bytes +0x2a4:', data[off+0x2a4:off+0x2a8].hex())
    print('TRIPLE_MATCHES', hits)
    if hits != 1:
        print('STOP: no unique candidate; no address may be reused for writes.')
    else:
        print('READ_ONLY_CANDIDATE: fresh object and panel behavior still require validation.')


if __name__ == '__main__':
    main()
