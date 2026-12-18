"""Exception hierarchy for the calculation engine.

Every error raised by the engine derives from :class:`CalculatorError`, so a
caller (the UI, a test, a script) can catch one type and still tell the
categories apart when it matters. Each error carries a short, human-readable
``message`` suitable for showing directly on the calculator display.
"""

from __future__ import annotations


class CalculatorError(Exception):
    """Base class for all errors produced while parsing or evaluating."""

    def __init__(self, message: str, position: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        #: Character offset in the source expression where the problem was
        #: detected, when it is known. Used by the UI to place the cursor.
        self.position = position


class ParseError(CalculatorError):
    """The expression is not well formed (bad token, unbalanced brackets...)."""


class EvaluationError(CalculatorError):
    """The expression is well formed but cannot be evaluated."""


class DivisionByZeroError(EvaluationError):
    """Division or modulo by zero, or zero raised to a negative power."""


class DomainError(EvaluationError):
    """An argument lies outside the mathematical domain of a function."""


class CalcOverflowError(EvaluationError):
    """The result is too large to be represented."""
