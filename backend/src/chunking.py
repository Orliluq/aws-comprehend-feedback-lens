from collections.abc import Iterator, Sequence
from typing import TypeVar

T = TypeVar("T")
MAX_BATCH_SIZE = 25


def chunks(items: Sequence[T], size: int = MAX_BATCH_SIZE) -> Iterator[Sequence[T]]:
    if size < 1:
        raise ValueError("Chunk size must be greater than zero.")

    for start in range(0, len(items), size):
        yield items[start : start + size]
