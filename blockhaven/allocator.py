"""Allocate contiguous blocks in memory. No disk I/O is implemented yet."""

from dataclasses import dataclass
from typing import Iterable


def _integer(value: int, minimum: int) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= minimum


@dataclass(frozen=True)
class Extent:
    start: int
    length: int

    @property
    def end(self) -> int:
        return self.start + self.length


def audit(blocks: int, entries: Iterable[tuple[str, Extent]]) -> int:
    """Check a layout with a separate bitmap and return its free block count."""
    if not _integer(blocks, 1):
        raise ValueError("block count must be a positive integer")
    used = bytearray(blocks)
    owners = set()
    for owner, extent in entries:
        if not isinstance(owner, str) or not owner or owner in owners:
            raise ValueError("owners must be unique nonempty strings")
        owners.add(owner)
        if not _integer(extent.start, 0) or not _integer(extent.length, 1):
            raise ValueError("extent coordinates must be valid integers")
        if extent.end > blocks:
            raise ValueError("extent exceeds the block map")
        for index in range(extent.start, extent.end):
            if used[index]:
                raise ValueError("extents overlap")
            used[index] = 1
    return blocks - sum(used)


class Allocator:
    """Use the lowest contiguous gap that fits; failed calls change nothing."""

    def __init__(self, blocks: int):
        if not _integer(blocks, 1):
            raise ValueError("block count must be a positive integer")
        self.blocks = blocks
        self._entries: dict[str, Extent] = {}

    def layout(self) -> dict[str, Extent]:
        return dict(self._entries)

    def allocate(self, owner: str, length: int) -> Extent:
        if not isinstance(owner, str) or not owner:
            raise ValueError("owner must be a nonempty string")
        if owner in self._entries:
            raise ValueError("owner already has an allocation")
        if not _integer(length, 1):
            raise ValueError("length must be a positive integer")
        cursor = 0
        for extent in sorted(self._entries.values(), key=lambda item: item.start):
            if extent.start - cursor >= length:
                break
            cursor = extent.end
        if cursor + length > self.blocks:
            raise MemoryError("no contiguous gap is large enough")
        result = Extent(cursor, length)
        self._entries[owner] = result
        return result

    def release(self, owner: str) -> Extent:
        return self._entries.pop(owner)
