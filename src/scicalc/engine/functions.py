"""Mathematical functions and constants known to the engine.

Each function validates its own domain and raises a specific engine error
instead of leaking ``ValueError``/``OverflowError`` from :mod:`math`. Adding a
function means adding one :class:`FunctionSpec` to :data:`FUNCTIONS`; the
parser and evaluator pick it up automatically.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import Enum

from .errors import CalcOverflowError, DivisionByZeroError, DomainError


class AngleMode(Enum):
    """Unit used for trigonometric input and inverse-trigonometric output."""

    DEG = "DEG"
    RAD = "RAD"


CONSTANTS: dict[str, float] = {
    "pi": math.pi,
    "e": math.e,
}

#: Largest n for which n! fits in an IEEE-754 double.
MAX_FACTORIAL = 170

# Floating point noise below this is treated as an exact zero for trig output,
# so sin(180°) shows 0 rather than 1.2246e-16.
_TRIG_EPSILON = 1e-15


Impl = Callable[[Sequence[float], AngleMode], float]


@dataclass(frozen=True, slots=True)
class FunctionSpec:
    name: str
    impl: Impl
    min_args: int = 1
    max_args: int = 1

    def arity_text(self) -> str:
        if self.min_args == self.max_args:
            count = self.min_args
            return f"{count} argument" + ("" if count == 1 else "s")
        return f"{self.min_args} to {self.max_args} arguments"


# --- helpers ----------------------------------------------------------------


def _clean_trig(value: float) -> float:
    """Remove representation noise from a trigonometric result."""
    rounded = round(value, 15)
    return 0.0 if rounded == 0 else rounded


def _to_radians(x: float, mode: AngleMode) -> float:
    if mode is AngleMode.DEG:
        # Reduce first so large degree inputs keep their precision.
        return math.radians(math.fmod(x, 360.0))
    return x


def _from_radians(x: float, mode: AngleMode) -> float:
    if mode is AngleMode.DEG:
        # 12 decimals of a degree is far beyond display precision and hides
        # artefacts such as asin(0.5) = 30.000000000000004.
        return round(math.degrees(x), 12)
    return x


def _require_finite(name: str, x: float) -> None:
    if math.isinf(x):
        raise DomainError(f"{name} of an infinite value is undefined")


# --- trigonometry -------------------------------------------------------------


def _sin(args: Sequence[float], mode: AngleMode) -> float:
    _require_finite("sin", args[0])
    return _clean_trig(math.sin(_to_radians(args[0], mode)))


def _cos(args: Sequence[float], mode: AngleMode) -> float:
    _require_finite("cos", args[0])
    return _clean_trig(math.cos(_to_radians(args[0], mode)))


def _tan(args: Sequence[float], mode: AngleMode) -> float:
    x = args[0]
    _require_finite("tan", x)
    if mode is AngleMode.DEG:
        if math.fmod(abs(x), 180.0) == 90.0:
            raise DomainError(f"tan is undefined at {_fmt_deg(x)}°")
    radians = _to_radians(x, mode)
    if abs(math.cos(radians)) < _TRIG_EPSILON:
        raise DomainError("tan is undefined at odd multiples of π/2")
    return _clean_trig(math.tan(radians))


def _fmt_deg(x: float) -> str:
    return str(int(x)) if float(x).is_integer() else repr(x)


def _inverse_trig(name: str, fn: Callable[[float], float], bounded: bool) -> Impl:
    def impl(args: Sequence[float], mode: AngleMode) -> float:
        x = args[0]
        if bounded and not -1.0 <= x <= 1.0:
            raise DomainError(f"{name} is only defined for −1 ≤ x ≤ 1")
        return _from_radians(fn(x), mode)

    return impl


# --- hyperbolic -----------------------------------------------------------------


def _hyperbolic(name: str, fn: Callable[[float], float]) -> Impl:
    def impl(args: Sequence[float], _mode: AngleMode) -> float:
        try:
            return fn(args[0])
        except OverflowError as exc:
            raise CalcOverflowError(f"{name} result is too large") from exc

    return impl


# --- logarithms ------------------------------------------------------------------


def _log(args: Sequence[float], _mode: AngleMode) -> float:
    x = args[0]
    if x <= 0:
        raise DomainError("log is only defined for x > 0")
    if len(args) == 1:
        return math.log10(x)
    base = args[1]
    if base <= 0 or base == 1:
        raise DomainError("log base must be positive and not 1")
    return math.log(x) / math.log(base)


def _ln(args: Sequence[float], _mode: AngleMode) -> float:
    if args[0] <= 0:
        raise DomainError("ln is only defined for x > 0")
    return math.log(args[0])


# --- roots and powers -----------------------------------------------------------


def _sqrt(args: Sequence[float], _mode: AngleMode) -> float:
    if args[0] < 0:
        raise DomainError("Square root of a negative number")
    return math.sqrt(args[0])


def _cbrt(args: Sequence[float], _mode: AngleMode) -> float:
    return nth_root(args[0], 3.0)


def _root(args: Sequence[float], _mode: AngleMode) -> float:
    """``root(x, n)``: the real n-th root of x."""
    return nth_root(args[0], args[1])


def nth_root(x: float, n: float) -> float:
    """Real n-th root. Odd integer roots of negative numbers are allowed."""
    if n == 0:
        raise DomainError("The 0th root is undefined")
    if x < 0:
        if float(n).is_integer() and int(n) % 2 == 1:
            return -nth_root(-x, n)
        raise DomainError("Even root of a negative number")
    if x == 0:
        if n < 0:
            raise DivisionByZeroError("Negative root of zero")
        return 0.0
    try:
        result = math.pow(x, 1.0 / n)
    except OverflowError as exc:
        raise CalcOverflowError("Result is too large") from exc
    # Snap to an integer when the root is exact (e.g. root(27, 3) = 3 rather
    # than 3.0000000000000004).
    nearest = round(result)
    if nearest != 0 and float(n).is_integer() and nearest ** int(n) == x:
        return float(nearest)
    return result


def power(base: float, exponent: float) -> float:
    """``base ^ exponent`` with calculator-style error reporting."""
    if base == 0 and exponent < 0:
        raise DivisionByZeroError("Zero cannot be raised to a negative power")
    if base < 0 and not float(exponent).is_integer():
        raise DomainError("Negative base needs a whole-number exponent")
    try:
        result = math.pow(base, exponent)
    except OverflowError as exc:
        raise CalcOverflowError("Result is too large") from exc
    return result


def factorial(x: float) -> float:
    if not float(x).is_integer():
        raise DomainError("Factorial needs a whole number")
    if x < 0:
        raise DomainError("Factorial of a negative number")
    if x > MAX_FACTORIAL:
        raise CalcOverflowError(f"Factorial is too large above {MAX_FACTORIAL}!")
    return float(math.factorial(int(x)))


def _abs(args: Sequence[float], _mode: AngleMode) -> float:
    return abs(args[0])


def _specs() -> dict[str, FunctionSpec]:
    specs = [
        FunctionSpec("sin", _sin),
        FunctionSpec("cos", _cos),
        FunctionSpec("tan", _tan),
        FunctionSpec("asin", _inverse_trig("asin", math.asin, bounded=True)),
        FunctionSpec("acos", _inverse_trig("acos", math.acos, bounded=True)),
        FunctionSpec("atan", _inverse_trig("atan", math.atan, bounded=False)),
        FunctionSpec("sinh", _hyperbolic("sinh", math.sinh)),
        FunctionSpec("cosh", _hyperbolic("cosh", math.cosh)),
        FunctionSpec("tanh", _hyperbolic("tanh", math.tanh)),
        FunctionSpec("log", _log, 1, 2),
        FunctionSpec("ln", _ln),
        FunctionSpec("sqrt", _sqrt),
        FunctionSpec("cbrt", _cbrt),
        FunctionSpec("root", _root, 2, 2),
        FunctionSpec("abs", _abs),
    ]
    table = {spec.name: spec for spec in specs}
    # Common alternative spellings.
    aliases = {"arcsin": "asin", "arccos": "acos", "arctan": "atan", "lg": "log"}
    for alias, target in aliases.items():
        table[alias] = table[target]
    return table


FUNCTIONS: dict[str, FunctionSpec] = _specs()
