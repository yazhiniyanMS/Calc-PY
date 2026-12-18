"""Tests for the calculation engine: arithmetic, precedence, functions, errors."""

from __future__ import annotations

import math

import pytest

from scicalc.engine import (
    AngleMode,
    CalcOverflowError,
    CalculatorError,
    DivisionByZeroError,
    DomainError,
    ParseError,
    evaluate,
)

DEG = AngleMode.DEG
RAD = AngleMode.RAD


def ev(expression: str, mode: AngleMode = RAD, ans: float = 0.0) -> float:
    return evaluate(expression, mode, ans)


# --- basic arithmetic ------------------------------------------------------------


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("2+3", 5),
        ("10-4", 6),
        ("6*7", 42),
        ("6×7", 42),
        ("6·7", 42),
        ("15/4", 3.75),
        ("15÷4", 3.75),
        ("17 mod 5", 2),
        ("17%5", 2),
        ("2^10", 1024),
        ("0.1+0.2", 0.30000000000000004),
        ("1.5*4", 6),
        (".5+.25", 0.75),
        ("5.", 5),
        ("100-0.001", 99.999),
    ],
)
def test_basic_operations(expression: str, expected: float) -> None:
    assert ev(expression) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("-5", -5),
        ("−5", -5),
        ("--5", 5),
        ("+5", 5),
        ("-5+3", -2),
        ("3*-2", -6),
        ("3×−2", -6),
        ("-(2+3)", -5),
        ("-1.25*-4", 5),
        ("2--3", 5),
    ],
)
def test_negative_numbers(expression: str, expected: float) -> None:
    assert ev(expression) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("-7 mod 3", 2),  # floored modulo takes the sign of the divisor
        ("7 mod -3", -2),
        ("5.5 mod 2", 1.5),
        ("10 mod 2.5", 0),
    ],
)
def test_modulo_conventions(expression: str, expected: float) -> None:
    assert ev(expression) == pytest.approx(expected)


# --- precedence, parentheses, nesting ------------------------------------------------


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("2+3*4", 14),
        ("2*3+4", 10),
        ("10-4-3", 3),  # left associative
        ("100/10/5", 2),
        ("2^3^2", 512),  # right associative
        ("-2^2", -4),  # unary minus binds looser than power
        ("(-2)^2", 4),
        ("2^-1", 0.5),
        ("2^-2^2", 2**-4),
        ("2*3^2", 18),
        ("3!^2", 36),
        ("-3!", -6),
        ("2+3!", 8),
        ("10 mod 4 * 3", 6),
        ("1+2 mod 3", 3),
        ("2^2!", 4),
    ],
)
def test_operator_precedence(expression: str, expected: float) -> None:
    assert ev(expression) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("(2+3)*4", 20),
        ("2*(3+4)", 14),
        ("((2))", 2),
        ("((1+2)*(3+4))", 21),
        ("(1+(2*(3+(4*(5+6)))))", 95),
        ("2^(1+2)", 8),
        ("(2^3)^2", 64),
        ("sqrt((3^2)+(4^2))", 5),
        ("sin(cos(0)-1)", 0),
        ("abs(-(2-(3*(4-5))))", 5),
        ("log(10^(2+1))", 3),
    ],
)
def test_parentheses_and_nesting(expression: str, expected: float) -> None:
    assert ev(expression) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("2π", 2 * math.pi),
        ("2pi", 2 * math.pi),
        ("3(4+1)", 15),
        ("(1+1)(2+3)", 10),
        ("2sin(pi/2)", 2),
        ("2√9", 6),
        ("1/2π", math.pi / 2),  # implicit multiplication has × precedence
        ("2π^2", 2 * math.pi**2),
        ("2Ans", 14),
    ],
)
def test_implicit_multiplication(expression: str, expected: float) -> None:
    assert ev(expression, ans=7) == pytest.approx(expected)


# --- scientific notation and constants -----------------------------------------------


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("1e3", 1000),
        ("1E3", 1000),
        ("2.5e-3", 0.0025),
        ("2.5E−3", 0.0025),
        ("6.02214076E23", 6.02214076e23),
        ("1e+2", 100),
        ("3e0", 3),
        ("2e", 2 * math.e),  # e without digits is the constant
        ("e", math.e),
        ("π", math.pi),
        ("pi", math.pi),
        ("PI", math.pi),
        ("e^1", math.e),
    ],
)
def test_scientific_notation_and_constants(expression: str, expected: float) -> None:
    assert ev(expression) == pytest.approx(expected)


def test_ans_substitution() -> None:
    assert ev("Ans*2", ans=21) == 42
    assert ev("ans+1", ans=1) == 2


# --- scientific functions ----------------------------------------------------------------


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("sin(pi/6)", 0.5),
        ("cos(pi/3)", 0.5),
        ("tan(pi/4)", 1),
        ("sin(0)", 0),
        ("cos(0)", 1),
        ("sin(pi)", 0),
        ("asin(1)", math.pi / 2),
        ("acos(0)", math.pi / 2),
        ("acos(1)", 0),
        ("atan(1)", math.pi / 4),
        ("arcsin(0.5)", math.pi / 6),
        ("sinh(1)", math.sinh(1)),
        ("cosh(1)", math.cosh(1)),
        ("tanh(1)", math.tanh(1)),
        ("sinh(0)", 0),
        ("cosh(0)", 1),
        ("log(1000)", 3),
        ("log(0.01)", -2),
        ("log(8, 2)", 3),
        ("lg(100)", 2),
        ("ln(e)", 1),
        ("ln(1)", 0),
        ("ln(e^5)", 5),
        ("sqrt(16)", 4),
        ("√16", 4),
        ("√(9+16)", 5),
        ("sqrt(2)", math.sqrt(2)),
        ("cbrt(27)", 3),
        ("cbrt(-8)", -2),
        ("root(16, 4)", 2),
        ("root(27, 3)", 3),
        ("root(-32, 5)", -2),
        ("root(2, 2)", math.sqrt(2)),
        ("root(0.25, -2)", 2),
        ("abs(-3.5)", 3.5),
        ("abs(4)", 4),
        ("abs(0)", 0),
        ("5²", 25),
        ("(-3)²", 9),
        ("4⁻¹", 0.25),
        ("4^(−1)", 0.25),
        ("1/8", 0.125),
        ("9^0.5", 3),
        ("2^0", 1),
        ("0^0", 1),
    ],
)
def test_scientific_functions(expression: str, expected: float) -> None:
    assert ev(expression) == pytest.approx(expected, abs=1e-12)


# --- angle modes -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("sin(30)", 0.5),
        ("sin(90)", 1),
        ("sin(180)", 0),
        ("sin(270)", -1),
        ("sin(-30)", -0.5),
        ("cos(60)", 0.5),
        ("cos(90)", 0),
        ("cos(180)", -1),
        ("tan(45)", 1),
        ("tan(135)", -1),
        ("tan(0)", 0),
        ("sin(390)", 0.5),
        ("sin(3630)", 0.5),
        ("asin(0.5)", 30),
        ("acos(0.5)", 60),
        ("atan(1)", 45),
        ("acos(-1)", 180),
        ("sinh(1)", math.sinh(1)),  # hyperbolic functions ignore the angle unit
    ],
)
def test_degree_mode(expression: str, expected: float) -> None:
    assert ev(expression, DEG) == pytest.approx(expected, abs=1e-12)


def test_degree_results_are_exact_where_expected() -> None:
    # The display must show these as exact values, not 1.2246e-16 etc.
    assert ev("sin(180)", DEG) == 0.0
    assert ev("cos(90)", DEG) == 0.0
    assert ev("sin(30)", DEG) == 0.5
    assert ev("tan(45)", DEG) == 1.0
    assert ev("asin(0.5)", DEG) == 30.0


def test_same_expression_differs_by_mode() -> None:
    assert ev("sin(90)", DEG) == pytest.approx(1)
    assert ev("sin(90)", RAD) == pytest.approx(math.sin(90))
    assert ev("asin(1)", DEG) == pytest.approx(90)
    assert ev("asin(1)", RAD) == pytest.approx(math.pi / 2)


def test_degree_radian_round_trip() -> None:
    assert ev("sin(pi/2)", RAD) == pytest.approx(ev("sin(90)", DEG))
    assert ev("acos(0)", DEG) * math.pi / 180 == pytest.approx(ev("acos(0)", RAD))


# --- factorial ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("expression", "expected"),
    [("0!", 1), ("1!", 1), ("5!", 120), ("10!", 3628800), ("3!!", 720), ("(2+1)!", 6)],
)
def test_factorial_values(expression: str, expected: float) -> None:
    assert ev(expression) == expected


def test_factorial_largest_representable() -> None:
    assert ev("170!") == pytest.approx(float(math.factorial(170)))


@pytest.mark.parametrize("expression", ["171!", "1000!"])
def test_factorial_overflow(expression: str) -> None:
    with pytest.raises(CalcOverflowError):
        ev(expression)


@pytest.mark.parametrize("expression", ["(-1)!", "2.5!", "0.1!", "(-3)!"])
def test_factorial_domain(expression: str) -> None:
    with pytest.raises(DomainError):
        ev(expression)


# --- error handling ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    "expression",
    ["1/0", "5÷0", "0/0", "1/(2-2)", "5 mod 0", "5%0", "0^-1", "0⁻¹", "root(0, -2)"],
)
def test_division_by_zero(expression: str) -> None:
    with pytest.raises(DivisionByZeroError):
        ev(expression)


@pytest.mark.parametrize(
    ("expression", "mode"),
    [
        ("sqrt(-1)", RAD),
        ("√(-4)", RAD),
        ("ln(0)", RAD),
        ("ln(-1)", RAD),
        ("log(0)", RAD),
        ("log(-10)", RAD),
        ("log(8, 1)", RAD),
        ("log(8, -2)", RAD),
        ("asin(2)", RAD),
        ("acos(-1.5)", RAD),
        ("asin(1.0001)", DEG),
        ("tan(90)", DEG),
        ("tan(-90)", DEG),
        ("tan(270)", DEG),
        ("tan(pi/2)", RAD),
        ("root(-16, 2)", RAD),
        ("root(5, 0)", RAD),
        ("(-8)^(1/3)", RAD),
    ],
)
def test_domain_errors(expression: str, mode: AngleMode) -> None:
    with pytest.raises(DomainError):
        ev(expression, mode)


@pytest.mark.parametrize("expression", ["10^400", "1e308*10", "cosh(1000)", "sinh(-1000)", "1e999"])
def test_overflow(expression: str) -> None:
    with pytest.raises(CalcOverflowError):
        ev(expression)


@pytest.mark.parametrize(
    "expression",
    [
        "",
        "   ",
        "2+",
        "*3",
        "2**3",
        "(2+3",
        "2+3)",
        "()",
        "sin",
        "sin 30",
        "sin()",
        "foo(2)",
        "x+1",
        "1.2.3",
        "2 3",
        "(2)3",
        "2#3",
        "root(8)",
        "sqrt(1, 2)",
        "log(1,2,3)",
        ".",
        "1e2.5",
        "2,3",
        "import os",
        "__import__('os')",
    ],
)
def test_invalid_input(expression: str) -> None:
    with pytest.raises(ParseError):
        ev(expression)


def test_errors_share_a_base_class() -> None:
    for expression in ["1/0", "sqrt(-1)", "2+", "171!"]:
        with pytest.raises(CalculatorError):
            ev(expression)


def test_parse_error_reports_position() -> None:
    with pytest.raises(ParseError) as info:
        ev("2+3)")
    assert info.value.position == 3
    with pytest.raises(ParseError) as info:
        ev("12 # 4")
    assert info.value.position == 3


def test_error_messages_are_readable() -> None:
    with pytest.raises(DivisionByZeroError, match="Division by zero"):
        ev("1/0")
    with pytest.raises(DomainError, match="tan is undefined at 90°"):
        ev("tan(90)", DEG)
    with pytest.raises(ParseError, match="Unknown name 'foo'"):
        ev("foo(1)")


def test_negative_zero_is_normalised() -> None:
    result = ev("-0")
    assert result == 0 and math.copysign(1, result) == 1


def test_root_overflow() -> None:
    with pytest.raises(CalcOverflowError):
        ev("root(10, 0.001)")


def test_deep_nesting_is_reported_not_crashing() -> None:
    assert ev("(" * 50 + "1" + ")" * 50) == 1
    with pytest.raises(ParseError, match="nested too deeply"):
        ev("(" * 4000 + "1" + ")" * 4000)


def test_overlong_expression_rejected() -> None:
    with pytest.raises(ParseError, match="longer than"):
        ev("1+" * 6000 + "1")
