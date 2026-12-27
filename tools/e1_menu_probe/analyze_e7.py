#!/usr/bin/env python3
"""Decode the ordered E7 bounded read-only capture; never generate writes."""
import re
import struct
import sys
from pathlib import Path

def main(log_path, raw_path):
    raw = Path(raw_path).read_bytes()
    pos = 0
    for line in Path(log_path).read_text(errors='replace').splitlines():
        if line.startswith(('STATE ', 'VIEW ', 'PRECHECK_', 'E7_END', 'STOP_', 'GOT_', 'VIEW_', 'GROUP_', 'LOOKUP_', 'DECODER_', 'REGISTRY_', 'LAYOUT_', 'LAYOUTER_', 'WIDGET_', 'CONVERTER', 'MASTER', 'NESTED_', 'E7_TARGET_FOUND', 'E7_PARTIAL', 'WAIT_MENU')):
            print(line)
        m = re.fullmatch(r'REGION (\w+) addr=(0x[0-9a-fA-F]+) bytes=(\d+)', line)
        if not m:
            continue
        label, addr, size = m.groups()
        size = int(size)
        if size not in (4, 16, 28, 32, 36, 44, 64) or pos + size > len(raw):
            raise ValueError(f'invalid region {line}')
        words = struct.unpack_from('<'+'I'*(size//4), raw, pos)
        print(f'  {label:18} {addr}: ' + ' '.join(f'{x:08x}' for x in words))
        pos += size
    if pos != len(raw):
        raise ValueError(f'length mismatch: parsed {pos}, file {len(raw)}')
    print(f'E7_PARSE_OK {pos} bytes; read-only evidence, not a patch')
if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('usage: analyze_e7.py e7.log e7.raw')
    main(*sys.argv[1:])
