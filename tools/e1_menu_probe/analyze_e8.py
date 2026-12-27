#!/usr/bin/env python3
"""Strictly decode E8 capture; no device I/O or addresses for writes."""
import re
import struct
import sys
from pathlib import Path

def analyze(log, raw):
    regions = {}
    pos = 0
    for line in log.splitlines():
        m = re.fullmatch(r"REGION (\w+) addr=(0x[0-9a-fA-F]+) bytes=(\d+)", line)
        if not m:
            continue
        key, addr, size = m.groups()
        addr, size = int(addr,16), int(size)
        if key in regions or size not in (4,16,24,28,32,40,44,64,7076) or pos+size > len(raw):
            raise ValueError("invalid region "+line)
        regions[key] = (addr,raw[pos:pos+size])
        pos += size
    if pos != len(raw):
        raise ValueError("capture length mismatch")
    print("E8_PARSE_OK",pos)
    required = ("widget_vptr","widget_counts","widget_tail","root_node","root_children","icon_groups","widget_counts_final")
    if not all(k in regions for k in required) or "E8_TARGET_FOUND" not in log.splitlines() or "WIDGET_MATCH_READONLY" not in log.splitlines():
        print("E8_PARTIAL: retain evidence; no deployment decision")
        return False
    w, vp = regions["widget_vptr"]
    expected_offsets = {"widget_counts":0x1b8,"widget_tail":0x18194,"icon_groups":0xb80,"widget_counts_final":0x1b8}
    assert all(regions[k][0] == w+v for k,v in expected_offsets.items()), "widget linkage"
    assert struct.unpack("<I",vp)[0] == 0x1598b498, "widget type"
    counts=struct.unpack("<11I",regions["widget_counts"][1])
    final=struct.unpack("<11I",regions["widget_counts_final"][1])
    tail=struct.unpack("<7I",regions["widget_tail"][1])
    root_addr, root_data=regions["root_node"]
    root=struct.unpack("<10I",root_data)
    children=struct.unpack("<6I",regions["root_children"][1])
    assert root_addr == tail[-1] == 0x15b1d3dc, "root pointer"
    assert counts[4] == final[4] == root[2] == 6, "stock count"
    assert root[0] == 0x1645cec8 and root[1] == regions["root_children"][0] == 0x159a911c, "root type or array"
    assert children == tuple(0x150b6000+x for x in (0xa69c88,0xa67274,0xa6c388,0xa6c3b0,0xa6c3d8,0xa6c400)), "children"
    data=regions["icon_groups"][1]
    assert len(data)==7076, "group length"
    for i in range(7):
        icon=struct.unpack_from("<I",data,i*0x220)[0]
        bar=struct.unpack_from("<I",data,0x1a60-0xb80+i*0x220)[0]
        print(f"slot {i+1}: icon={icon:08x} bar={bar:08x}")
        assert icon==bar==0x077f67f0, f"slot {i+1} type mismatch"
    print("E8_SEVEN_SLOTS_MATCH: stock object only; no menu patch validated")
    return True

if __name__ == "__main__":
    if len(sys.argv)!=3:
        raise SystemExit("usage: analyze_e8.py e8.log e8.raw")
    try:
        ok=analyze(Path(sys.argv[1]).read_text(errors="replace"),Path(sys.argv[2]).read_bytes())
    except (ValueError,AssertionError,struct.error) as e:
        raise SystemExit("STOP: "+str(e))
    raise SystemExit(0 if ok else 2)
