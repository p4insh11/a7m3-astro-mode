#!/usr/bin/env python3
"""Decode E3 ordered read-only regions. No device interaction."""
import argparse
import re
import struct
from pathlib import Path
p = argparse.ArgumentParser()
p.add_argument("log", type=Path)
p.add_argument("raw", type=Path)
args = p.parse_args()
raw = args.raw.read_bytes()
log = args.log.read_text(errors="replace")
pos = 0
state = "UNKNOWN"
candidate = None
for line in log.splitlines():
    if line.startswith("STATE "):
        state = line.split()[1]
        candidate = None
        print(state)
    elif line.startswith("CANDIDATE "):
        candidate = line.split()[1]
        print("  candidate", candidate)
    else:
        m = re.fullmatch(r"REGION (\w+) addr=(0x[0-9a-f]+) bytes=(\d+)", line)
        if not m:
            continue
        name, address, length = m.groups()
        n = int(length)
        if n % 4 or pos+n > len(raw):
            raise SystemExit(f"STOP: malformed or truncated {name} at {pos}")
        values = struct.unpack_from(f"<{n//4}I", raw, pos)
        pos += n
        print(f"  {name:12s} {address} " + " ".join(f"{x:08x}" for x in values))
        if name == "root":
            print(f"    count={values[2]} depth={values[5]} selected={values[6]}")
        if name == "counts":
            print(f"    +1c8 count={values[4]} +1cc..1dc={values[5:10]}")
if pos != len(raw):
    raise SystemExit(f"STOP: {len(raw)-pos} trailing bytes")
if "E3_END" not in log:
    raise SystemExit("PARTIAL: no E3_END; retain log, no new writes")
print("E3_PARSE_OK", pos, "bytes; candidates require offline validation")
