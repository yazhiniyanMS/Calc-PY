"""Calculation history: a bounded, most-recent-first list of results."""

from __future__ import annotations

from collections import deque
from collections.abc import Iterator
from dataclasses import dataclass

from .engine.functions import AngleMode

DEFAULT_CAPACITY = 200


@dataclass(frozen=True, slots=True)
class HistoryEntry:
    expression: str
    value: float
    display: str
    angle_mode: AngleMode


class History:
    """Stores successful calculations, newest first, up to *capacity* entries."""

    def __init__(self, capacity: int = DEFAULT_CAPACITY) -> None:
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self._entries: deque[HistoryEntry] = deque(maxlen=capacity)

    @property
    def capacity(self) -> int:
        assert self._entries.maxlen is not None
        return self._entries.maxlen

    def add(self, entry: HistoryEntry) -> None:
        self._entries.appendleft(entry)

    def clear(self) -> None:
        self._entries.clear()

    def __len__(self) -> int:
        return len(self._entries)

    def __iter__(self) -> Iterator[HistoryEntry]:
        return iter(self._entries)

    def __getitem__(self, index: int) -> HistoryEntry:
        """``history[0]`` is the most recent entry."""
        return self._entries[index]

    @property
    def latest(self) -> HistoryEntry | None:
        return self._entries[0] if self._entries else None
