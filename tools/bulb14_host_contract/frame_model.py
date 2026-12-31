"""Host-only model of the ordinary four-pair path, with symbolic Q inputs."""

from dataclasses import dataclass
from typing import Optional

PAIRS = {0x0B: 0x37, 0x35: 0x38, 0x4E: 0x50, 0x4F: 0x51}
GROUP_A = frozenset((0, 3, 0x17, 0x1C))
GROUP_B = frozenset((1, 2, 7, 8, 9, 0x13, 0x14, 0x18, 0x1A, 0x1B,
                     0x1F, 0x20, 0x21))


@dataclass(frozen=True)
class Frame:
    # ID at the hook, after the stock g+0x86 override.
    frame_id: int
    mode: int
    classification: int = 0
    field_3c: int = 1
    field_40: int = 1
    g_78: Optional[int] = 0x40
    g2_34: Optional[int] = 0
    override_86: int = 0
    tail_7f6: int = 0
    tail_6390: int = 0
    tail_1b8: int = 0

    def global_gate(self):
        return self.g2_34 == 1 or bool((self.g_78 or 0) & 0x40)


@dataclass(frozen=True)
class Path:
    # Mapped pair, or no mapping by the modeled branch.
    mapped_id: Optional[int]
    q_input: int
    sets_9ac: bool


def compare(frame, enabled=True):
    """Return stock, R4 and upstream Scheme A outcomes for the modeled branch.

    None in mapped_id leaves any special stock branches outside this model.
    Optional global fields express upstream null checks. Stock/R4 comparisons
    assume their original global dereferences complete normally.
    """
    source = frame.frame_id
    pair = PAIRS.get(source)
    lane_a = frame.mode in GROUP_A and frame.classification == 0
    lane_b = frame.mode in GROUP_B and frame.field_40 == 1
    eligible = pair is not None and frame.field_3c in (1, 2)
    ordinary = eligible and (lane_a or lane_b) and frame.global_gate()
    tail = ordinary and frame.override_86 == 0
    stock_maps = tail and frame.tail_7f6 == 0 and frame.tail_6390 == 0
    r4_maps = tail and (frame.tail_6390 == 0 or frame.tail_1b8 == 0)
    early = enabled and ordinary and frame.classification == 0
    stock = Path(pair if stock_maps else None, source, stock_maps)
    r4 = Path(pair if r4_maps else None, source, r4_maps)
    scheme_a = Path(pair, pair, False) if early else stock
    return stock, r4, scheme_a
