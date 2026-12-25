from pathlib import Path
import struct,sys,collections
from capstone import Cs,CS_ARCH_ARM,CS_MODE_THUMB,CS_MODE_LITTLE_ENDIAN
p=Path(sys.argv[1]); b=p.read_bytes(); base=0x635c6000
targets=[b'CorrectLongExpDefect_SA ERROR!',b'LongExpDefectPixMerge ERROR!',b'LongExpDefectCorr Mode Error',b'buildLongExpCapData_DDC:',b'ExecDefectCorrection:: Task Err',b'bulb Table',b'uc_BulbStatus',b'SplitExpRead',b'ReadExecute (snr_expread_count',b'[NSX_OPD]: [rcraw_spatial_equal]',b'Stage_Branch_LoadLongExpDefCorData',b'CheckSetLongExpNR',b'ERROR: Defect Correction SA Execute']
ts=collections.defaultdict(list)
for s in targets:
 i=0
 while (o:=b.find(s,i))>=0:
  ts[(base+o)&0xffff].append((base+o,s));i=o+len(s)
def mov(h1,h2):
 if h2&0x8000:return None
 typ=h1&0xfbf0
 if typ not in (0xf240,0xf2c0):return None
 return typ,((h1&15)<<12)|(((h1>>10)&1)<<11)|(((h2>>12)&7)<<8)|(h2&255),(h2>>8)&15
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB|CS_MODE_LITTLE_ENDIAN)
# First strings start ~8e0000; run against file to 8e0000 as candidate text region.
for i in range(0,min(0x8e0000,len(b))-4,2):
 h1,h2=struct.unpack_from('<HH',b,i)
 m=mov(h1,h2)
 if not m or m[0]!=0xf240 or m[1] not in ts:continue
 for j in range(i+4,min(i+100,len(b)-4),2):
  n=mov(*struct.unpack_from('<HH',b,j))
  if not n or n[0]!=0xf2c0 or n[2]!=m[2]:continue
  a=(n[1]<<16)|m[1]
  for va,s in ts[m[1]]:
   if va!=a:continue
   print(f'{s.decode()} VA={va:#x} probable Thumb xref {base+i:#x} / {base+j:#x}')
   for ins in md.disasm(b[i:j+16],base+i):print(f' {ins.address:#010x}: {ins.mnemonic:9} {ins.op_str}')
