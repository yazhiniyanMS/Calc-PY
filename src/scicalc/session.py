"""Calculator session: ties the engine to angle mode, memory, history and Ans.

This is the object the UI talks to. It contains no Qt code, which keeps the
behaviour testable without a display.
"""

from __future__ import annotations

from dataclasses import dataclass

from .engine import AngleMode, evaluate, format_number
from .history import History, HistoryEntry
from .memory import Memory


@dataclass(frozen=True, slots=True)
class Result:
    value: float
    display: str


class CalculatorSession:
    def __init__(
        self,
        angle_mode: AngleMode = AngleMode.DEG,
        history_capacity: int = 200,
    ) -> None:
        self.angle_mode = angle_mode
        self.memory = Memory()
        self.history = History(history_capacity)
        #: Value of ``Ans``: the most recent successful result.
        self.ans: float = 0.0

    def toggle_angle_mode(self) -> AngleMode:
        self.angle_mode = AngleMode.RAD if self.angle_mode is AngleMode.DEG else AngleMode.DEG
        return self.angle_mode

    def preview(self, expression: str) -> Result:
        """Evaluate without recording anything (for a live preview).

        Raises the same errors as :meth:`calculate`.
        """
        value = evaluate(expression, self.angle_mode, self.ans)
        return Result(value, format_number(value))

    def calculate(self, expression: str) -> Result:
        """Evaluate *expression*, update ``Ans`` and record it in history.

        Raises:
            CalculatorError: if the expression cannot be evaluated. Nothing is
                recorded in that case.
        """
        result = self.preview(expression)
        self.ans = result.value
        self.history.add(HistoryEntry(expression.strip(), result.value, result.display, self.angle_mode))
        return result

    # Memory operations are expressed on values so the UI decides what value
    # (the current expression, or the last answer) M+ applies to.
    def memory_add(self, value: float) -> float:
        return self.memory.add(value)

    def memory_subtract(self, value: float) -> float:
        return self.memory.subtract(value)

    def memory_recall(self) -> Result:
        value = self.memory.recall()
        return Result(value, format_number(value))

    def memory_clear(self) -> None:
        self.memory.clear()
