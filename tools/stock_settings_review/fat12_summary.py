"""Generic offline FAT12 image comparison. Aggregate output only.
Accepts ordinary local image files (not block devices); never writes or extracts files.
No Sony-specific layout, paths, offsets, identifiers or device access.
"""
import argparse
import json
import stat
import struct
from dataclasses import dataclass
from pathlib import Path

MAX_BYTES = 64 * 1024 * 1024


def u16(d, offset):
    return struct.unpack_from('<H', d, offset)[0]


@dataclass(frozen=True)
class Record:
    data: bytes
    chain: tuple
    timestamp: bytes


class Volume:
    def __init__(self, d):
        self.d = d
        if len(d) < 512 or len(d) > MAX_BYTES:
            raise ValueError('unsupported image length')
        s, spc, res, nf, ents, total16, _, fs = struct.unpack_from('<HBHBHHBH', d, 11)
        total = total16 or struct.unpack_from('<I', d, 32)[0]
        if s not in (512, 1024, 2048, 4096) or not spc or spc & (spc - 1) or not res or not nf or not ents or not fs:
            raise ValueError('unsupported volume layout')
        self.sector = s
        self.unit = spc * s
        self.root = (res + nf * fs) * s
        self.data = self.root + ((ents * 32 + s - 1) // s) * s
        self.limit = total * s
        self.count = (self.limit - self.data) // self.unit
        if self.limit > len(d) or self.data > self.limit or not 0 < self.count < 4085:
            raise ValueError('not a complete FAT12 image')
        self.fat = d[res*s:(res+fs)*s]
        if (self.count + 2) * 3 > len(self.fat) * 2:
            raise ValueError('FAT too short')
        self.root_entries = ents
        self.files = {}
        self.dirs = set()
        self.used = set()
        self._walk(d[self.root:self.root+ents*32], ())

    def _chain(self, c):
        out = []
        seen = set()
        while 2 <= c < self.count + 2:
            if c in seen or c in self.used:
                raise ValueError('repeated allocation')
            seen.add(c)
            out.append(c)
            i = c + c // 2
            v = self.fat[i] | self.fat[i+1] << 8
            c = ((v >> 4) if c & 1 else v) & 0xfff
        if c < 0xff8:
            raise ValueError('invalid chain terminator')
        self.used.update(out)
        return tuple(out)

    def _data(self, chain):
        return b''.join(self.d[self.data+(i-2)*self.unit:self.data+(i-1)*self.unit] for i in chain)

    def _walk(self, entries, parent):
        if len(parent) > 64:
            raise ValueError('directory depth limit')
        for i in range(0, len(entries)-31, 32):
            z = entries[i:i+32]
            attr = z[11]
            if z[0] == 0:
                break
            if z[0] == 0xe5 or attr == 0xf or attr & 8 or z[:1] == b'.':
                continue
            # Names are internal opaque matching keys only, never returned.
            key = parent + (z[:11],)
            if key in self.files or key in self.dirs:
                raise ValueError('duplicate directory entry')
            c = u16(z, 26)
            size = struct.unpack_from('<I', z, 28)[0]
            chain = self._chain(c) if c else ()
            if attr & 16:
                if not chain:
                    raise ValueError('empty directory allocation')
                self.dirs.add(key)
                self._walk(self._data(chain), key)
            else:
                data = self._data(chain)[:size]
                if len(data) != size:
                    raise ValueError('truncated logical file')
                self.files[key] = Record(data, chain, z[22:26])


def compare(a, b):
    a, b = Volume(a), Volume(b)
    common = a.files.keys() & b.files.keys()
    changed = {k for k in common if a.files[k].data != b.files[k].data}
    moved = {k for k in common if a.files[k].chain != b.files[k].chain}
    distance = sum(sum(x != y for x, y in zip(a.files[k].data, b.files[k].data)) +
                   abs(len(a.files[k].data) - len(b.files[k].data)) for k in changed)
    return dict(before_files=len(a.files), after_files=len(b.files), before_dirs=len(a.dirs), after_dirs=len(b.dirs),
                common_files=len(common), common_unchanged=len(common)-len(changed), common_changed=len(changed),
                added_files=len(b.files.keys()-a.files.keys()), removed_files=len(a.files.keys()-b.files.keys()),
                allocation_changed=len(moved), content_and_allocation_changed=len(moved & changed),
                changed_size=sum(len(a.files[k].data)!=len(b.files[k].data) for k in changed),
                changed_timestamp=sum(a.files[k].timestamp!=b.files[k].timestamp for k in common),
                logical_byte_distance=distance)


def read_regular(path):
    path = Path(path)
    if not stat.S_ISREG(path.stat().st_mode) or not 0 < path.stat().st_size <= MAX_BYTES:
        raise ValueError('only bounded ordinary image files are supported')
    with path.open('rb') as f:
        return f.read(MAX_BYTES+1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before')
    parser.add_argument('after')
    args = parser.parse_args()
    try:
        print(json.dumps(compare(read_regular(args.before), read_regular(args.after)), sort_keys=True))
    except (ValueError, OSError, struct.error):
        parser.exit(2, 'Comparison refused: unsupported or inconsistent image.\n')
