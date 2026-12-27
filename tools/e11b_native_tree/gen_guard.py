"""Audit original disassembly and emit allowed constructor-time Backup_Read return offsets.
No original firmware bytes are shipped."""
import re,sys,collections
from pathlib import Path
lines=Path(sys.argv[1]).read_text().splitlines()
by={}
for l in lines:
 m=re.match(r'\s*([0-9a-f]+):\s',l)
 if m: by[int(m[1],16)]=l
offsets=[]
for i,l in enumerate(lines):
 if 'Bkup_ReadEiPv@plt>' not in l: continue
 ret=int(lines[i+1].split(':')[0],16)
 if ret==0x67b874: continue # CautionConfig ctor ignores status; do not allow.
 a=lines[i+1]
 if '\tcmp\tr0, #0x0' in a:
  a=lines[i+2]
  assert '\tbne' in a,a
 else: assert '\tcbnz\tr0,' in a,a
 target=int(re.search(r'0x([a-f0-9]+) <',a)[1],16)
 assert '\tadd.w\tr7, r7,' in by[target],by[target]
 assert '\tmov\tsp, r7' in by[target+4],by[target+4]
 assert '\tpop' in by[target+6] and 'pc}' in by[target+6],by[target+6]
 offsets.append(ret)
assert len(offsets)==912 and len(set(offsets))==912
out=Path(sys.argv[2])
out.write_text('/* Generated from checked native firmware disassembly; return offsets only. */\nstatic const u32 backup_error_returns[] = {\n'+''.join('  '+','.join(f'0x{x:06x}u' for x in sorted(offsets)[i:i+8])+',\n' for i in range(0,len(offsets),8))+'};\n')
print('912 native error-only returns, one unguarded caller excluded')
