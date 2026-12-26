#!/usr/bin/env python3
"""Reproduce selected offline disassembly. Requires Capstone 5.x."""
import hashlib, sys
from pathlib import Path
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_LITTLE_ENDIAN
BASE = 0x635c6000
SHA = 'e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7'
b = Path(sys.argv[1]).read_bytes()
if hashlib.sha256(b).hexdigest() != SHA:
    raise SystemExit('Unexpected image SHA256')
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
md.skipdata = True
ranges = [
    ('BFNR',0x639000d0,0x63900264),
    ('DFE RAW transfer excerpt',0x63908964,0x639089ce),
    ('DFE RAW transfer branch',0x6390a0a0,0x6390a22a),
    ('Load long exposure defect data',0x6390a240,0x6390a334),
    ('Mode selection excerpt',0x63909534,0x639095c4),
    ('Mode dispatch excerpt',0x63907f60,0x63907fb8),
    ('Long exposure SA correction',0x63902d24,0x63902e64),
    ('Mode1/2 helper',0x63dc6c54,0x63dc6cf2),
    ('Mode0 helper',0x63dc6cf2,0x63dc6d82),
    ('Threshold getter thunk',0x63ceca0a,0x63ceca10),
    ('Threshold getter',0x637b56f8,0x637b5704),
    ('Mode helper predicate',0x637bc5f0,0x637bc600),
    ('Mode1 vs 2 predicate',0x63cee64a,0x63cee664),
    ('Correction parameter common worker excerpt',0x63bee890,0x63beea76),
    ('Correction subworker',0x63dc6bbc,0x63dc6c54),
    ('BFNR parameter job',0x6397599c,0x639759e4),
]
print('IMAGE SHA256',SHA)
for label, a, z in ranges:
    print(f'=== {label}: {a:08x} - {z:08x}')
    for i in md.disasm(b[a-BASE:z-BASE],a):
        print(f'{i.address:08x} {i.mnemonic:12} {i.op_str}')
