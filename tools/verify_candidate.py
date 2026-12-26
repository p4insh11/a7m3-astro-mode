#!/usr/bin/env python3
"""Offline only: validate a local stock av-cam.bin and derive/audit the R3 port.
No camera access, no device I/O, no firmware image output. Python 3.9+.
"""
import argparse
import hashlib
import json
import re
import struct
from pathlib import Path

BASE = 0x635C6000
VA = 0x6391C292
OFF = VA - BASE
STOCK_SHA = "e1b0f84e8323005a34b43de6dd0083fca712d2c654f0d9716512e0a54631bbe7"
EXPECTED_SIZE = 18449784
R3_DELTA = (0, 12, 22, 88, 90, 94)
# Reference: user-cloned Kevin2651486613/a7r3-ram-extension-menu,
# src/kmod/a7r3_bulb14_data.h at 1709ae76035cebea768e862f8745dee37fcf5da5.
# Only changed halfwords, not a firmware image.
CHANGES = ((0, 0xd02a, 0xd005), (12, 0xe024, 0xbf00),
           (22, 0xbb1b, 0xb9fb), (88, 0xf894, 0xf8d4),
           (90, 0x37f6, 0x31b8), (94, 0xd0d6, 0xd0db))

def digest(b):
    return hashlib.sha256(b).hexdigest()

def need(ok, message):
    if not ok:
        raise ValueError(message)

def r3_arrays(path):
    s = path.read_text(encoding="utf-8")
    def get(name):
        m = re.search(r'\b'+name+r'\[A7R3_BULB14_LEN\]\s*=\s*\{([^}]+)\}', s)
        need(m is not None, "R3 array missing: "+name)
        return bytes(int(x,16) for x in re.findall(r'0x([0-9a-fA-F]{2})\b',m.group(1)))
    return get("A7R3_BULB14_ORIG"), get("A7R3_BULB14_PATCH")

def apply_block(block, enable):
    need(len(block)==96, "Wrong block length")
    # The caller verifies full-block identity first. Reject unknown/mixed states.
    result = bytearray(block)
    for off, old, new in CHANGES:
        expect, replacement = (old,new) if enable else (new,old)
        need(struct.unpack_from("<H",block,off)[0]==expect,
             "Unexpected halfword at "+hex(off))
        struct.pack_into("<H",result,off,replacement)
    return bytes(result)

def verify(image, r3, firmware="4.04"):
    need(firmware in ("4.03", "4.04"), "Unsupported provenance label")
    need(len(image)==EXPECTED_SIZE, "Wrong RTOS image length")
    need(digest(image)==STOCK_SHA, "Wrong RTOS SHA256; no override")
    orig, ref_patch = r3
    need(len(orig)==len(ref_patch)==96,"Wrong reference block length")
    changed = tuple(i for i in range(0,96,2) if orig[i:i+2]!=ref_patch[i:i+2])
    need(changed==R3_DELTA,"Unexpected reference patch locations")
    for off, old, new in CHANGES:
        need(struct.unpack_from("<H",orig,off)[0]==old and
             struct.unpack_from("<H",ref_patch,off)[0]==new,"Unexpected reference patch values")
    anchor=orig[48:64]
    need(image.count(anchor)==1 and image.find(anchor)==OFF+48,"Non-unique/moved anchor")
    block=image[OFF:OFF+96]
    diffs=[i for i,(a,b) in enumerate(zip(block,orig)) if a!=b]
    need(diffs==[74,75],"Unexpected M3-vs-R3 original differences")
    candidate=apply_block(block,True)
    need(candidate[72:76]==block[72:76],"M3-specific BL changed")
    need([i for i,(a,b) in enumerate(zip(block,candidate)) if a!=b] ==
         [i for i,(a,b) in enumerate(zip(orig,ref_patch)) if a!=b],
         "Changed-byte pattern mismatch")
    need(apply_block(candidate,False)==block,"Rollback failed")
    # Whole image round trip in host memory only. No firmware binary is written.
    memory=bytearray(image);memory[OFF:OFF+96]=candidate
    candidate_image_hash=digest(memory)
    memory[OFF:OFF+96]=block
    need(digest(memory)==STOCK_SHA,"Full image round trip failed")
    return {"status":"OFFLINE_ONLY_NOT_AUTHORIZED_FOR_CAMERA_LOAD",
            "model":"ILCE-7M3","firmware":firmware,"stock_image_sha256":STOCK_SHA,
            "reference_diff_byte_indices":diffs,"candidate_va":hex(VA),
            "file_offset":hex(OFF),"original_block_sha256":digest(block),
            "candidate_block_sha256":digest(candidate),
            "hypothetical_full_image_sha256":candidate_image_hash,
            "modified_halfwords":[{"va":hex(VA+i),"file_offset":hex(OFF+i),
                                   "stock_halfword":hex(a),"candidate_halfword":hex(b)}
                                   for i,a,b in CHANGES],
            "modified_byte_count":sum(a!=b for a,b in zip(block,candidate)),
            "static_round_trip":"PASS","runtime_preflight":"NOT_RUN",
            "adc_raw_validation":"NOT_RUN"}

def selftest(image, r3, firmware="4.04"):
    manifest=verify(image,r3,firmware)
    wrong=bytearray(image);wrong[OFF]^=1
    try: verify(wrong,r3)
    except ValueError: pass
    else: raise AssertionError("Tampered image accepted")
    try: verify(image[:-1],r3)
    except ValueError: pass
    else: raise AssertionError("Truncated image accepted")
    wrong_ref=bytearray(r3[1]);wrong_ref[2]^=1
    try: verify(image,(r3[0],bytes(wrong_ref)))
    except ValueError: pass
    else: raise AssertionError("Wrong reference accepted")
    return manifest

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("av_cam",type=Path)
    ap.add_argument("r3_header",type=Path)
    ap.add_argument("--firmware", choices=("4.03", "4.04"), default="4.04",
                    help="Provenance label from camera/update metadata; identical RTOS hash for both versions")
    ap.add_argument("--json",type=Path,help="Create a new audit report (never overwrite)")
    args=ap.parse_args()
    try:
        report=selftest(args.av_cam.read_bytes(),r3_arrays(args.r3_header),args.firmware)
    except (ValueError,OSError) as e:
        ap.exit(1,"STOP: "+str(e)+"\n")
    report["negative_tests"]="PASS: modified source, truncated source, changed reference rejected"
    result=json.dumps(report,indent=2)
    print(result)
    if args.json:
        with args.json.open("x",encoding="utf-8") as f: f.write(result+"\n")

if __name__=="__main__":
    main()
