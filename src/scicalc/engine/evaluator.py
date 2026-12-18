"""Tree-walking evaluator for the AST built by :mod:`scicalc.engine.parser`."""

from __future__ import annotations

import math

from .ast_nodes import BinaryOp, Call, Name, Node, Number, Postfix, UnaryOp
from .errors import CalcOverflowError, DivisionByZeroError, EvaluationError, ParseError
from .functions import CONSTANTS, FUNCTIONS, AngleMode, factorial, power
from .parser import parse

#: Guards against pathological input (pasted megabytes of text).
MAX_EXPRESSION_LENGTH = 10_000


def evaluate(
    expression: str,
    angle_mode: AngleMode = AngleMode.RAD,
    ans: float = 0.0,
) -> float:
    """Parse and evaluate *expression*.

    Args:
        expression: The expression text, e.g. ``"2sin(30) + 3!"``.
        angle_mode: Unit for trigonometric functions.
        ans: Value substituted for ``Ans`` (the previous result).

    Returns:
        The result as a finite ``float``.

    Raises:
        ParseError: the expression is malformed.
        EvaluationError: a subclass describing why evaluation failed.
    """
    if len(expression) > MAX_EXPRESSION_LENGTH:
        raise ParseError(f"Expression is longer than {MAX_EXPRESSION_LENGTH} characters", MAX_EXPRESSION_LENGTH)
    try:
        tree = parse(expression)
        return Evaluator(angle_mode, ans).evaluate(tree)
    except RecursionError as exc:
        raise ParseError("Expression is nested too deeply", None) from exc


class Evaluator:
    """Evaluates an AST under a given angle mode."""

    def __init__(self, angle_mode: AngleMode = AngleMode.RAD, ans: float = 0.0) -> None:
        self.angle_mode = angle_mode
        self.ans = ans

    def evaluate(self, node: Node) -> float:
        result = self._eval(node)
        return self._checked(result)

    # Every intermediate value goes through _checked so overflow to inf (for
    # example 1e308 * 10) is reported at the operation that produced it.
    @staticmethod
    def _checked(value: float) -> float:
        if math.isnan(value):
            raise EvaluationError("Result is undefined")
        if math.isinf(value):
            raise CalcOverflowError("Result is too large")
        return value + 0.0  # normalises -0.0 to 0.0

    def _eval(self, node: Node) -> float:
        match node:
            case Number(value):
                return self._checked(value)
            case Name(name):
                return self.ans if name == "ans" else CONSTANTS[name]
            case UnaryOp(op, operand):
                value = self._eval(operand)
                return -value if op == "-" else value
            case BinaryOp(op, left, right):
                return self._checked(self._binary(op, self._eval(left), self._eval(right)))
            case Postfix(op, operand):
                return self._checked(self._postfix(op, self._eval(operand)))
            case Call(name, args):
                values = [self._eval(arg) for arg in args]
                return self._checked(FUNCTIONS[name].impl(values, self.angle_mode))
        raise EvaluationError(f"Unsupported expression node {node!r}")  # pragma: no cover

    @staticmethod
    def _binary(op: str, a: float, b: float) -> float:
        if op == "+":
            return a + b
        if op == "-":
            return a - b
        if op == "*":
            return a * b
        if op == "/":
            if b == 0:
                raise DivisionByZeroError("Division by zero")
            return a / b
        if op == "mod":
            if b == 0:
                raise DivisionByZeroError("Modulo by zero")
            # Floored modulo: the result takes the sign of the divisor,
            # matching mathematical convention (and Python's % operator).
            return a % b
        if op == "^":
            return power(a, b)
        raise EvaluationError(f"Unknown operator '{op}'")  # pragma: no cover

    @staticmethod
    def _postfix(op: str, value: float) -> float:
        if op == "!":
            return factorial(value)
        if op == "square":
            return power(value, 2.0)
        if op == "reciprocal":
            if value == 0:
                raise DivisionByZeroError("Reciprocal of zero")
            return 1.0 / value
        raise EvaluationError(f"Unknown postfix operator '{op}'")  # pragma: no cover
