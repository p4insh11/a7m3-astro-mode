#!/usr/bin/env python3
"""Offline exact-hash anchor scanner; no access to camera or firmware modification."""
import sys, hashlib, struct, re
from pathlib import Path
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_LITTLE_ENDIAN
BASE = 0x635c6000
SHA = 'e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7'
b = Path(sys.argv[1]).read_bytes()
if hashlib.sha256(b).hexdigest() != SHA:
    raise SystemExit('Unexpected image SHA256')
pattern = re.compile(rb'DFENR|DfeNrOnOff|DfeNrDisabled|CamNrOnOff|S_CAMNR_ONOFF|S_DFENR_ONOFF|CalcNrOnOff|SetNrOnOff|CapSnrModejudge|CamCore nrParamSet|DDC OFFSET|CaptureSetPowerSave|ImagerSleep|BFNR|Stage_DfeRawTrans|Stage_Branch_LoadLongExpDefCorData|LongExpDefect|DefectCorrection|Defect Correction|rcraw_spatial_equal|buildLongExpCapData_DDC', re.I)
targets = {}
for m in re.finditer(rb'[ -~]{7,}', b):
    if pattern.search(m.group()):
        targets[BASE+m.start()] = m.group()[:160].decode('ascii')
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB|CS_MODE_LITTLE_ENDIAN)
def dis(a, end):
    for ins in md.disasm(b[a:end], BASE+a):
        print(f'    {ins.address:08x} {ins.mnemonic:12} {ins.op_str}')
print('IMAGE SHA256', SHA)
for va, s in targets.items():
    p = struct.pack('<I', va)
    hits = [hex(BASE+m.start()) for m in re.finditer(re.escape(p),b)]
    print(f'ANCHOR {va:08x} {s} | absolute occurrences: {" ".join(hits)}')
# Indexed search for PC-relative LDR followed by ADD reg,PC.
# This is heuristic; literal pools and table bytes can decode like instructions.
for i in range(0,0x8c0000-4,2):
    h = struct.unpack_from('<H',b,i)[0]; pc=(i+4)&~3
    if h&0xf800==0x4800:
        reg=(h>>8)&7; loc=pc+4*(h&255); width=2
    elif h in (0xf8df,0xf85f):
        h2=struct.unpack_from('<H',b,i+2)[0]; reg=h2>>12; loc=pc+(h2&4095)*(1 if h==0xf8df else -1); width=4
    else: continue
    if not 0<=loc<=len(b)-4:continue
    val=struct.unpack_from('<I',b,loc)[0]
    if val in targets:
        print('ABS',hex(BASE+i),hex(BASE+loc),targets[val])
    for j in range(i+width,i+50,2):
        h2=struct.unpack_from('<H',b,j)[0]
        if h2&0xff78!=0x4478 or (h2&7)|((h2>>4)&8)!=reg:continue
        va=(val+BASE+j+4)&0xffffffff
        if va not in targets:va=(val+BASE+((j+4)&~3))&0xffffffff
        if va not in targets:continue
        print('PIC',hex(BASE+i),hex(BASE+j),hex(va),targets[va])
        dis(i,j+12)
