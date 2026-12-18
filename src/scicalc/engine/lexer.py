"""Tokenizer: turns an expression string into a flat list of tokens.

The lexer accepts both plain ASCII input (what a user types on a keyboard)
and the typographic symbols the on-screen keypad inserts, so ``2*pi`` and
``2×π`` produce the same tokens.

Scientific notation is part of the number literal: ``1.5e-3`` or ``1.5E−3``.
An ``e`` that is *not* followed by digits is the constant *e*, so ``2e`` is
``2 × e`` while ``2e3`` is ``2000``.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

from .errors import ParseError


class TokenType(Enum):
    NUMBER = auto()
    IDENT = auto()
    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    MOD = auto()
    CARET = auto()
    BANG = auto()
    SQUARE = auto()
    RECIPROCAL = auto()
    SQRT = auto()
    LPAREN = auto()
    RPAREN = auto()
    COMMA = auto()
    EOF = auto()


@dataclass(frozen=True, slots=True)
class Token:
    type: TokenType
    text: str
    position: int
    value: float | None = None


MINUS_SIGNS = frozenset("-\u2212\u2013")  # hyphen-minus, minus sign, en dash

_SINGLE_CHAR: dict[str, TokenType] = {
    "+": TokenType.PLUS,
    "*": TokenType.STAR,
    "\u00d7": TokenType.STAR,  # ×
    "\u00b7": TokenType.STAR,  # ·
    "\u2217": TokenType.STAR,  # ∗
    "/": TokenType.SLASH,
    "\u00f7": TokenType.SLASH,  # ÷
    "\u2215": TokenType.SLASH,  # ∕
    "%": TokenType.MOD,
    "^": TokenType.CARET,
    "!": TokenType.BANG,
    "\u00b2": TokenType.SQUARE,  # ²
    "\u221a": TokenType.SQRT,  # √
    "(": TokenType.LPAREN,
    ")": TokenType.RPAREN,
    ",": TokenType.COMMA,
    ";": TokenType.COMMA,
}
for _sign in MINUS_SIGNS:
    _SINGLE_CHAR[_sign] = TokenType.MINUS

_PI_CHARS = frozenset("\u03c0")  # π
_RECIPROCAL = "\u207b\u00b9"  # ⁻¹


def _is_digit(ch: str) -> bool:
    """ASCII digits only: ``str.isdigit`` also accepts ``²`` and ``¹``."""
    return "0" <= ch <= "9"


def tokenize(source: str) -> list[Token]:
    """Split *source* into tokens, ending with a single ``EOF`` token.

    Raises:
        ParseError: for characters that are not part of the grammar or for
            malformed number literals.
    """
    tokens: list[Token] = []
    i = 0
    n = len(source)
    while i < n:
        ch = source[i]
        if ch.isspace():
            i += 1
            continue
        if _is_digit(ch) or (ch == "." and i + 1 < n and _is_digit(source[i + 1])):
            token, i = _read_number(source, i)
            tokens.append(token)
            continue
        if ch == ".":
            raise ParseError("Misplaced decimal point", i)
        if ch in _PI_CHARS:
            tokens.append(Token(TokenType.IDENT, "pi", i))
            i += 1
            continue
        if ch.isalpha() and ch.isascii():
            start = i
            while i < n and source[i].isascii() and source[i].isalpha():
                i += 1
            tokens.append(Token(TokenType.IDENT, source[start:i].lower(), start))
            continue
        if source.startswith(_RECIPROCAL, i):
            tokens.append(Token(TokenType.RECIPROCAL, _RECIPROCAL, i))
            i += len(_RECIPROCAL)
            continue
        token_type = _SINGLE_CHAR.get(ch)
        if token_type is None:
            raise ParseError(f"Unexpected character '{ch}'", i)
        tokens.append(Token(token_type, ch, i))
        i += 1

    # ``mod`` is an infix keyword; normalise it to the MOD token here so the
    # parser only has one modulo token to deal with.
    tokens = [
        Token(TokenType.MOD, t.text, t.position) if t.type is TokenType.IDENT and t.text == "mod" else t for t in tokens
    ]
    tokens.append(Token(TokenType.EOF, "", n))
    return tokens


def _read_number(source: str, start: int) -> tuple[Token, int]:
    """Read a decimal literal with an optional exponent starting at *start*."""
    i = start
    n = len(source)
    seen_dot = False
    while i < n and (_is_digit(source[i]) or source[i] == "."):
        if source[i] == ".":
            if seen_dot:
                raise ParseError("Malformed number: more than one decimal point", i)
            seen_dot = True
        i += 1

    mantissa = source[start:i]
    exponent = ""
    # Exponent: e/E, optional sign, at least one digit. Anything else means the
    # 'e' belongs to the next token (the constant e, or an identifier).
    if i < n and source[i] in "eE":
        j = i + 1
        sign = ""
        if j < n and (source[j] == "+" or source[j] in MINUS_SIGNS):
            sign = "-" if source[j] in MINUS_SIGNS else "+"
            j += 1
        if j < n and _is_digit(source[j]):
            k = j
            while k < n and _is_digit(source[k]):
                k += 1
            if k < n and source[k] == ".":
                raise ParseError("Exponent must be a whole number", k)
            exponent = "e" + sign + source[j:k]
            i = k

    text = source[start:i]
    try:
        value = float(mantissa + exponent)
    except ValueError as exc:  # pragma: no cover - guarded by the scanner
        raise ParseError(f"Malformed number '{text}'", start) from exc
    return Token(TokenType.NUMBER, text, start, value), i
