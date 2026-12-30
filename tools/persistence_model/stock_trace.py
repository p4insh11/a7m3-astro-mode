"""Simplified E25 write-request trace. Stock predicates are supplied by the caller."""

from enum import Enum


class Source(Enum):
    STOCK = "stock"
    ASTRO = "astro"


class StockTrace:
    def __init__(self):
        self.last_category = 6
        self.writes = []

    def menu_exit(self, source: Source, category: int) -> None:
        if source is Source.STOCK and 1 <= category <= 6:
            self.last_category = category
        self.writes.append((0x01070AF9, self.last_category))

    def conditional_save(self, source: Source, flag: bool, eligible: bool) -> None:
        if source is Source.STOCK and flag and eligible:
            self.writes.append((0x010708B9, 1))

    def after_set(self, source: Source, proc: int, value: int) -> None:
        if source is Source.STOCK and (proc, value) == (0xB1, 0):
            self.writes.append((0x01071BAF, 0))
