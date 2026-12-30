from pathlib import Path
import struct,sys
from capstone import *
b=Path(sys.argv[1]).read_bytes(); base=0x635c6000
strings=[b'CorrectLongExpDefect_SA ERROR!',b'LongExpDefectPixMerge ERROR!',b'LongExpDefectCorr Mode Error',b'buildLongExpCapData_DDC:',b'ExecDefectCorrection:: Task Err',b'bulb Table',b'uc_BulbStatus',b'SplitExpRead',b'ReadExecute (snr_expread_count',b'[NSX_OPD]: [rcraw_spatial_equal]',b'Stage_Branch_LoadLongExpDefCorData',b'CheckSetLongExpNR',b'ERROR: Defect Correction SA Execute',b'Stage_ExpRead.cpp',b'Stage_Develop.cpp',b'SET_LONG_EXP_NR']
targets={}
for s in strings:
 i=0
 while (o:=b.find(s,i))>=0: targets[base+o]=s.decode();i=o+len(s)
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB|CS_MODE_LITTLE_ENDIAN)
for i in range(0,min(0x8c0000,len(b))-4,2):
 h=struct.unpack_from('<H',b,i)[0]
 pc=(i+4)&~3
 if h&0xf800==0x4800:
  reg=(h>>8)&7;loc=pc+4*(h&255);width=2
 elif h in (0xf8df,0xf85f):
  h2=struct.unpack_from('<H',b,i+2)[0];reg=h2>>12;loc=pc+(h2&4095)*(1 if h==0xf8df else -1);width=4
 else:continue
 if not 0<=loc<=len(b)-4:continue
 val=struct.unpack_from('<I',b,loc)[0]
 if val in targets:
  print('absolute',targets[val],hex(base+i),hex(base+loc))
 for j in range(i+width,min(i+50,len(b)-2),2):
  x=struct.unpack_from('<H',b,j)[0]
  if x&0xff78!=0x4478 or (x&7)|((x>>4)&8)!=reg:continue
  a1=(val+base+j+4)&0xffffffff;a2=(val+base+((j+4)&~3))&0xffffffff
  a=a1 if a1 in targets else a2
  if a not in targets:continue
  print('pic',targets[a],hex(base+i),hex(base+j),hex(base+loc),hex(a))
  for ins in md.disasm(b[i:j+12],base+i):print(f' {ins.address:#010x}: {ins.mnemonic:9} {ins.op_str}')
