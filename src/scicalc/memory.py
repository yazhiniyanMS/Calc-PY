"""Single-register calculator memory (MC, MR, M+, M−)."""

from __future__ import annotations

import math


class Memory:
    """A single memory register, as found on hardware scientific calculators.

    The register starts empty. ``M+``/``M−`` on an empty register treat it as
    zero. :attr:`is_set` lets the UI show the ``M`` indicator.
    """

    def __init__(self) -> None:
        self._value: float | None = None

    @property
    def is_set(self) -> bool:
        return self._value is not None

    def clear(self) -> None:
        """MC: empty the register."""
        self._value = None

    def recall(self) -> float:
        """MR: return the stored value (0 when empty)."""
        return 0.0 if self._value is None else self._value

    def add(self, value: float) -> float:
        """M+: add *value* to the register and return the new total."""
        return self._store(self.recall() + value)

    def subtract(self, value: float) -> float:
        """M−: subtract *value* from the register and return the new total."""
        return self._store(self.recall() - value)

    def store(self, value: float) -> float:
        """Replace the register contents with *value*."""
        return self._store(value)

    def _store(self, value: float) -> float:
        if not math.isfinite(value):
            raise ValueError("memory can only hold finite numbers")
        self._value = value + 0.0
        return self._value
