"""Generate and verify synthetic V0.5 SD configuration fixture trees."""

import argparse
from dataclasses import dataclass
from itertools import product
from pathlib import Path
from struct import pack_into
from typing import Optional
from zlib import crc32

from .sd_config import (
    Card, CardKey, DEFAULT, FORMAL_PATH, Preferences, ReadStatus, SIZE,
    TEMPORARY_PATH, VERSION, encode, read_card,
)


@dataclass(frozen=True)
class Sample:
    name: str
    status: ReadStatus
    preferences: Preferences = DEFAULT
    formal: Optional[bytes] = None
    temporary: Optional[bytes] = None


def replace_word(record: bytes, offset: int, value: int) -> bytes:
    changed = bytearray(record)
    pack_into('<I', changed, offset, value)
    pack_into('<I', changed, SIZE - 8, crc32(changed[:SIZE - 8]))
    return bytes(changed)


def samples():
    for astro, bulb in product(range(2), repeat=2):
        preferences = Preferences(astro, bulb)
        yield Sample(f'valid-{astro}-{bulb}', ReadStatus.VALID, preferences,
                     formal=encode(preferences))

    valid = encode(Preferences(1, 1))
    yield Sample('missing', ReadStatus.MISSING)
    yield Sample('empty', ReadStatus.DAMAGED, formal=b'')
    for length in range(1, SIZE):
        yield Sample(f'truncated-{length:02d}', ReadStatus.DAMAGED,
                     formal=valid[:length])
    yield Sample('trailing-byte', ReadStatus.DAMAGED, formal=valid + b'\x00')
    corrupt_crc = bytearray(valid)
    corrupt_crc[SIZE - 8] ^= 1
    yield Sample('bad-crc', ReadStatus.DAMAGED, formal=bytes(corrupt_crc))
    yield Sample('invalid-astro-mode', ReadStatus.DAMAGED,
                 formal=replace_word(valid, 12, 2))
    yield Sample('invalid-bulb-test', ReadStatus.DAMAGED,
                 formal=replace_word(valid, 16, 2))
    yield Sample('unknown-version', ReadStatus.UNSUPPORTED,
                 formal=replace_word(valid, 4, VERSION + 1))
    yield Sample('temporary-only', ReadStatus.MISSING, temporary=valid)


def generate(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=False)
    for sample in samples():
        case = root / sample.name
        (case / FORMAL_PATH).parent.mkdir(parents=True)
        for relative, contents in ((FORMAL_PATH, sample.formal),
                                   (TEMPORARY_PATH, sample.temporary)):
            if contents is not None:
                (case / relative).write_bytes(contents)


def read_fixture(path: Path) -> Optional[bytes]:
    try:
        with path.open('rb') as record:
            return record.read(SIZE + 2)
    except FileNotFoundError:
        return None


def verify(root: Path) -> int:
    count = 0
    for sample in samples():
        case = root / sample.name
        if not (case / FORMAL_PATH).parent.is_dir():
            raise ValueError(f'{sample.name}: missing configuration directory')
        formal = read_fixture(case / FORMAL_PATH)
        temporary = read_fixture(case / TEMPORARY_PATH)
        if (formal, temporary) != (sample.formal, sample.temporary):
            raise ValueError(f'{sample.name}: fixture files differ from expected bytes')
        card = Card(CardKey(1, sample.name, 1), formal=formal, temporary=temporary)
        if read_card(card) != (sample.status, sample.preferences):
            raise ValueError(f'{sample.name}: unexpected configuration read result')
        count += 1
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('generate', 'verify'))
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    try:
        if args.action == 'generate':
            generate(args.directory)
        count = verify(args.directory)
    except (OSError, ValueError) as error:
        parser.exit(1, f'{error}\n')
    print(f'Verified {count} sample trees in {args.directory}')


if __name__ == '__main__':
    main()
