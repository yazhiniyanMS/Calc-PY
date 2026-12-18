"""Pure-Python calculation engine: tokenizer, parser, evaluator and formatting.

This package has no Qt dependency and can be used on its own::

    >>> from scicalc.engine import evaluate, AngleMode
    >>> evaluate("2sin(30) + 3!", AngleMode.DEG)
    7.0
"""

from .errors import (
    CalcOverflowError,
    CalculatorError,
    DivisionByZeroError,
    DomainError,
    EvaluationError,
    ParseError,
)
from .evaluator import Evaluator, evaluate
from .formatting import format_number
from .functions import CONSTANTS, FUNCTIONS, AngleMode
from .parser import parse

__all__ = [
    "AngleMode",
    "CONSTANTS",
    "CalcOverflowError",
    "CalculatorError",
    "DivisionByZeroError",
    "DomainError",
    "EvaluationError",
    "Evaluator",
    "FUNCTIONS",
    "ParseError",
    "evaluate",
    "format_number",
    "parse",
]
