"""Decode E19 trace without creating or accessing camera state."""
import sys
from collections import Counter
from pathlib import Path
lines=Path(sys.argv[1]).read_text().splitlines()
keys=("EVENT","OWNER","MODE","CATEGORY","PAGE","ROW","FLAGS","FIRST","LAST","COUNT")
events=[]
for i,line in enumerate(lines):
    if line!="EVENT": continue
    if i+19>=len(lines) or tuple(lines[i:i+20:2])!=keys: raise SystemExit("incomplete event")
    events.append(dict(zip(keys,(int(x,16) for x in lines[i+1:i+20:2]))))
print("restored:", "E19_STOCK_SLOT_VERIFIED" in lines)
print("complete:", "E19_END_INPUT_TRACE_STOCK_RESTORED" in lines)
print("first last count event owner mode cat page row guard node")
for e in sorted(events,key=lambda e:e["FIRST"]):
    print(e["FIRST"],e["LAST"],e["COUNT"],e["EVENT"],hex(e["OWNER"]),e["MODE"],e["CATEGORY"],e["PAGE"],e["ROW"],e["FLAGS"]&255,int(bool(e["FLAGS"]&256)))
print("owners:",len({e["OWNER"] for e in events}))
print("observed codes:",dict(sorted(Counter({n:sum(e["COUNT"] for e in events if e["EVENT"]==n) for n in {e["EVENT"] for e in events}}).items())))
