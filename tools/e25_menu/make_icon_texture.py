#!/usr/bin/env python3
"""Offline converter for the original ASTRO artwork.

Reads the two 91x66 RGBA design PNGs (normal gray / selected white) and writes
two 96x66 RGBA4444 (16-bit little-endian) frames for the E25 native icon helper.
The 96-pixel row pitch is a conservative 16-pixel alignment; columns 91..95 are
transparent zero words. 8-bit channels are rounded to 4 bits with
q = (c + 8) // 17, the same expansion (q * 17) used by the U3 OSD decoder.

File layout (25344 bytes total):
  [0..12672)      normal frame,   96 x 66 words
  [12672..25344)  selected frame, 96 x 66 words
Each word is (R4 << 12) | (G4 << 8) | (B4 << 4) | A4, matching the observed
GEN_QRCode format-7 black (0x000f) and light-gray (0xdddf) words. Channel order
inside the gray RGB bits is irrelevant for this grayscale artwork.
"""
from pathlib import Path
import struct
import sys
import zlib

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT.parent.parent / "assets" / "astro_icon"
OUTPUT = ROOT / "e25_astro_icon_4444.bin"
WIDTH, HEIGHT = 91, 66
STRIDE = 96
FRAME_BYTES = STRIDE * HEIGHT * 2
TOTAL_BYTES = FRAME_BYTES * 2
NORMAL_RGB = 160
SELECTED_RGB = 255


def read_png(path):
    data = path.read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError(f"{path}: not a PNG")
    pos = 8
    width = height = bit_depth = color_type = interlace = None
    idat = bytearray()
    while pos + 8 <= len(data):
        length, tag = struct.unpack_from(">I4s", data, pos)
        pos += 8
        body = data[pos:pos + length]
        pos += length + 4
        if tag == b"IHDR":
            width, height, bit_depth, color_type, _, _, interlace = struct.unpack(
                ">IIBBBBB", body)
        elif tag == b"IDAT":
            idat.extend(body)
        elif tag == b"IEND":
            break
    if (width, height, bit_depth, color_type, interlace) != (WIDTH, HEIGHT, 8, 6, 0):
        raise ValueError(f"{path}: expected {WIDTH}x{HEIGHT} 8-bit RGBA non-interlaced")
    raw = zlib.decompress(bytes(idat))
    row_bytes = WIDTH * 4
    if len(raw) != (row_bytes + 1) * HEIGHT:
        raise ValueError(f"{path}: unexpected decompressed size")
    rows = []
    for y in range(HEIGHT):
        start = y * (row_bytes + 1)
        if raw[start] != 0:
            raise ValueError(f"{path}: unsupported PNG filter {raw[start]}")
        row = raw[start + 1:start + 1 + row_bytes]
        rows.append([tuple(row[x * 4:x * 4 + 4]) for x in range(WIDTH)])
    return rows


def quant4(value):
    return (value + 8) // 17


def read_sources():
    normal = read_png(ASSETS / "astro-icon-normal.png")
    selected = read_png(ASSETS / "astro-icon-selected.png")
    for y in range(HEIGHT):
        for x in range(WIDTH):
            nr, ng, nb, na = normal[y][x]
            sr, sg, sb, sa = selected[y][x]
            if (nr, ng, nb) != (NORMAL_RGB,) * 3:
                raise ValueError(f"normal rgb at {x},{y}: {nr, ng, nb}")
            if (sr, sg, sb) != (SELECTED_RGB,) * 3:
                raise ValueError(f"selected rgb at {x},{y}: {sr, sg, sb}")
            if na != sa:
                raise ValueError(f"alpha differs at {x},{y}: {na} != {sa}")
    return normal, selected


def build_texture():
    normal, selected = read_sources()
    out = bytearray()
    for rows, rgb in ((normal, NORMAL_RGB), (selected, SELECTED_RGB)):
        rgb4 = quant4(rgb)
        for y in range(HEIGHT):
            for x in range(STRIDE):
                if x < WIDTH:
                    a4 = quant4(rows[y][x][3])
                    word = (rgb4 << 12) | (rgb4 << 8) | (rgb4 << 4) | a4
                else:
                    word = 0
                out.extend(struct.pack("<H", word))
    if len(out) != TOTAL_BYTES:
        raise AssertionError("unexpected texture size")
    return bytes(out)


def main(argv):
    check = "--check" in argv
    output = OUTPUT
    args = [a for a in argv[1:] if a != "--check"]
    if args:
        if len(args) != 1:
            raise SystemExit("usage: make_icon_texture.py [--check] [output]")
        output = Path(args[0])
    data = build_texture()
    if check:
        if not output.exists() or output.read_bytes() != data:
            print(f"{output}: texture mismatch", file=sys.stderr)
            return 1
        print(f"{output}: OK {len(data)} bytes")
        return 0
    output.write_bytes(data)
    print(f"wrote {output}: {len(data)} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
